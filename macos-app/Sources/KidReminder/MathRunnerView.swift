import SwiftUI

/// Double 分数显示成 "5"，76.5 保留成 "76.5" —— Double 直接插值会变成 "5.0"。
/// （EnglishPaperPracticeView 里同名函数是 file-private 的，跨文件用不上，
/// 这里再给一份。）
private func fmtScore(_ v: Double) -> String {
    v == v.rounded() ? String(Int(v)) : String(format: "%.1f", v)
}

/// 🧮 奥数专区的一轮练习从哪来。和 ScienceSource / EpaperSource 一样，是数据驱动
/// WindowGroup 的 value（见 KidReminderApp 里 `math-runner` 那段），所以要
/// Codable + Hashable。
enum MathSource: Identifiable, Equatable, Codable, Hashable {
    /// 孩子的正常入口：优先抽一次都没做对过的题。
    case weakest
    /// 只练某一个知识点（hub 上点知识点 chip 进来的）。
    case topic(String)
    /// 全部重做（含家长已移出错题本的）。界面上没有这个入口（后台和 curl 用），
    /// 但续场时要能表示出来：openSession.mode 给 "all" 时只能映射到一个 case，
    /// 映射不到就会把那一组扔在半路（抽法不同服务器不会替我续上）。
    case all

    var id: String {
        switch self {
        case .weakest: return "weakest"
        case .topic(let t): return "topic-\(t)"
        case .all: return "all"
        }
    }

    var title: String {
        switch self {
        case .weakest: return "🧮 奥数 · 最弱优先"
        case .topic(let t): return "🧮 奥数 · \(t)"
        case .all: return "🧮 奥数 · 全部重做"
        }
    }

    /// POST /api/math/sessions 要的 mode。
    var mode: String {
        switch self {
        case .weakest: return "weakest"
        case .topic: return "topic"
        case .all: return "all"
        }
    }

    var topic: String? {
        switch self {
        case .weakest, .all: return nil
        case .topic(let t): return t
        }
    }

    /// 服务器报回来的半成品会话 → 该用哪种抽法把它续上。续场是**按抽法分档**的
    /// （线上验过：数论那半存在时 POST mode=weakest 会新开一场而不是续上它），
    /// 所以 mode 必须照原样送回去。
    static func resume(_ s: MathOpenSession) -> MathSource {
        if s.mode == "topic", !s.topic.isEmpty { return .topic(s.topic) }
        if s.mode == "all" { return .all }
        return .weakest
    }
}

/// 🧮 奥数专区唯一的做题窗口。
///
/// 这里**没有机器判分，也没有答题输入框**：题目和老师给的答案都是扫描卷的截图
/// （卷面没有文字层，截图才是唯一准的东西）。孩子在草稿纸上算，算完按
/// 「看老师的答案」对照板书，再自己判「我做对了 / 我做错了」。家长原话：不需要你
/// 做题，你只要把题目和答案截图保存好就可以了…让孩子自己做，做完之后对照老师笔记
/// 对答案，然后他自评算错还是算对。
///
/// 判过的题不重复判：服务器对同一题的第二次 selfmark 不动计数，回执回的是
/// **第一次记下的那个结论**（`alreadyMarked` 会同时告诉你是重复点击）。界面上标完
/// 之后两个大按钮就收起，只留「已记下 ✓/✗」—— 孩子不必纠结刚才是不是按错了，
/// 屏幕上显示的永远是他第一次判的那个。
///
/// 打开时如果这一档还有没做完的会话，服务器会 resume（`resumed:true`），顶部出
/// 一条「继续上次没做完的」，不当成错误。
struct MathRunnerView: View {
    @EnvironmentObject var settings: SettingsStore
    // dismissWindow，不是 dismiss：这是 openWindow 开出来的独立顶层窗口
    // （见 KidReminderApp），不是 sheet —— 为的就是要一条真有最大化按钮的标题栏。
    @Environment(\.dismissWindow) private var dismissWindow
    let source: MathSource

    private enum Phase: Equatable {
        case loading
        case running(index: Int)
        /// 题都判完了：先给汇总，交卷由孩子自己按。
        case summary
        case finishing
        case done(correct: Int, total: Int, marksEarned: Double?, marksTotal: Double?)
        case error(String)
    }

