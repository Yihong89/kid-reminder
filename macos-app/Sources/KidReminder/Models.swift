import Foundation

struct KidTask: Identifiable, Codable, Equatable {
    let id: Int
    let title: String
    let emoji: String
    let repeatType: String   // "daily" | "weekly" | "biweekly" | "monthly" | "once"
    let done: Bool
    let minutes: Int
    let targetDate: String?
    let countdownEnabled: Bool
    let countdownStart: Int
    let daysLeft: Int?
    let createdBy: String
    let parentOnly: Bool?

    enum CodingKeys: String, CodingKey {
        case id, title, emoji, done, minutes, targetDate, countdownEnabled, countdownStart, daysLeft, createdBy, parentOnly
        case repeatType = "repeat"
    }

    /// True when the task is 🔒 parent-only (hidden from the kid).
    var isParentOnly: Bool { parentOnly == true }

    /// Human-friendly countdown label, mirroring the web panel.
    var countdownText: String? {
        guard countdownEnabled, let d = daysLeft else { return nil }
        if d < 0 { return "⏰ \(-d)d ago" }
        if d == 0 { return "📅 Today!" }
        if d <= countdownStart { return "⏳ \(d)d" }
        return "📅 in \(d)d"
    }

    /// Repeat badge label, mirroring the web panel (nil for the default "daily").
    var repeatBadge: String? {
        repeatType == "daily" ? nil : repeatType
    }
}

struct TasksResponse: Codable {
    let today: String
    let date: String
    let tasks: [KidTask]
    let allDone: Bool?
    let stamped: Bool?
}

/// Curated emoji choices for the add-task form (matches the web panel).
let EmojiChoices: [(String, String)] = [
    ("", "none"), ("📚", "homework"), ("📝", "writing"), ("✏️", "write"), ("📖", "read"), ("📒", "notes"),
    ("🗣️", "oral"), ("🧮", "math"), ("📐", "geometry"), ("🔬", "science"), ("🧪", "lab"), ("🌍", "geography"),
    ("🎨", "art"), ("🎹", "piano"), ("🎸", "guitar"), ("🎤", "singing"), ("🎭", "drama"), ("🏊", "swimming"), ("⚽", "sports"),
    ("🧠", "focus"), ("⭐", "star"), ("📅", "deadline"), ("⏰", "time"),
]

struct PokemonInfo: Codable, Identifiable {
    let dex: Int
    let name: String
    let types: [String]
    var id: Int { dex }
}

struct StatsInfo: Codable {
    let stamps: StampBalance
    let collection: CollectionInfo
    struct StampBalance: Codable { let earned: Int; let spent: Int; let available: Int }
    struct CollectionInfo: Codable { let total: Int; let caught: [PokemonInfo]; let generations: [GenerationInfo] }
    struct GenerationInfo: Codable {
        let name: String
        let start: Int
        let end: Int
        let total: Int
        let caught: Int
        let unlocked: Bool
        let complete: Bool
    }
}

// MARK: - Dictation (听写)

struct DictationItemRef: Codable, Identifiable {
    let seq: Int
    let wordId: Int
    var id: Int { wordId }
}

struct DictationSession: Codable {
    let sessionId: Int
    let items: [DictationItemRef]
    /// How many words this set was built with. Sent by the server so the app can
    /// show the real number instead of hardcoding it — the size is a
    /// parent-editable setting (网页端「设置」), not a constant.
    let setSize: Int?
}

/// Parent-editable runtime settings, from GET /api/settings. Currently just the
/// dictation set sizes; the app only reads them to label its idle screens.
struct AppSettings: Codable {
    struct DictationSizes: Codable {
        let zh: Int
        let en: Int
    }
    let dictation: DictationSizes
}

