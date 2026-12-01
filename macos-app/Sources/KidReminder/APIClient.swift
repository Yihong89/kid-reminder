import Foundation

enum APIError: LocalizedError {
    case badURL
    case network(String)
    case status(Int)
    case server(String)   // {"error": "..."} from the backend, e.g. a duplicate-word 409

    var errorDescription: String? {
        switch self {
        case .badURL: return "Invalid server address"
        case .network(let s): return "Network error: \(s)"
        case .server(let msg): return msg
        case .status(let c):
            switch c {
            case 401: return "Wrong PIN"
            case 403: return "Not allowed for this account"
            default: return "Server error (\(c))"
            }
        }
    }
}

/// Small HTTP client. It reads the host/port/pin from SettingsStore on every
/// call, so connection settings apply immediately (no restart needed).
@MainActor
final class APIClient {
    let settings: SettingsStore

    init(settings: SettingsStore) { self.settings = settings }

    private func url(_ path: String) throws -> URL {
        var comps = URLComponents()
        comps.scheme = "http"
        comps.host = settings.host
        comps.port = settings.port
        guard let base = comps.url, let u = URL(string: path, relativeTo: base) else {
            throw APIError.badURL
        }
        return u
    }

    private func request(_ path: String, method: String = "GET", body: Data? = nil) async throws -> Data {
        var req = URLRequest(url: try url(path))
        req.httpMethod = method
        req.timeoutInterval = 8
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        if !settings.pin.isEmpty {
            req.setValue(settings.pin, forHTTPHeaderField: settings.isAdmin ? "X-Admin-Pin" : "X-Kid-Pin")
        }
        if let body = body { req.httpBody = body }
        let (data, resp) = try await URLSession.shared.data(for: req)
        guard let http = resp as? HTTPURLResponse else { throw APIError.network("no response") }
        guard (200..<300).contains(http.statusCode) else {
            // Every failed JSON response carries {"error": "..."} — show the kid
            // that message instead of a bare status code when we can read it
            // ("apple 已经在 Word Wisely 里了" beats "Server error (409)").
            if let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
               let msg = obj["error"] as? String, !msg.isEmpty {
                throw APIError.server(msg)
            }
            throw APIError.status(http.statusCode)
        }
        return data
    }

    func verify() async throws -> String {
        struct Req: Encodable { let pin: String }
        struct Resp: Decodable { let role: String }
        let body = try JSONEncoder().encode(Req(pin: settings.pin))
        let data = try await request("/api/verify", method: "POST", body: body)
        return try JSONDecoder().decode(Resp.self, from: data).role
    }

    func tasks(type: String?, date: String? = nil) async throws -> [KidTask] {
        try await tasksResponse(type: type, date: date).tasks
    }

    /// Full /api/tasks response (tasks + allDone + stamped) — used for achievements.
    func tasksResponse(type: String?, date: String? = nil) async throws -> TasksResponse {
        var items: [URLQueryItem] = []
        if let type = type { items.append(URLQueryItem(name: "type", value: type)) }
        if let date = date { items.append(URLQueryItem(name: "date", value: date)) }
        var comps = URLComponents()
        comps.queryItems = items
        let path = "/api/tasks" + (comps.percentEncodedQuery.map { "?\($0)" } ?? "")
        let data = try await request(path)
        return try JSONDecoder().decode(TasksResponse.self, from: data)
    }

    func toggle(id: Int, minutes: Int?) async throws {
        let body: Data
        if let minutes = minutes {
            body = try JSONEncoder().encode(["minutes": minutes])
        } else {
            body = Data("{}".utf8)
        }
        _ = try await request("/api/tasks/\(id)/toggle", method: "POST", body: body)
    }

    func addTask(title: String, emoji: String, repeatType: String,
                 targetDate: String?, countdownEnabled: Bool, countdownStart: Int,
                 parentOnly: Bool = false) async throws {
        struct NewTask: Encodable {
            let title: String
            let emoji: String
            let repeatType: String
            let targetDate: String?
            let countdownEnabled: Bool
            let countdownStart: Int
            let parentOnly: Bool
            enum CodingKeys: String, CodingKey {
                case title, emoji, targetDate, countdownEnabled, countdownStart, parentOnly
                case repeatType = "repeat"
            }
        }
        let payload = NewTask(title: title, emoji: emoji, repeatType: repeatType,
                              targetDate: targetDate, countdownEnabled: countdownEnabled,
                              countdownStart: countdownStart, parentOnly: parentOnly)
        let body = try JSONEncoder().encode(payload)
        _ = try await request("/api/tasks", method: "POST", body: body)
    }