    @State private var phase: Phase = .loading
    @State private var session: MathSession?
    /// 孩子自己判过的题：itemId -> 对不对。resume 回来的 finalCorrect 也灌进这里，
    /// 所以往回翻时「已记下」那一屏还在，不用重判。
    @State private var verdicts: [Int: Bool] = [:]
    /// 已经翻开答案的题。判过的题默认就是翻开的 —— 往回翻时答案要还看得见，
    /// 孩子才能重看自己哪里想岔了。
    @State private var revealed: Set<Int> = []
    /// 右列显示题目截图还是老师板书截图。翻开答案时自动切到答案那页。
    @State private var showAnswerCrop = false
    /// 有一次 selfmark 在飞。挡住连按两次 1/2 打出去的两个请求。
    @State private var marking = false
    /// 「继续上次没做完的」横幅，按需显示，孩子点「知道了」之后不再烦他。
    @State private var showResumeBanner = false

    private var api: APIClient { APIClient(settings: settings) }
    private var paperFont: PaperFont { PaperFont(scale: settings.paperFontScale) }
    private var items: [MathSessionItem] { session?.items ?? [] }

    var body: some View {
        content
            .navigationTitle(source.title)
            // 只是下限，不是上限（和 ScienceRunnerView 一样把窗口交给 .contentMinSize
            // 去长大）。截图列要够宽板书才看得清。
            .frame(minWidth: 1000, minHeight: 740)
            .toolbar {
                ToolbarItem(placement: .automatic) {
                    Button("关闭") { dismissWindow() }
                }
                ToolbarItem(placement: .automatic) {
                    HStack(spacing: 2) {
                        Button { adjustFont(-0.1) } label: { Text("A−").font(.body.weight(.semibold)) }
                            .help("缩小文字")
                        Text("\(Int(settings.paperFontScale * 100))%")
                            .font(.caption).monospacedDigit().foregroundStyle(.secondary)
                            .frame(minWidth: 34)
                        Button { adjustFont(0.1) } label: { Text("A+").font(.body.weight(.semibold)) }
                            .help("放大文字")
                    }
                    .controlSize(.small)
                }
            }
            .task { await start() }
    }

    private func adjustFont(_ delta: CGFloat) {
        let range = SettingsStore.paperFontRange
        settings.paperFontScale = min(range.upperBound, max(range.lowerBound, settings.paperFontScale + delta))
        settings.save()
    }

    @ViewBuilder
    private var content: some View {
        switch phase {
        case .loading: ProgressView("正在准备…")
        case .running(let i): runningView(index: i)
        case .summary: summaryView
        case .finishing: ProgressView("正在交卷…")
        case .done(let correct, let total, let earned, let marks):
            doneView(correct: correct, total: total, marksEarned: earned, marksTotal: marks)
        case .error(let m):
            ContentUnavailableView("出错了", systemImage: "exclamationmark.triangle",
                description: Text(m))
                .padding()
        }
    }

    // MARK: - 做题

    private func runningView(index: Int) -> some View {
        VStack(spacing: 0) {
            if showResumeBanner { resumeBanner }
            if items.indices.contains(index) {
                questionView(item: items[index], index: index, total: items.count)
            } else {
                ProgressView().frame(maxWidth: .infinity, maxHeight: .infinity)
            }
        }
    }

    /// 横幅上写的是 session.label（服务器给的「奥数 · 最弱优先 · 8 题」）而不是
    /// source.title：resume 回来的那一轮不一定就是孩子刚点进来的那一档，这句话
    /// 要说的是实际在做的东西。
    private var resumeBanner: some View {
        HStack(spacing: 8) {
            Image(systemName: "play.circle.fill").foregroundStyle(.orange)
            Text("继续上次没做完的 · \(session?.label ?? source.title)")
                .font(.callout)
            Spacer()
            Button("知道了") { withAnimation { showResumeBanner = false } }
                .buttonStyle(.bordered).controlSize(.small)
        }
        .padding(.horizontal, 14).padding(.vertical, 8)
        .background(Color.orange.opacity(0.12))
    }