/// One row of /api/dictation/sessions — history list (used by DictationHistoryView so
/// the kid can review their own graded results, and by the web admin's grading queue).
/// Also doubles as the `session` field of /api/dictation/sessions/:id, which is a plain
/// `SELECT *` on dictation_sessions and so doesn't carry itemCount/correctCount/
/// incorrectCount — hence those being optional even though the list endpoint always
/// sends them.
struct DictationSessionSummary: Codable, Identifiable {
    let id: Int
    let status: String // "in_progress" | "pending_grading" | "graded"
    let createdAt: String
    let completedAt: String?
    let gradedAt: String?
    let itemCount: Int?
    let correctCount: Int?
    let incorrectCount: Int?

    enum CodingKeys: String, CodingKey {
        case id, status, itemCount, correctCount, incorrectCount
        case createdAt = "created_at"
        case completedAt = "completed_at"
        case gradedAt = "graded_at"
    }
}
struct DictationSessionListResponse: Codable { let sessions: [DictationSessionSummary] }

/// One graded word within a session's detail — the actual per-word ✓/✗ the kid reviews.
struct DictationSessionDetailItem: Codable, Identifiable {
    let id: Int
    let seq: Int
    let result: String? // nil until graded; "correct" | "incorrect" once it is
    let wordId: Int
    let character: String
    let word: String
    let pinyin: String
    let sentence: String
    let level: String
    let lesson: String

    enum CodingKeys: String, CodingKey {
        case id, seq, result, character, word, pinyin, sentence, level, lesson
        case wordId = "word_id"
    }
}
struct DictationSessionDetail: Codable {
    let session: DictationSessionSummary
    let items: [DictationSessionDetailItem]
}

/// 自定义听写表: a freeform, ungraded, repeatable word/phrase/sentence list the parent
/// or kid types in themselves (not drawn from vocab_words). `itemCount` is present on
/// the list endpoint but absent from the detail endpoint's nested `list`, hence optional.
struct DictationList: Codable, Identifiable {
    let id: Int
    let name: String
    let createdBy: String
    let createdAt: String
    let itemCount: Int?

    enum CodingKeys: String, CodingKey {
        case id, name, itemCount
        case createdBy = "created_by"
        case createdAt = "created_at"
    }
}
struct DictationListsResponse: Codable { let lists: [DictationList] }

struct DictationListItem: Codable, Identifiable {
    let id: Int
    let seq: Int
    let text: String
}
struct DictationListDetail: Codable {
    let list: DictationList
    let items: [DictationListItem]
}

struct UnlockResponse: Codable {
    let ok: Bool
    let pokemon: PokemonInfo
    let generation: String?
    let generationComplete: Bool?
    let available: Int
    let caught: Int
    let total: Int
}

// MARK: - English wrong-answer practice (英语错题)

enum EnglishQuestionType: String, Codable {
    case fillBlank = "fill_blank"
    case mcq
    case sentenceTransform = "sentence_transform"
}

struct EnglishSessionItem: Codable, Identifiable {
    let itemId: Int
    let seq: Int
    let questionId: Int
    let type: EnglishQuestionType
    let topic: String
    let prompt: String
    let options: [String]?
    let needsAudio: Bool
    var id: Int { itemId }
}

struct EnglishSession: Codable {
    let sessionId: Int
    let items: [EnglishSessionItem]
}

struct EnglishAnswerResult: Codable, Equatable {
    let correct: Bool
    let correctAnswer: String
    let explanation: String
}

// MARK: - 科学 (PSLE Science open-ended)

/// PSLE awards one mark per distinct scoring point, so a Science question is never
/// simply right or wrong — it is graded point by point. Each point carries its
/// *kind*, which is what turns a miss into a diagnosis ("stopped at the
/// observation", "used an everyday word") rather than just a lost mark.
enum SciencePointKind: String, Codable {
    case observation, mechanism, keyword, data, comparison
    case variableIndependent = "variable_independent"
    case variableDependent = "variable_dependent"
    case variableControlled = "variable_controlled"
    case conclusion, aim, prediction, suggestion, definition, identification