    func delete(id: Int) async throws {
        _ = try await request("/api/tasks/\(id)", method: "DELETE")
    }

    /// ⚡ collection stats (stamp balance + caught Pokémon)
    func stats() async throws -> StatsInfo {
        let data = try await request("/api/stats")
        return try JSONDecoder().decode(StatsInfo.self, from: data)
    }

    /// Spend one stamp to randomly unlock a Pokémon in the given generation (0-based).
    func unlock(generation: Int) async throws -> UnlockResponse {
        let body = Data("{}".utf8)
        let data = try await request("/api/unlock?gen=\(generation)", method: "POST", body: body)
        return try JSONDecoder().decode(UnlockResponse.self, from: data)
    }

    /// URL for a Pokémon sprite served by the backend (/sprites/<dex>.png)
    func spriteURL(dex: Int) -> URL? {
        var comps = URLComponents()
        comps.scheme = "http"
        comps.host = settings.host
        comps.port = settings.port
        comps.path = "/sprites/\(dex).png"
        return comps.url
    }

    /// URL for the unlock fanfare served by the backend (/sounds/fanfare.wav)
    func soundURL() -> URL? {
        soundURL(named: "fanfare.wav")
    }

    /// URL for the task-complete chime served by the backend (/sounds/done.wav)
    func doneSoundURL() -> URL? {
        soundURL(named: "done.wav")
    }

    private func soundURL(named file: String) -> URL? {
        var comps = URLComponents()
        comps.scheme = "http"
        comps.host = settings.host
        comps.port = settings.port
        comps.path = "/sounds/\(file)"
        return comps.url
    }

    // MARK: - Dictation (听写)

    /// Parent-editable runtime settings. Open endpoint (no PIN) — the app needs the
    /// dictation set sizes to label its idle screens before a session exists.
    func fetchSettings() async throws -> AppSettings {
        let data = try await request("/api/settings")
        return try JSONDecoder().decode(AppSettings.self, from: data)
    }

    /// Resumes the current in_progress set if there is one, otherwise generates a new
    /// one: N Chinese / M English words (N and M are parent-editable settings, default
    /// 40 / 20) picked weakest (lowest correct_count) first, lower grade level breaking
    /// ties, shuffled into playback order.
    func startDictation() async throws -> DictationSession {
        let data = try await request("/api/dictation/sessions", method: "POST", body: Data("{}".utf8))
        return try JSONDecoder().decode(DictationSession.self, from: data)
    }

