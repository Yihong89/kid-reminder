import SwiftUI

/// Double 分数显示成 "5"，76.5 保留成 "76.5"（和 EpaperLastResult 那条注释同一个
/// 坑：服务器哪天发个带小数的分数，用 Int 接会让整个响应解码失败）。
private func fmtScore(_ v: Double) -> String {
    v == v.rounded() ? String(Int(v)) : String(format: "%.1f", v)
}

/// 🧮 奥数专区 — 重做以前做错的奥数题。和 科学 / 英语试卷 那两屏的**根本区别**是
/// 这里没有家长批改，也没有机器判分：题目和老师的答案都是扫描卷的截图，孩子做完
/// 之后自己对照板书判对错，所以这一屏只负责说清楚「库里有什么、哪块最弱」，
/// 然后把孩子送进 `MathRunnerView`。
///
/// 和另外两屏一样，做题窗口是用 openWindow 开的独立顶层窗口（不是 sheet），
/// 为的是要一条真有最大化按钮的标题栏 —— 声明在 KidReminderApp 里。
struct MathPracticeView: View {
    @EnvironmentObject var settings: SettingsStore
    @Environment(\.openWindow) private var openWindow

    @State private var stats: MathTopicsResponse?
    @State private var loading = true
    @State private var loadError: String?

    private var api: APIClient { APIClient(settings: settings) }