    /// Plain-language label for the kid — "mechanism" means nothing to a 11-year-old.
    var label: String {
        switch self {
        case .observation: return "说出现象"
        case .mechanism: return "解释原理"
        case .keyword: return "科学名词"
        case .data: return "引用数据"
        case .comparison: return "两边都要说"
        case .variableIndependent: return "改变的变量"
        case .variableDependent: return "测量的变量"
        case .variableControlled: return "保持不变的变量"
        case .conclusion: return "写出结论"
        case .aim: return "实验目的"
        case .prediction: return "预测结果"
        case .suggestion: return "提出方法"
        case .definition: return "下定义"
        case .identification: return "答出名称"
        }
    }
}

/// `drawing` questions can't be answered by typing (e.g. "complete the circuit"),
/// so the practice view has to keep them out or mark them paper-only.
enum ScienceAnswerMode: String, Codable {
    case text, short, drawing
}

struct ScienceSessionItem: Codable, Identifiable {
    let itemId: Int
    let seq: Int
    let questionId: Int
    let theme: String
    let topic: String
    let questionType: String
    let answerMode: ScienceAnswerMode
    let marks: Int
    let context: String
    let prompt: String
    let image: String
    /// True if this item already has a stored answer — only meaningful on a
    /// resumed session (see POST /api/science/sessions); always false on a
    /// freshly created one. Lets the runner skip straight past already-
    /// answered items instead of restarting from question 1.
    let answered: Bool
    /// The stored auto-score for this item, present only on a resumed
    /// session's already-answered items (absent — decodes to nil — on a
    /// freshly created session, and on any resumed item not yet answered).
    /// Used by `ScienceRunnerView.start()` to rebuild the running score
    /// total (`autoSoFar`/`marksSoFar`) that would otherwise reset to 0 and
    /// undercount a resumed session's completion-screen score.
    let autoScore: Int?
    var id: Int { itemId }
}

struct ScienceSession: Codable {
    let sessionId: Int
    let items: [ScienceSessionItem]
}

/// An answer the paper's own mark scheme explicitly refuses, with the reason —
/// worth showing, since these are the near-misses that feel right.
struct ScienceDoNotAccept: Codable, Equatable {
    let answer: String
    let reason: String
}

struct ScienceMarkPointResult: Codable, Equatable, Identifiable {
    let markPointId: Int
    let seq: Int
    let pointKind: SciencePointKind
    let description: String
    let autoHit: Bool
    var id: Int { markPointId }
}

/// Deliberately carries `provisional` — the keyword verdict is a hint, and the
/// score only becomes real once a parent has reviewed it.
struct ScienceSubmitResult: Codable, Equatable {
    let autoScore: Int
    let marks: Int
    let modelAnswer: String
    let doNotAccept: [ScienceDoNotAccept]
    let provisional: Bool
    let points: [ScienceMarkPointResult]
}


// MARK: 科学 — papers + 错题本 (kid-facing browse screen)

/// One exam paper the kid can play through start to finish, in the paper's own
/// question order. `marksTotal`/`questionCount` count only non-drawing parts —
/// those are the ones a mark can actually be earned on from this screen.
struct SciencePaper: Codable, Identifiable {
    let paperKey: String
    let school: String
    let year: Int?
    let questionCount: Int
    let marksTotal: Int
    var id: String { paperKey }
}

/// `mistakeCount` rides along in the same response so the browse screen can
/// show/enable the 错题本 button without a second round trip.
struct SciencePapersResponse: Codable {
    let papers: [SciencePaper]
    let mistakeCount: Int
}

// MARK: 英语试卷 (PSLE English Paper 2 — every question, two grading tiers)

/// Where a practice set gets its questions from — mirrors ScienceSource exactly.
enum EpaperSource: Identifiable, Equatable, Codable, Hashable {
    case paper(key: String, title: String)
    case mistakes