    /// 两列：左边转写的文字（题干 + 选项 + 判对错的按钮），右边截图。
    /// 截图单独占一大列，是因为它才是这题的本体 —— 转写文字只是方便读和搜，
    /// 板书里的分数、π、下标都可能转写错。
    /// 没有截图的题（image == ""）退回纯文字，整屏只用左列，不摆一个空列。
    @ViewBuilder
    private func questionView(item: MathSessionItem, index: Int, total: Int) -> some View {
        if let url = api.mathImageURL(item.image) {
            HStack(alignment: .top, spacing: 0) {
                textColumn(item: item, index: index, total: total)
                    .frame(minWidth: 320, idealWidth: 380, maxWidth: 470, maxHeight: .infinity)
                Divider()
                cropColumn(item: item, questionURL: url)
                    .frame(minWidth: 420, maxWidth: .infinity, maxHeight: .infinity)
            }
            .task(id: index) { prepare(item: item) }
        } else {
            textColumn(item: item, index: index, total: total)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .task(id: index) { prepare(item: item) }
        }
    }

    /// 换题时重置这一屏的临时状态。已判过的题答案默认就是翻开的（见 revealed）。
    private func prepare(item: MathSessionItem) {
        marking = false
        showAnswerCrop = isRevealed(item)
    }