    var body: some View {
        content
            .navigationTitle("奥数专区")
            .frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    @ViewBuilder
    private var content: some View {
        if settings.host.isEmpty || settings.pin.isEmpty {
            ContentUnavailableView("Not connected",
                systemImage: "antenna.radiowaves.left.and.right.slash",
                description: Text("Enter the server address and PIN in Settings."))
        } else {
            VStack(spacing: 0) {
                header
                Divider()
                body_
            }
            // 每次回到这一屏都重新拉一遍统计：刚交完一卷回来，「一次都没对过」那
            // 个数字就该变了，陈旧数字会让孩子以为没记上。
            .task(id: settings.host) { await load() }
        }
    }

    private var header: some View {
        HStack(spacing: 14) {
            Text("🧮").font(.system(size: 34))
            VStack(alignment: .leading, spacing: 2) {
                Text("奥数专区").font(.title3.bold())
                Text("重做以前做错的题：自己算，再对照老师的答案自己判对错。")
                    .font(.caption).foregroundStyle(.secondary)
            }
            Spacer()
            // 最弱优先 = 服务器默认的 mode，孩子的正常入口。这一档有没做完的一组时，
            // 再按一次就是回去接着做（服务器按抽法分档续场）；别的档的半成品由
            // 下面 resumeHint 里那颗「继续」按钮负责，不然点了别的知识点就把那组扔了。
            Button {
                openWindow(id: "math-runner", value: MathSource.weakest)
            } label: {
                Label(stats?.openSession?.mode == "weakest" ? "继续练（最弱优先）" : "开始练（最弱优先）",
                      systemImage: "play.fill")
            }
            .buttonStyle(.borderedProminent)
            .controlSize(.large)
            .disabled((stats?.inBank ?? 0) == 0)
            .help("优先抽一次都没做对过的题")
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 12)
    }

    @ViewBuilder
    private var body_: some View {
        if loading && stats == nil {
            centered { ProgressView() }
        } else if let loadError {
            centered {
                ContentUnavailableView("加载失败", systemImage: "exclamationmark.triangle",
                    description: Text(loadError))
            }
        } else if let stats, stats.total == 0 {
            // 和服务器同一句话，孩子在哪看到都是同一件事。
            centered {
                ContentUnavailableView("题库是空的", systemImage: "tray",
                    description: Text("奥数题库是空的，先在后台录几道错题。"))
            }
        } else {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    if let stats { statsCard(stats) }
                    resumeHint
                    if let stats, !stats.topics.isEmpty { topicSection(stats.topics) }
                }
                .padding(16)
                .frame(maxWidth: 760, alignment: .leading)
            }
        }
    }

    // MARK: - 题库统计

    /// 三个数各管一件事：在轮换 = 现在能练的池子；一次都没对过 = 最该练的；
    /// 待核对 = 老师自己标了「答案还不确定」，孩子对照时心里要有数。
    private func statsCard(_ s: MathTopicsResponse) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 12) {
                statTile("在轮换", "\(s.inBank)", "错题本里的题", .blue)
                statTile("一次都没对过", "\(s.neverRight)", "最该练的", .orange)
                statTile("待核对", "\(s.needsReview)", "答案等家长再确认", .purple)
            }
            Text("共 \(s.total) 题 · 选择题 \(s.mcq) · 填空题 \(s.fillBlank)")
                .font(.caption).foregroundStyle(.secondary)
        }
        .padding(12)
        .background(.quaternary.opacity(0.3))
        .clipShape(RoundedRectangle(cornerRadius: 10))
    }

    private func statTile(_ title: String, _ value: String, _ note: String, _ color: Color) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(title).font(.caption).foregroundStyle(.secondary)
            Text(value).font(.title.bold()).monospacedDigit().foregroundStyle(color)
            Text(note).font(.caption2).foregroundStyle(.secondary)
                .lineLimit(2)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(10)
        .background(Color.primary.opacity(0.04), in: RoundedRectangle(cornerRadius: 8))
    }

    // MARK: - 上次那一轮

    /// 两件事分开说：已交卷的成绩（lastSession）和做了一半的进度（openSession）。
    /// 后者是服务器专门为单位留给首页的 —— 孩子中途关了窗口，回到这一屏应当看见
    /// 「还剩 3 题」并且一键回去，而不是靠一句「再按开始练就自动接着做」：续场是
    /// 按抽法分档的，他要是点了别的知识点，那半场就永远留在原地了。
    @ViewBuilder
    private var resumeHint: some View {
        if let open = stats?.openSession {
            HStack(spacing: 10) {
                Image(systemName: "pause.circle.fill").foregroundStyle(.orange)
                VStack(alignment: .leading, spacing: 2) {
                    Text("有一组还没做完：\(open.label)").font(.callout)
                    Text("已判 \(open.answered)/\(open.total) 题 · 其中做对 \(open.correct) 题")
                        .font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
                Button(open.remaining > 0 ? "继续（还剩 \(open.remaining) 题）" : "去交卷") {
                    openWindow(id: "math-runner", value: MathSource.resume(open))
                }
                .buttonStyle(.borderedProminent)
                .keyboardShortcut(.defaultAction)
            }
            .padding(12)
            .background(Color.orange.opacity(0.12), in: RoundedRectangle(cornerRadius: 10))
        }
        if let last = stats?.lastSession {
            HStack(spacing: 10) {
                Image(systemName: "checkmark.seal.fill").foregroundStyle(.green)
                VStack(alignment: .leading, spacing: 2) {
                    Text("上次交卷：\(last.label)").font(.callout)
                    Text("得分 \(fmtScore(last.scoreEarned))/\(fmtScore(last.marksTotal)) · \(last.completedAt)")
                        .font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
            }
            .padding(12)
            .background(Color.green.opacity(0.10), in: RoundedRectangle(cornerRadius: 10))
        }
        Text("没做完的那一组会照原来的抽法自动接着做；换个知识点练就是另起一组。")
            .font(.caption).foregroundStyle(.secondary)
            .fixedSize(horizontal: false, vertical: true)
    }

    // MARK: - 按知识点练

    /// chip 上的 topic 用的是服务器给的原字符串，直接当 POST 的 topic 发回去：
    /// 这个参数是精确匹配的，自己加个「问题」二字就变成 400「「行程问题」里还没有题」。
    private func topicSection(_ topics: [MathTopicRow]) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("按知识点练").font(.headline)
            Text("点一个知识点就只练它的题（\(topics.count) 个知识点）。")
                .font(.caption).foregroundStyle(.secondary)
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 150), spacing: 10)], alignment: .leading, spacing: 10) {
                ForEach(topics) { row in
                    Button {
                        openWindow(id: "math-runner", value: MathSource.topic(row.topic))
                    } label: {
                        VStack(alignment: .leading, spacing: 3) {
                            HStack(spacing: 6) {
                                Text(row.topic).font(.callout.bold()).lineLimit(1)
                                Spacer(minLength: 4)
                                Text("\(row.total)")
                                    .font(.caption.bold()).monospacedDigit()
                                    .padding(.horizontal, 6).padding(.vertical, 1)
                                    .background(Color.primary.opacity(0.08), in: Capsule())
                            }
                            Text(row.neverRight > 0 ? "没对过 \(row.neverRight)" : "都答对过")
                                .font(.caption2)
                                .foregroundStyle(row.neverRight > 0 ? .orange : .secondary)
                            // 练过的知识点排在前面时 attempts>0，孩子能看出这块碰过没有。
                            if row.attempts > 0 {
                                Text("做过 \(row.attempts) 次").font(.caption2).foregroundStyle(.secondary)
                            }
                        }
                        .padding(10)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .background(Color.primary.opacity(0.04), in: RoundedRectangle(cornerRadius: 8))
                        .contentShape(RoundedRectangle(cornerRadius: 8))
                    }
                    .buttonStyle(.plain)
                    .help("只练「\(row.topic)」的 \(row.total) 题")
                }
            }
        }
        .padding(12)
        .background(.quaternary.opacity(0.3))
        .clipShape(RoundedRectangle(cornerRadius: 10))
    }

    private func centered<V: View>(@ViewBuilder _ inner: () -> V) -> some View {
        VStack { Spacer(); inner(); Spacer() }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    private func load() async {
        loading = true
        defer { loading = false }
        do {
            stats = try await api.mathTopics()
            loadError = nil
        } catch {
            loadError = error.localizedDescription
        }
    }
}