    var id: String {
        switch self {
        case .paper(let key, _): return "epaper-\(key)"
        case .mistakes: return "epaper-mistakes"
        }
    }

    var title: String {
        switch self {
        case .paper(_, let title): return title
        case .mistakes: return "📕 错题本"
        }
    }
}

struct EpaperSessionItem: Codable, Identifiable {
    let itemId: Int
    let seq: Int
    let questionId: Int
    let section: String
    let questionType: String   // "mcq" | "fill_blank" | "oeq"
    let context: String
    let passage: String?       // full comprehension passage for this paper's oeq run
    let prompt: String
    let options: [String]?     // mcq only
    let marks: Int
    let image: String
    /// oeq only: how many separate answer boxes the printed paper gives this
    /// question (a) b) c) …) — computed by the server from the question's own
    /// wording, never from the mark points (acsj-p5-2025 Q69 wants four blanks
    /// but carries one mark point, and aitong-2025 Q68 wants two). With a single
    /// box the kid writes one long lifted sentence and the teacher zeroes it for
    /// copying. Falls back to 1.
    let blanks: Int?
    /// True if this item already has a stored answer — only meaningful on a
    /// resumed session (see POST /api/epaper/sessions); always false on a
    /// freshly created one. Lets the runner jump straight to the first
    /// unanswered step instead of restarting from question 1.
    let answered: Bool
    var id: Int { itemId }
}

struct EpaperSession: Codable {
    let sessionId: Int
    let mode: String   // "paper" | "mistakes" — mistakes mode is randomized, so the
                        // runner must not group items into shared-passage steps there.
    let items: [EpaperSessionItem]
}

/// The kid never learns right/wrong or the answer key at submit time (2026-09-09,
/// family decision after a cheating incident where the old response — which used to
/// carry `correct`/`correctAnswer`/`explanation`/oeq mark-point detail — gave that
/// away immediately). Grading still happens in full server-side; the kid only sees
/// results after a parent reviews the whole paper, via the score badge on the paper
/// list and the downloadable mistake report. This ack just confirms the answer was
/// recorded.
struct EpaperSubmitResult: Codable, Equatable {
    let questionType: String
    let marks: Int
    let submitted: Bool
}

/// The most recent fully-graded ("paper" mode) attempt at a paper — nil until
/// the kid has finished it AND the parent has reviewed every oeq question.
struct EpaperLastResult: Codable, Equatable {
    let sessionId: Int
    /// Double, not Int. "偏长扣一半" 这条判分规则会产生 .5 的分数（aitong-2025 是 76.5）。
    /// 用 Int 接会导致**整份试卷列表**解码失败 —— JSONDecoder 遇到 76.5 抛错，
    /// 而列表是一次性解析的，所以一份卷子带小数点，所有卷子都点不开。
    let scoreEarned: Double
    let marksTotal: Int
    let completedAt: String
}

struct EpaperPaper: Codable, Identifiable {
    let paperKey: String
    let school: String
    let year: Int?
    let questionCount: Int
    let marksTotal: Int
    let lastResult: EpaperLastResult?
    var id: String { paperKey }
}

struct EpaperPapersResponse: Codable {
    let papers: [EpaperPaper]
    let mistakeCount: Int
}

// MARK: - 奥数专区（重做以前做错的奥数题，孩子自评）

// 题目和答案都是扫描卷的截图（卷面没有文字层），所以一题里最值钱的东西是
// image / answerImage 那两个文件，prompt/options/correctAnswer 只是转写出来
// 方便读的文字。判分也不在服务器上：孩子对照老师板书自己按「对了 / 错了」。

/// 一个知识点的错题分布，hub 的知识点 chip 用它。`attempts` 是这个知识点下所有
/// 题被做过的总次数，练习过的知识点排在前面时 hub 就能看出「这块还没碰过」。
struct MathTopicRow: Codable, Identifiable {
    let topic: String
    let total: Int
    let neverRight: Int
    let attempts: Int
    var id: String { topic }
}