    /// Same endpoint as `startDictation()`, scoped to the English word bank
    /// (`vocab_words.language = 'en'`) via the request body.
    func startEnglishDictation() async throws -> DictationSession {
        let data = try await request("/api/dictation/sessions", method: "POST", body: Data(#"{"language":"en"}"#.utf8))
        return try JSONDecoder().decode(DictationSession.self, from: data)
    }

    /// Marks a session as finished by the kid — it now shows up in the parent's grading queue.
    func completeDictation(sessionId: Int) async throws {
        _ = try await request("/api/dictation/sessions/\(sessionId)/complete", method: "POST", body: Data("{}".utf8))
    }

    /// URL for a word's TTS audio (word + example sentence), synthesized and cached server-side.
    func dictationAudioURL(wordId: Int) -> URL? {
        var comps = URLComponents()
        comps.scheme = "http"
        comps.host = settings.host
        comps.port = settings.port
        comps.path = "/dictation-audio/\(wordId).wav"
        return comps.url
    }

    /// Session history — used by DictationHistoryView so the kid can review their own
    /// graded results. `status` filters (e.g. "graded"); `language` filters "zh"/"en"
    /// (used by EnglishDictationView; the Chinese DictationView omits it, same as
    /// before this parameter existed). Omit both for full history.
    func dictationSessions(status: String? = nil, language: String? = nil) async throws -> [DictationSessionSummary] {
        var items: [URLQueryItem] = []
        if let status { items.append(URLQueryItem(name: "status", value: status)) }
        if let language { items.append(URLQueryItem(name: "language", value: language)) }
        var comps = URLComponents()
        comps.queryItems = items
        let path = "/api/dictation/sessions" + (comps.percentEncodedQuery.map { "?\($0)" } ?? "")
        let data = try await request(path)
        return try JSONDecoder().decode(DictationSessionListResponse.self, from: data).sessions
    }

    /// Per-word detail (✓/✗ + the word/pinyin/sentence) for one session.
    func dictationSessionDetail(id: Int) async throws -> DictationSessionDetail {
        let data = try await request("/api/dictation/sessions/\(id)")
        return try JSONDecoder().decode(DictationSessionDetail.self, from: data)
    }

    // MARK: - 自定义听写表 (freeform, ungraded, repeatable — see DictationListEditorView)

    func dictationLists() async throws -> [DictationList] {
        let data = try await request("/api/dictation-lists")
        return try JSONDecoder().decode(DictationListsResponse.self, from: data).lists
    }

    func dictationListDetail(id: Int) async throws -> DictationListDetail {
        let data = try await request("/api/dictation-lists/\(id)")
        return try JSONDecoder().decode(DictationListDetail.self, from: data)
    }

    func createDictationList(name: String) async throws -> Int {
        struct Req: Encodable { let name: String }
        struct Resp: Decodable { let id: Int }
        let body = try JSONEncoder().encode(Req(name: name))
        let data = try await request("/api/dictation-lists", method: "POST", body: body)
        return try JSONDecoder().decode(Resp.self, from: data).id
    }

    func renameDictationList(id: Int, name: String) async throws {
        struct Req: Encodable { let name: String }
        let body = try JSONEncoder().encode(Req(name: name))
        _ = try await request("/api/dictation-lists/\(id)", method: "PATCH", body: body)
    }

    func deleteDictationList(id: Int) async throws {
        _ = try await request("/api/dictation-lists/\(id)", method: "DELETE")
    }

    func addDictationListItem(listId: Int, text: String) async throws {
        struct Req: Encodable { let text: String }
        let body = try JSONEncoder().encode(Req(text: text))
        _ = try await request("/api/dictation-lists/\(listId)/items", method: "POST", body: body)
    }

    func updateDictationListItem(listId: Int, itemId: Int, text: String) async throws {
        struct Req: Encodable { let text: String }
        let body = try JSONEncoder().encode(Req(text: text))
        _ = try await request("/api/dictation-lists/\(listId)/items/\(itemId)", method: "PATCH", body: body)
    }

    func deleteDictationListItem(listId: Int, itemId: Int) async throws {
        _ = try await request("/api/dictation-lists/\(listId)/items/\(itemId)", method: "DELETE")
    }

    /// URL for a custom list item's TTS audio, synthesized and cached server-side.
    func customDictationAudioURL(itemId: Int) -> URL? {
        var comps = URLComponents()
        comps.scheme = "http"
        comps.host = settings.host
        comps.port = settings.port
        comps.path = "/custom-dictation-audio/\(itemId).wav"
        return comps.url
    }

    // MARK: - English wrong-answer practice (英语错题)

    /// Generates a new practice set: 10 questions picked from among the weakest
    /// (lowest correct_count), shuffled into order.
    func startEnglishSession() async throws -> EnglishSession {
        let data = try await request("/api/english/sessions", method: "POST", body: Data("{}".utf8))
        return try JSONDecoder().decode(EnglishSession.self, from: data)
    }

    /// Submits a typed/picked answer for one item; auto-graded server-side. Safe to
    /// call once per item — repeat calls just return the original stored result.
    func submitEnglishAnswer(sessionId: Int, itemId: Int, answer: String) async throws -> EnglishAnswerResult {
        let body = try JSONEncoder().encode(["answer": answer])
        let data = try await request("/api/english/sessions/\(sessionId)/items/\(itemId)/submit", method: "POST", body: body)
        return try JSONDecoder().decode(EnglishAnswerResult.self, from: data)
    }

    /// Flips an item's verdict once (e.g. a sentence-transform answer the auto-grader
    /// marked wrong but is actually a valid alternative phrasing).
    func overrideEnglishAnswer(sessionId: Int, itemId: Int, correct: Bool) async throws {
        let body = try JSONEncoder().encode(["correct": correct])
        _ = try await request("/api/english/sessions/\(sessionId)/items/\(itemId)/override", method: "POST", body: body)
    }

    /// Marks a practice set as finished.
    func completeEnglishSession(sessionId: Int) async throws {
        _ = try await request("/api/english/sessions/\(sessionId)/complete", method: "POST", body: Data("{}".utf8))
    }

    /// Adds a new question to the shared bank — used by the "add a mistake" form.
    func addEnglishQuestion(type: EnglishQuestionType, topic: String, prompt: String,
                             options: [String]?, correctAnswer: String, explanation: String,
                             needsAudio: Bool) async throws {
        struct NewQuestion: Encodable {
            let type: String
            let topic: String
            let prompt: String
            let options: [String]?
            let correctAnswer: String
            let explanation: String
            let needsAudio: Bool
        }
        let payload = NewQuestion(type: type.rawValue, topic: topic, prompt: prompt,
                                   options: options, correctAnswer: correctAnswer,
                                   explanation: explanation, needsAudio: needsAudio)
        let body = try JSONEncoder().encode(payload)
        _ = try await request("/api/english/questions", method: "POST", body: body)
    }

    /// URL for a spelling question's TTS audio (the sentence read aloud with the blank filled in).
    func englishAudioURL(questionId: Int) -> URL? {
        var comps = URLComponents()
        comps.scheme = "http"
        comps.host = settings.host
        comps.port = settings.port
        comps.path = "/english-audio/\(questionId).wav"
        return comps.url
    }

    // MARK: - 科学 (PSLE Science open-ended)
    //
    // Grading/review lives in the web admin now, not the app (家长都是在网页端
    // 完成的) — so this client only exposes what the kid's screen needs: browse
    // papers, play one start to finish, or drill 错题本. No session-list,
    // session-detail, review, or failure-stats methods here; those are
    // admin-only endpoints the web UI calls directly.

    /// Papers available to play, plus how many questions are currently in 错题本.
    func sciencePapers() async throws -> SciencePapersResponse {
        let data = try await request("/api/science/papers")
        return try JSONDecoder().decode(SciencePapersResponse.self, from: data)
    }

    /// Starts a practice set. Pass exactly one of `paper` (play that exam paper
    /// start to finish, in its own order) or `mistakes: true` (错题本, random
    /// order — pool membership is sticky and only a parent clears it, so this
    /// mode always contains something once it's non-empty).
    func startScienceSession(paper: String? = nil, mistakes: Bool = false) async throws -> ScienceSession {
        var path = "/api/science/sessions?"
        if let paper { path += "paper=\(paper.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? paper)" }
        else if mistakes { path += "mode=mistakes" }
        let data = try await request(path, method: "POST", body: Data("{}".utf8))
        return try JSONDecoder().decode(ScienceSession.self, from: data)
    }

    /// Submits one answer and gets the per-mark-point verdict back. The verdict is
    /// provisional — a parent confirms it in the web admin before it counts.
    func submitScienceAnswer(sessionId: Int, itemId: Int, answer: String) async throws -> ScienceSubmitResult {
        struct Req: Encodable { let answer: String }
        let body = try JSONEncoder().encode(Req(answer: answer))
        let data = try await request("/api/science/sessions/\(sessionId)/items/\(itemId)/submit",
                                     method: "POST", body: body)
        return try JSONDecoder().decode(ScienceSubmitResult.self, from: data)
    }

    /// Hands the set to the parent's review queue (web admin, not this app).
    func completeScienceSession(sessionId: Int) async throws {
        _ = try await request("/api/science/sessions/\(sessionId)/complete", method: "POST", body: Data("{}".utf8))
    }

    /// URL for a question's scanned image (the crop is authoritative over the
    /// transcribed prompt, which can contain OCR-era transcription slips).
    func scienceImageURL(_ file: String) -> URL? {
        guard !file.isEmpty else { return nil }
        var comps = URLComponents()
        comps.scheme = "http"
        comps.host = settings.host
        comps.port = settings.port
        comps.path = "/science-images/\(file)"
        return comps.url
    }

    // MARK: - 英语试卷 (English Paper 2, every question)
    //
    // Same shape as the 科学 client methods: browse papers, play start to
    // finish, or drill 错题本. Grading/review lives in the web admin.

    func epaperPapers() async throws -> EpaperPapersResponse {
        let data = try await request("/api/epaper/papers")
        return try JSONDecoder().decode(EpaperPapersResponse.self, from: data)
    }

    func startEpaperSession(paper: String? = nil, mistakes: Bool = false) async throws -> EpaperSession {
        struct Req: Encodable { let paperKey: String?; let mistakes: Bool? }
        let body = try JSONEncoder().encode(Req(paperKey: paper, mistakes: mistakes ? true : nil))
        let data = try await request("/api/epaper/sessions", method: "POST", body: body)
        return try JSONDecoder().decode(EpaperSession.self, from: data)
    }

    func submitEpaperAnswer(sessionId: Int, itemId: Int, answer: String) async throws -> EpaperSubmitResult {
        struct Req: Encodable { let answer: String }
        let body = try JSONEncoder().encode(Req(answer: answer))
        let data = try await request("/api/epaper/sessions/\(sessionId)/items/\(itemId)/submit",
                                     method: "POST", body: body)
        return try JSONDecoder().decode(EpaperSubmitResult.self, from: data)
    }

    /// Returns how many minutes the server wants the kid to rest afterwards, so
    /// the break length can be retuned server-side (EPAPER_REST_MINUTES) without
    /// rebuilding and re-copying this app to the kid's MacBook. nil when the
    /// server didn't send one — the caller then keeps its own default.
    @discardableResult
    func completeEpaperSession(sessionId: Int) async throws -> Int? {
        struct Resp: Decodable { let restMinutes: Int? }
        let data = try await request("/api/epaper/sessions/\(sessionId)/complete",
                                     method: "POST", body: Data("{}".utf8))
        return (try? JSONDecoder().decode(Resp.self, from: data))?.restMinutes
    }

    /// 「句子改写 + 阅读理解」打印讲义（PDF）。没有讲义时返回 nil，不当作错误。
    func epaperHandout(paperKey: String) async throws -> Data? {
        let enc = paperKey.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? paperKey
        do {
            return try await request("/api/epaper/handout?paperKey=\(enc)")
        } catch {
            return nil
        }
    }

    /// Raw HTML for a reviewed session's mistake report — saved straight to
    /// disk by the caller, not decoded, since it's a document, not JSON.
    func epaperReportHTML(sessionId: Int) async throws -> Data {
        try await request("/api/epaper/sessions/\(sessionId)/report")
    }

    func epaperImageURL(_ file: String) -> URL? {
        guard !file.isEmpty else { return nil }
        var comps = URLComponents()
        comps.scheme = "http"
        comps.host = settings.host
        comps.port = settings.port
        comps.path = "/epaper-images/\(file)"
        return comps.url
    }

    // MARK: - 奥数专区（重做错题，孩子自评）
    //
    // 和 科学 / 英语试卷 不一样，这里没有家长批改这一环：题目和答案都是扫描卷
    // 的截图，孩子自己对照老师板书判对错，所以 app 只需要四件事 —— 题库统计、
    // 开一轮、自评、交卷。没有 session 列表/详情（那是网页端 admin 的活儿，
    // GET /api/math/sessions 拿孩子的 PIN 会直接 401）。

    /// 题库统计 + 各知识点错题数，hub 的统计卡和知识点 chip 都用它。
    func mathTopics() async throws -> MathTopicsResponse {
        let data = try await request("/api/math/topics")
        return try JSONDecoder().decode(MathTopicsResponse.self, from: data)
    }

    /// 开一轮练习。`mode` 默认 "weakest"（孩子的正常按钮：优先抽一次都没做对过的
    /// 题）；按知识点练时传 "topic" + `topic`（服务器按字符串精确匹配，「数论」
    /// 有题、「行程问题」就报「「行程问题」里还没有题」—— chip 直接用
    /// mathTopics() 返回的原字符串，别自己加工）。
    ///
    /// 同一个 mode（mode=topic 时还要同一个 topic）底下还有没做完的会话，服务器
    /// 会**接着上次那份**返回并带 `resumed:true`，这不是错误：runner 要显示
    /// 「继续上次没做完的」。注意 resume 是按 mode 分开的 —— 有一份「数论」做到
    /// 一半时按最弱优先请求，服务器会另起一个新会话，旧那份仍留着等做完。
    func startMathSession(mode: String = "weakest", topic: String? = nil,
                          limit: Int? = nil) async throws -> MathSession {
        struct Req: Encodable { let mode: String; let topic: String?; let limit: Int? }
        let body = try JSONEncoder().encode(Req(mode: mode, topic: topic, limit: limit))
        let data = try await request("/api/math/sessions", method: "POST", body: body)
        return try JSONDecoder().decode(MathSession.self, from: data)
    }

    /// 孩子自评一题。同一题重复提交不会重复计数（服务器只认第一次的判定），
    /// 回执里的 correct 只是回显，见 `MathSelfMarkResult` 的注释。
    func selfMarkMath(sessionId: Int, itemId: Int, correct: Bool) async throws -> MathSelfMarkResult {
        struct Req: Encodable { let correct: Bool }
        let body = try JSONEncoder().encode(Req(correct: correct))
        let data = try await request("/api/math/sessions/\(sessionId)/items/\(itemId)/selfmark",
                                     method: "POST", body: body)
        return try JSONDecoder().decode(MathSelfMarkResult.self, from: data)
    }

    /// 交卷，拿汇总分数（服务器给的，可能比本地统计准 —— resume 之前判过的题
    /// 本地没有记录时尤其有用）。
    func completeMathSession(_ sessionId: Int) async throws -> MathCompleteResult {
        let data = try await request("/api/math/sessions/\(sessionId)/complete",
                                     method: "POST", body: Data("{}".utf8))
        return try JSONDecoder().decode(MathCompleteResult.self, from: data)
    }

    /// 题目 / 老师答案的截图。"" 表示这道题没有截图（不是每道题都裁得出图），
    /// 返回 nil 让调用方退回纯文字，而不是摆一张破图占位。
    func mathImageURL(_ file: String) -> URL? {
        guard !file.isEmpty else { return nil }
        var comps = URLComponents()
        comps.scheme = "http"
        comps.host = settings.host
        comps.port = settings.port
        comps.path = "/math-images/\(file)"
        return comps.url
    }

    // MARK: - Word Wisely（每日生词积累，孩子自己录入）
    //
    // The kid's own journal: unlike the graded 听写/错题 banks this is entered
    // entirely from the app. Both roles may add/edit/delete (a fat-fingered
    // correction shouldn't wait for the parent), which is what the backend
    // enforces too.

    func wordWiseList(search: String? = nil) async throws -> [WordWiseEntry] {
        var query = ""
        if let s = search?.trimmingCharacters(in: .whitespacesAndNewlines), !s.isEmpty {
            var comps = URLComponents()
            comps.queryItems = [URLQueryItem(name: "search", value: s)]
            query = comps.percentEncodedQuery.map { "?\($0)" } ?? ""
        }
        let data = try await request("/api/wordwise" + query)
        return try JSONDecoder().decode(WordWiseListResponse.self, from: data).words
    }

    func addWordWise(word: String, sentence: String) async throws {
        struct Req: Encodable { let word: String; let sentence: String }
        let body = try JSONEncoder().encode(Req(word: word, sentence: sentence))
        _ = try await request("/api/wordwise", method: "POST", body: body)
    }

    func updateWordWise(id: Int, word: String? = nil, sentence: String? = nil) async throws {
        struct Req: Encodable { let word: String?; let sentence: String? }
        let body = try JSONEncoder().encode(Req(word: word, sentence: sentence))
        _ = try await request("/api/wordwise/\(id)", method: "PATCH", body: body)
    }

    func deleteWordWise(id: Int) async throws {
        _ = try await request("/api/wordwise/\(id)", method: "DELETE")
    }
}