    private func textColumn(item: MathSessionItem, index: Int, total: Int) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Text("第 \(index + 1) 题 / 共 \(total) 题").font(.headline)
                Spacer()
                Text(progressLine).font(.caption).monospacedDigit().foregroundStyle(.secondary)
            }

            HStack(spacing: 6) {
                if !item.topic.isEmpty {
                    Text(item.topic)
                        .font(.caption)
                        .padding(.horizontal, 6).padding(.vertical, 2)
                        .background(.quaternary.opacity(0.5), in: Capsule())
                }
                Text(item.isMCQ ? "选择题" : "填空题")
                    .font(.caption).foregroundStyle(.secondary)
                if item.difficulty > 0 {
                    Text("难度 \(item.difficulty)/5").font(.caption).foregroundStyle(.secondary)
                }
                if item.marks > 0 {
                    Text("\(item.marks) 分").font(.caption).foregroundStyle(.secondary)
                }
            }

            Divider()

            // 定高而不是任其长：纵向尺寸全定下来，底下判对错那两个大按钮才不会被
            // 顶出屏幕 —— ScienceRunnerView 里那种「内容高度和滚动高度互相等」的
            // 布局曾经把 AppKit 顶进 _informContainerThatSubviewsNeedUpdateConstraints
            // 的递归崩溃。
            ScrollView {
                VStack(alignment: .leading, spacing: 10) {
                    // 分数、π、下标这些就是普通字符，原样显示就行，不做任何转换。
                    Text(item.prompt).font(paperFont.scaledBody).textSelection(.enabled)
                    if let options = item.options, !options.isEmpty {
                        // 卷面上出现过 5 个选项（A–E），最后一项常是
                        // "E. None of above is correct"，所以不能假设只有 4 个。
                        VStack(alignment: .leading, spacing: 6) {
                            ForEach(options, id: \.self) { opt in
                                Text(opt)
                                    .font(paperFont.scaledCallout)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                    .padding(8)
                                    .background(Color.primary.opacity(0.04))
                                    .clipShape(RoundedRectangle(cornerRadius: 8))
                            }
                        }
                    }
                    if api.mathImageURL(item.image) == nil {
                        Text("这道题没有截图，卷面以这段文字为准。")
                            .font(paperFont.scaledCaption).foregroundStyle(.secondary)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            // 有截图时给文字定高，底下两个大按钮永远在屏幕上；没截图时这段文字
            // 就是全部卷面，给它整列的高度，别让孩子在 300pt 的窗口里滚题干。
            .frame(maxHeight: api.mathImageURL(item.image) == nil ? .infinity : 300)

            // 有截图时靠这个 Spacer 把按钮压到底部；没截图时上面那块已经自己
            // 撑满了，再加一个 Spacer 只会把半屏空间白白吃掉。
            if api.mathImageURL(item.image) != nil { Spacer(minLength: 0) }
            actionArea(item: item, index: index, total: total)
        }
        .padding(14)
    }

    // MARK: - 判对错那一块
    //
    // 三态：没翻开答案 → 「看老师的答案」；翻开了还没判 → 答案 + 两个大按钮；
    // 判过了 → 「已记下」+ 往前走。
    //
    // 键盘：每个按钮只挂**一个** shortcut。现有的几个 runner 全都是这么挂的
    // （DictationRunnerView 的 ⎵、ScienceRunnerView 的 ⌘↵），同一个按钮叠两个
    // .keyboardShortcut 谁赢是不确定的，所以 ⎵ 和 → 分给两个不同的按钮：
    // 主按钮管 ⎵，右边那颗箭头按钮管 →。← 一直在箭头按钮上。

    @ViewBuilder
    private func actionArea(item: MathSessionItem, index: Int, total: Int) -> some View {
        if let verdict = verdict(of: item) {
            markedArea(item: item, index: index, total: total, verdict: verdict)
        } else if isRevealed(item) {
            revealArea(item: item, index: index)
        } else {
            askingArea(item: item, index: index)
        }
    }

    private func askingArea(item: MathSessionItem, index: Int) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("先在草稿纸上算完，再对答案。").font(paperFont.scaledCaption).foregroundStyle(.secondary)
            HStack(spacing: 10) {
                backButton(index: index)
                Spacer()
                Button { revealAnswer(item) } label: {
                    Text("看老师的答案 👀").frame(maxWidth: .infinity).padding(.vertical, 6)
                }
                .buttonStyle(.borderedProminent)
                .keyboardShortcut(.space, modifiers: [])
                forwardButton(item: item, enabled: true)
            }
            Text("⎵ 或 → 看答案　·　1 对了　·　2 错了　·　← 上一题")
                .font(.caption).foregroundStyle(.tertiary)
        }
    }

    private func revealArea(item: MathSessionItem, index: Int) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            // 答案文字留在左列、板书截图在右列：对照时眼睛只要左右扫一遍，不用在
            // 同一个 ScrollView 里来回翻（那样最容易看着看着串行）。
            Text("老师的答案").font(paperFont.scaledCaption).bold().foregroundStyle(.secondary)
            Text(item.correctAnswer.isEmpty ? "（卷面答案见右边截图）" : item.correctAnswer)
                .font(paperFont.scaledHeadline).textSelection(.enabled)
            if !item.explanation.isEmpty {
                Text(item.explanation)
                    .font(paperFont.scaledCallout).foregroundStyle(.secondary)
                    .textSelection(.enabled)
            }
            if api.mathImageURL(item.answerImage) == nil {
                Text("这道题没有板书截图，对照上面这段答案就行。")
                    .font(paperFont.scaledCaption).foregroundStyle(.secondary)
            }
            Divider()
            HStack(spacing: 10) {
                Button { Task { await mark(item, correct: true) } } label: {
                    Text("我做对了 ✅").frame(maxWidth: .infinity).padding(.vertical, 6)
                }
                .buttonStyle(.borderedProminent)
                .tint(.green)
                .disabled(marking)
                .keyboardShortcut("1", modifiers: [])

                Button { Task { await mark(item, correct: false) } } label: {
                    Text("我做错了 ❌").frame(maxWidth: .infinity).padding(.vertical, 6)
                }
                .buttonStyle(.borderedProminent)
                .tint(.red)
                .disabled(marking)
                .keyboardShortcut("2", modifiers: [])
            }
            HStack(spacing: 10) {
                backButton(index: index)
                Spacer()
                if marking { Text("正在记…").font(.caption).foregroundStyle(.secondary) }
                // 还没判就不给往前：跳过去这道题就永远没判过了。
                forwardButton(item: item, enabled: false)
            }
            Text("1 对了　·　2 错了 —— 对照完自己判")
                .font(.caption).foregroundStyle(.tertiary)
        }
    }

    private func markedArea(item: MathSessionItem, index: Int, total: Int, verdict: Bool) -> some View {
        let isLast = index >= total - 1
        return VStack(alignment: .leading, spacing: 10) {
            Label(verdict ? "已记下：做对了 ✅" : "已记下：做错了 ❌",
                  systemImage: verdict ? "checkmark.circle.fill" : "xmark.circle.fill")
                .font(paperFont.scaledHeadline)
                .foregroundStyle(verdict ? .green : .red)
            if !verdict {
                Text("这道题会再排进以后的练习，不用现在重来。")
                    .font(paperFont.scaledCaption).foregroundStyle(.secondary)
            }
            // 答案不收起：判完还得让孩子看清自己差在哪一步（右边那列这时显示的是
            // 老师板书截图，见 prepare()）。
            if !item.correctAnswer.isEmpty {
                Text("答案 \(item.correctAnswer)")
                    .font(paperFont.scaledCallout).foregroundStyle(.secondary)
                    .textSelection(.enabled)
            }
            if !item.explanation.isEmpty {
                Text(item.explanation)
                    .font(paperFont.scaledCaption).foregroundStyle(.secondary)
                    .lineLimit(3)
                    .textSelection(.enabled)
            }
            HStack(spacing: 10) {
                backButton(index: index)
                Spacer()
                if hasNextUnmarked {
                    Button { advance() } label: {
                        Text("下一题 ➡️").frame(maxWidth: .infinity).padding(.vertical, 6)
                    }
                    .buttonStyle(.borderedProminent)
                    .keyboardShortcut(.space, modifiers: [])
                } else {
                    Button { phase = .summary } label: {
                        Text("✅ 看汇总").frame(maxWidth: .infinity).padding(.vertical, 6)
                    }
                    .buttonStyle(.borderedProminent)
                    .keyboardShortcut(.space, modifiers: [])
                }
                forwardButton(item: item, enabled: hasNextUnmarked)
            }
            Text(isLast ? "这是最后一道了" : "⎵ 或 → 下一题　·　← 上一题")
                .font(.caption).foregroundStyle(.tertiary)
        }
    }

    private func backButton(index: Int) -> some View {
        Button { goBack(to: index) } label: { Image(systemName: "arrow.left.circle") }
            .buttonStyle(.bordered)
            .controlSize(.large)
            .disabled(index <= 0)
            .help("上一题（←）")
            .keyboardShortcut(.leftArrow, modifiers: [])
    }

    /// → 那颗箭头。和 ⎵ 干同一件事：没翻开就翻开答案，判过了就往前走；
    /// 翻开还没判时禁掉（先判完再走，不然这道题就永远没判过了）。
    private func forwardButton(item: MathSessionItem, enabled: Bool) -> some View {
        Button {
            if verdict(of: item) != nil {
                advance()
            } else if !isRevealed(item) {
                revealAnswer(item)
            }
        } label: {
            Image(systemName: "arrow.right.circle")
        }
        .buttonStyle(.bordered)
        .controlSize(.large)
        .disabled(!enabled)
        .help(enabled ? "下一步（→）" : "先判对错")
        .keyboardShortcut(.rightArrow, modifiers: [])
    }

    // MARK: - 截图列

    /// 题目截图 / 老师板书，一个分段开关切来切去（和 EnglishPaperRunnerView 的
    /// 「文字 / 原文行号」一个套路）。翻开答案时自动跳到答案那页。
    private func cropColumn(item: MathSessionItem, questionURL: URL) -> some View {
        let answerURL = api.mathImageURL(item.answerImage)
        let showAnswer = showAnswerCrop && answerURL != nil
        return VStack(spacing: 0) {
            HStack(spacing: 10) {
                if answerURL != nil {
                    Picker("", selection: $showAnswerCrop) {
                        Text("题目").tag(false)
                        Text("老师的答案").tag(true)
                    }
                    .pickerStyle(.segmented)
                    .labelsHidden()
                    .fixedSize()
                } else {
                    Text("题目截图").font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
            }
            .padding(10)
            Divider()
            MathCropView(url: showAnswer ? answerURL : questionURL,
                         label: showAnswer ? "老师板书" : "题目")
        }
    }

    // MARK: - 汇总 / 交卷完成

    /// 全部判完先给汇总，**不自动交卷** —— 交卷这一下留给孩子自己按。
    /// 「回看题目」让他翻回去重看，翻完从题目屏按「看汇总」回来。
    private var summaryView: some View {
        let correct = correctCount
        let wrong = wrongCount
        let unknown = items.count - markedCount
        return ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                HStack(spacing: 10) {
                    Text("🧮").font(.system(size: 40))
                    VStack(alignment: .leading, spacing: 2) {
                        Text("这一轮都判完了").font(.title3.bold())
                        Text(session?.label ?? source.title)
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    Spacer()
                }

                HStack(spacing: 12) {
                    statTile("做对", "\(correct)/\(items.count)", .green)
                    statTile("做错", "\(wrong)", .red)
                    if unknown > 0 { statTile("没判", "\(unknown)", .secondary) }
                }

                if !topicBreakdown.isEmpty {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("按知识点").font(paperFont.scaledCaption).bold().foregroundStyle(.secondary)
                        ForEach(topicBreakdown, id: \.topic) { row in
                            HStack(spacing: 8) {
                                Text(row.topic).font(paperFont.scaledCallout)
                                Spacer(minLength: 6)
                                ProgressView(value: row.total > 0 ? Double(row.correct) / Double(row.total) : 0)
                                    .frame(width: 110)
                                Text("\(row.correct)/\(row.total)")
                                    .font(paperFont.scaledCallout).monospacedDigit()
                                    .foregroundStyle(row.correct == row.total ? .green : .primary)
                                    .frame(width: 48, alignment: .trailing)
                            }
                        }
                    }
                    .padding(12)
                    .background(.quaternary.opacity(0.3))
                    .clipShape(RoundedRectangle(cornerRadius: 10))
                }

                Text("交卷后家长在网页端就能看到这份统计。判错的题会留在轮换里。")
                    .font(paperFont.scaledCaption).foregroundStyle(.secondary)

                HStack(spacing: 10) {
                    Button("回看题目") { backToLast() }.buttonStyle(.bordered)
                    Spacer()
                    Button("交卷") { Task { await finish() } }
                        .buttonStyle(.borderedProminent)
                        .controlSize(.large)
                        .keyboardShortcut(.defaultAction)
                }
            }
            .padding(16)
            .frame(maxWidth: 660, alignment: .leading)
        }
    }

    private func statTile(_ label: String, _ value: String, _ color: Color) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(label).font(.caption).foregroundStyle(.secondary)
            Text(value).font(.title2.bold()).monospacedDigit().foregroundStyle(color)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(12)
        .background(.quaternary.opacity(0.3), in: RoundedRectangle(cornerRadius: 10))
    }

    private func doneView(correct: Int, total: Int, marksEarned: Double?, marksTotal: Double?) -> some View {
        VStack(spacing: 16) {
            Text("🎉").font(.system(size: 56))
            Text("交卷啦！做对 \(correct) / \(total) 题").font(.title2).bold()
            if let earned = marksEarned, let marks = marksTotal, marks > 0 {
                Text("得分 \(fmtScore(earned)) / \(fmtScore(marks)) 分")
                    .foregroundStyle(.secondary)
            }
            Text("判错的题会留在轮换里，下次还会抽到。")
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
            Button("关闭") { dismissWindow() }.buttonStyle(.borderedProminent)
        }
        .padding()
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    // MARK: - actions

    private func start() async {
        phase = .loading
        do {
            let s = try await api.startMathSession(mode: source.mode, topic: source.topic)
            guard !s.items.isEmpty else {
                // 服务器的中文提示本来就说得清楚（「「行程问题」里还没有题」），
                // 由 catch 分支显示；items 空是另一种情况，这里给一句对得上的。
                phase = .error("这里还没有题目，换一个知识点或者回上一页看题库统计。")
                return
            }
            session = s
            // resume 回来的已判题：finalCorrect 灌进 verdicts、答案标记成已翻开，
            // 往回翻时状态才是全的，孩子不用重判一遍。
            for item in s.items where item.answered {
                if let fc = item.finalCorrect { verdicts[item.itemId] = fc }
                revealed.insert(item.itemId)
            }
            showResumeBanner = s.resumed
            phase = phaseOf(index: resumeIndex())
        } catch {
            phase = .error(error.localizedDescription)
        }
    }

    /// 落在第一道还没判的题上。和 ScienceRunnerView 的 resumeIndex() 同一个目的
    /// （别让孩子从头再来一遍），但这里找的是「第一道没判的」而不是「判过最远的
    /// +1」：本 runner 有 ← 上一题，孩子可能往回跳过一道，用后者会把中间那道
    /// 永远跳过去。全判完时退回最后一道，由 phaseOf 直接送去汇总。
    private func resumeIndex() -> Int {
        if let i = items.firstIndex(where: { verdict(of: $0) == nil }) { return i }
        return max(0, items.count - 1)
    }

    /// 还有没判的题就继续做题，一道不剩就直接进汇总（resume 回来一份做完整的会话
    /// 时不该让孩子在最后一题上按一遍空键）。
    private func phaseOf(index: Int) -> Phase {
        items.contains { verdict(of: $0) == nil } ? .running(index: index) : .summary
    }

    private func isRevealed(_ item: MathSessionItem) -> Bool { revealed.contains(item.itemId) }

    /// 本地刚判的优先；其次才是 resume 带回来的 finalCorrect。
    private func verdict(of item: MathSessionItem) -> Bool? {
        verdicts[item.itemId] ?? (item.answered ? item.finalCorrect : nil)
    }

    private var markedCount: Int { items.filter { verdict(of: $0) != nil }.count }
    private var correctCount: Int { items.filter { verdict(of: $0) == true }.count }
    private var wrongCount: Int { items.filter { verdict(of: $0) == false }.count }
    private var hasNextUnmarked: Bool { items.contains { verdict(of: $0) == nil } }
    private var progressLine: String { "已判 \(markedCount)/\(items.count) · 对 \(correctCount)" }

    private func revealAnswer(_ item: MathSessionItem) {
        revealed.insert(item.itemId)
        // 有板书截图就把右列翻过去 —— 孩子按这个按钮就是为了看板书。
        if api.mathImageURL(item.answerImage) != nil {
            withAnimation { showAnswerCrop = true }
        }
    }

    private func mark(_ item: MathSessionItem, correct: Bool) async {
        guard let sessionId = session?.sessionId, verdict(of: item) == nil, !marking else { return }
        marking = true
        defer { marking = false }
        do {
            _ = try await api.selfMarkMath(sessionId: sessionId, itemId: item.itemId, correct: correct)
            // 本地先记上。回执里的 correct 只是回显这次送进去的值，不能当库里的
            // 最终判定用（见 MathSelfMarkResult 的注释）。
            verdicts[item.itemId] = correct
            revealed.insert(item.itemId)
            guard case .running(let at) = phase else { return }
            // 停一秒左右再跳。跳太快孩子看不见「已记下」那行，会以为自己没点上而
            // 再按一次 1/2 —— 服务器重复标记不重复计数，但他会以为这次没算上。
            try? await Task.sleep(nanoseconds: 1_100_000_000)
            guard case .running(let now) = phase, now == at else { return }
            advance()
        } catch {
            phase = .error(error.localizedDescription)
        }
    }

    /// 往前找下一道没判的（先往后找，再回头补前面用 ← 跳过的）；一道不剩就进汇总。
    private func advance() {
        guard case .running(let at) = phase else { return }
        if let i = items.indices.first(where: { $0 > at && verdict(of: items[$0]) == nil }) {
            phase = .running(index: i); return
        }
        if let i = items.indices.first(where: { $0 < at && verdict(of: items[$0]) == nil }) {
            phase = .running(index: i); return
        }
        phase = .summary
    }

    private func goBack(to index: Int) {
        guard index > 0 else { return }
        phase = .running(index: index - 1)
    }

    /// 汇总屏上的「回看题目」：回到最后一道，孩子自己往前后翻着重看，翻完从题目
    /// 屏按「看汇总」回来。
    private func backToLast() {
        phase = .running(index: max(0, items.count - 1))
    }

    private func finish() async {
        guard let sessionId = session?.sessionId else { return }
        phase = .finishing
        do {
            let r = try await api.completeMathSession(sessionId)
            // 服务器给的数优先（resume 之前判过的题本地不一定记得全），没给才退回
            // 本地统计。
            phase = .done(correct: r.correct ?? correctCount,
                          total: r.total ?? items.count,
                          marksEarned: r.scoreEarned,
                          marksTotal: r.marksTotal)
        } catch {
            phase = .error(error.localizedDescription)
        }
    }

    private struct TopicRow: Identifiable {
        let topic: String
        let correct: Int
        let total: Int
        var id: String { topic }
    }

    /// 按知识点拆开这一轮的成绩，保持题目出现的顺序 —— 孩子对得上刚才做的那几道。
    private var topicBreakdown: [TopicRow] {
        var order: [String] = []
        var acc: [String: (correct: Int, total: Int)] = [:]
        for item in items {
            let key = item.topic.isEmpty ? "未分类" : item.topic
            if acc[key] == nil { order.append(key) }
            let prev = acc[key] ?? (0, 0)
            acc[key] = (prev.correct + (verdict(of: item) == true ? 1 : 0), prev.total + 1)
        }
        return order.map { TopicRow(topic: $0, correct: acc[$0]?.correct ?? 0, total: acc[$0]?.total ?? 0) }
    }
}