/// 最近一次**已交卷**的练习。注意它不包含做了一半的会话 —— 没做完的那次
/// /api/math/topics 里根本看不见（线上验过：会话 in_progress 时 lastSession 是
/// null），只有 POST /api/math/sessions 回来的 `resumed` 才会说出来。
struct MathLastSession: Codable {
    let id: Int
    let label: String
    /// Double，不用 Int —— 跟 EpaperLastResult 同一个教训：分数一旦哪天带小数，
    /// 用 Int 接会让**整个响应**解码失败，hub 直接变成「加载失败」。
    let scoreEarned: Double
    let marksTotal: Double
    let completedAt: String
}

/// 做了一半、还没交卷的那一组。练习历史那个接口只给家长（要 admin pin），孩子
/// 手上没别的地方能问「上次那组还剩几题」，所以 /api/math/topics 顺手带出来，
/// hub 才敢在首页摆一个「继续上次没做完的」。
struct MathOpenSession: Codable {
    let id: Int
    /// "weakest" | "topic" | "all" —— 决定「继续」该按哪种抽法回去续上它。
    let mode: String
    let topic: String
    let label: String
    let total: Int
    /// 已经判过对错的题数（判过 ≠ 做对，做对几个在 `correct`）。
    let answered: Int
    let correct: Int

    var remaining: Int { max(0, total - answered) }
}

struct MathTopicsResponse: Codable {
    let total: Int
    /// 在轮换（错题本里）的题数。
    let inBank: Int
    /// 一次都没做对过的题数。
    let neverRight: Int
    /// 老师标了「待核对」的题数 —— 答案本身还不确定，hub 要说清楚。
    let needsReview: Int
    let mcq: Int
    let fillBlank: Int
    let topics: [MathTopicRow]
    let lastSession: MathLastSession?
    /// 没有半成品时服务器给 null。带默认值，万一连的是还没升级的服务器也不至于
    /// 整屏「加载失败」。
    var openSession: MathOpenSession? = nil
}

struct MathSessionItem: Codable, Identifiable {
    let itemId: Int
    let seq: Int
    let questionId: Int
    let type: String          // "mcq" | "fill_blank"
    let topic: String
    let difficulty: Int
    let prompt: String
    /// 只有 mcq 有；填空题服务器给的是 null（不是空数组），所以必须是可选。
    /// 卷面上出现过 5 个选项（A–E），最后一项常是 "E. None of above is correct"。
    let options: [String]?
    let image: String
    let marks: Int
    let correctAnswer: String
    let explanation: String
    /// 老师板书那一段的截图。和 image 一样可能是 ""（这道题没裁出图）。
    let answerImage: String
    /// 已经判过的题 —— 只有 resume 回来的会话会带 true，新建的会话全是 false。
    let answered: Bool
    let finalCorrect: Bool?
    var id: Int { itemId }

    var isMCQ: Bool { type == "mcq" }

    enum CodingKeys: String, CodingKey {
        case itemId, seq, questionId, type, topic, difficulty, prompt, options
        case image, marks, correctAnswer, explanation, answerImage, answered, finalCorrect
    }

    /// 手写 init 只为一件事：`finalCorrect`。同一个服务器给 `answered` 的是 JSON
    /// 的 true/false，给 `finalCorrect` 的却是 SQLite 的 0/1，而 JSONDecoder 不
    /// 接受用数字填 `Bool?`（实测抛 typeMismatch）—— 用合成的解码器，**整个
    /// session 都解不出来**，「继续上次没做完的」一打开就是「加载失败」。
    /// 这里两种写法都吃。其余字段一律 decodeIfPresent 给兜底值，宁可少显示一块，
    /// 也不要一个字段没发就让整屏做题内容消失。
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        itemId = try c.decode(Int.self, forKey: .itemId)
        seq = try c.decode(Int.self, forKey: .seq)
        questionId = try c.decode(Int.self, forKey: .questionId)
        type = try c.decodeIfPresent(String.self, forKey: .type) ?? "fill_blank"
        topic = try c.decodeIfPresent(String.self, forKey: .topic) ?? ""
        difficulty = try c.decodeIfPresent(Int.self, forKey: .difficulty) ?? 0
        prompt = try c.decodeIfPresent(String.self, forKey: .prompt) ?? ""
        options = try c.decodeIfPresent([String].self, forKey: .options)
        image = try c.decodeIfPresent(String.self, forKey: .image) ?? ""
        marks = try c.decodeIfPresent(Int.self, forKey: .marks) ?? 0
        correctAnswer = try c.decodeIfPresent(String.self, forKey: .correctAnswer) ?? ""
        explanation = try c.decodeIfPresent(String.self, forKey: .explanation) ?? ""
        answerImage = try c.decodeIfPresent(String.self, forKey: .answerImage) ?? ""
        answered = try c.decodeIfPresent(Bool.self, forKey: .answered) ?? false
        if let b = try? c.decode(Bool.self, forKey: .finalCorrect) {
            finalCorrect = b
        } else {
            finalCorrect = (try? c.decode(Int.self, forKey: .finalCorrect)).map { $0 != 0 }
        }
    }
}

struct MathSession: Codable {
    let sessionId: Int
    let resumed: Bool
    let mode: String      // "weakest" | "topic" | "all"
    let topic: String
    let label: String
    let items: [MathSessionItem]
}

/// selfmark 的回执。**不要拿这里的 `correct` 当库里最终的判定**：它回显的是
/// 你这次送进去的值。线上验过 —— 先标 correct:true、再误点一次 false，回执
/// 变成 `{"correct":false,"requeued":true}`，而 complete 统计里那题仍算对（服务器
/// 只认第一次的判定）。UI 显示孩子按下的那一个，这里只用 answerImage/correctAnswer
/// 当 session 里那两个字段缺失时的兜底。
struct MathSelfMarkResult: Codable {
    /// 库里**第一次记下**的那个结论。重复点评（手滑点了第二下、网络重发）服务器
    /// 不动计数，回的还是第一次那个，不是这次送进去的值 —— 界面照这个显示，
    /// 才不会屏幕上写「做错了」而账上记的是对。
    let correct: Bool?
    /// true = 这题之前就判过了，这次是重复点击。可选：老服务器没这个字段。
    var alreadyMarked: Bool? = nil
    let requeued: Bool?
    let answerImage: String?
    let correctAnswer: String?
}

/// 交卷后的汇总。契约里写的是 `wrong`，线上发的是 `scoreEarned`/`marksTotal`
/// （奥数一题要么整题对要么错，报分数比报错题数自然），所以两边都按可选接：
/// 少哪个就不显示哪个，不让汇总屏因为服务器改字段名而整块空白。
struct MathCompleteResult: Codable {
    let status: String?
    let total: Int?
    let correct: Int?
    let wrong: Int?
    let unanswered: Int?
    let scoreEarned: Double?
    let marksTotal: Double?
}

// MARK: - Word Wisely（孩子自己积累的不认识的单词 + 例句）

/// One Word Wisely entry. created_at is the server's localtime string
/// ("YYYY-MM-DD HH:mm:ss") — the day prefix is what the list groups by, and
/// since the server runs on the kid's own timezone that day is the day the
/// word was actually met.
struct WordWiseEntry: Identifiable, Codable, Equatable {
    let id: Int
    let word: String
    let sentence: String
    let createdBy: String
    let createdAt: String

    enum CodingKeys: String, CodingKey {
        case id, word, sentence
        case createdBy = "created_by"
        case createdAt = "created_at"
    }

    var day: String { String(createdAt.prefix(10)) }
}

struct WordWiseListResponse: Codable {
    let total: Int
    let words: [WordWiseEntry]
}