/// 题目 / 老师板书的截图，单独占一大列，而且要能放大。
///
/// 截图才是这一屏唯一准的东西（卷面没有文字层，转写的 prompt 会有录入错），而裁图
/// 是 ~1400px 宽的：有的就一行式子，有的整页板书带图。缩到列宽里，一行那种直接糊
/// 掉 —— 放大不是锦上添花，是刚需。
///
/// 缩放改的是**布局宽度**（`.frame(width:)`）而不是 `scaleEffect`：后者不改布局，
/// 放大出去的部分在 ScrollView 里根本滚不到。双轴滚动 + 两指捏合 + ＋/－ 按钮都
/// 给：捏合顺手，按钮在捏合事件送不到的机器上兜底。
struct MathCropView: View {
    let url: URL?
    var label: String = "截图"

    @State private var zoom: CGFloat = 1
    /// 捏合起始时的 zoom，用来算增量 —— 不然每帧拿上一次的结果再乘一遍，越捏越飘。
    @State private var pinchBase: CGFloat?
    /// 换这个数字就重建 AsyncImage，等于重取一次（AsyncImage 没有公开的 reload）。
    @State private var reloadToken = UUID()

    private static let minZoom: CGFloat = 1
    private static let maxZoom: CGFloat = 6

    var body: some View {
        VStack(spacing: 0) {
            controls
            Divider()
            imageArea
        }
    }

    private var controls: some View {
        HStack(spacing: 6) {
            Text(label).font(.caption).foregroundStyle(.secondary)
            Spacer()
            Button { zoomBy(-0.25) } label: { Text("－") }.help("缩小截图")
            Text("\(Int(zoom * 100))%")
                .font(.caption).monospacedDigit().foregroundStyle(.secondary)
                .frame(minWidth: 42)
            Button { zoomBy(0.25) } label: { Text("＋") }.help("放大截图")
            Button("适应") { zoom = Self.minZoom }
                .disabled(zoom <= Self.minZoom)
                .help("恢复成刚好铺满这一列")
        }
        .buttonStyle(.bordered)
        .controlSize(.small)
        .padding(.horizontal, 10).padding(.vertical, 6)
    }

    private func zoomBy(_ delta: CGFloat) {
        zoom = min(Self.maxZoom, max(Self.minZoom, zoom + delta))
    }

    private var imageArea: some View {
        GeometryReader { geo in
            // 320pt 兜底：窗口被压到最窄时内容宽度不能变成 0。
            let width = max(320, geo.size.width) * zoom
            ScrollView([.horizontal, .vertical]) {
                Group {
                    if let url {
                        AsyncImage(url: url) { phase in
                            switch phase {
                            case .success(let image):
                                image.resizable()
                                    .interpolation(.high)
                                    .aspectRatio(contentMode: .fit)
                            case .empty:
                                ProgressView().frame(height: 160)
                            case .failure:
                                // 404 / 断网时别摆 macOS 那块默认的破图板 —— 孩子会
                                // 以为是卷子的问题。说清是哪张文件没取到，给个重试。
                                VStack(spacing: 6) {
                                    Image(systemName: "photo.badge.exclamationmark").font(.title2)
                                    Text("「\(label)」截图没加载出来：\(url.lastPathComponent)")
                                        .font(.caption).foregroundStyle(.secondary)
                                    Button("重试") { reloadToken = UUID() }
                                        .buttonStyle(.bordered).controlSize(.small)
                                }
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 40)
                            @unknown default:
                                ProgressView().frame(height: 160)
                            }
                        }
                        .id(reloadToken)
                    } else {
                        VStack(spacing: 6) {
                            Image(systemName: "doc.text")
                            Text("这道题没有\(label)截图")
                        }
                        .font(.callout).foregroundStyle(.secondary)
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 40)
                    }
                }
                .frame(width: width)
                .padding(10)
            }
            .gesture(
                MagnificationGesture()
                    .onChanged { value in
                        if pinchBase == nil { pinchBase = zoom }
                        zoom = min(Self.maxZoom, max(Self.minZoom, (pinchBase ?? zoom) * value))
                    }
                    .onEnded { _ in pinchBase = nil }
            )
        }
    }
}
