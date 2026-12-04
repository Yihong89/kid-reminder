// 奥数专区 API 端到端测试。自己起一个临时库的服务器实例，跑完关掉。
// 用法: node ~/kidreminder/tools/math-olympiad/test_api.mjs
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const ROOT = path.resolve(new URL("../..", import.meta.url).pathname);
const DB = path.join(os.tmpdir(), `mathapi-${Date.now()}.db`);
// 端口跟着时间戳走：上一次跑到一半崩了会留下一个占着端口的孤儿进程，
// 那它跑的就是旧代码，测试会假绿/假红，所以每次换个端口最保险。
const PORT = Number(process.env.MATH_TEST_PORT || 2100 + (Date.now() % 400));
const ADMIN = "1056";
const KID = "0626";
const BASE = `http://127.0.0.1:${PORT}`;

process.on("uncaughtException", (e) => { console.error(e); try { srv.kill("SIGTERM"); } catch {}
  fs.rmSync(DB, { force: true }); process.exit(1); });
const srv = spawn("/Users/robot/nodejs/bin/node", ["server.js"], {
  cwd: ROOT,
  env: { ...process.env, PORT: String(PORT), ADMIN_PIN: ADMIN, KID_PIN: KID, DB_PATH: DB, AI_GRADING: "0" },
  stdio: ["ignore", "pipe", "pipe"],
});
let serverLog = "";
srv.stdout.on("data", (d) => { serverLog += d; });
srv.stderr.on("data", (d) => { serverLog += d; });

async function req(method, p, { body, pin = ADMIN } = {}) {
  const headers = {};
  if (pin === "none") delete headers["X-Admin-Pin"];
  else if (pin === ADMIN) headers["X-Admin-Pin"] = ADMIN;
  else if (pin === KID) headers["X-Kid-Pin"] = KID;
  const res = await fetch(BASE + p, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  let json = null;
  try { json = await res.json(); } catch { /* binary or empty */ }
  return { status: res.status, json };
}

let pass = 0, fail = 0;
function check(name, cond, detail) {
  if (cond) { pass++; console.log(`  ✓ ${name}`); }
  else { fail++; console.log(`  ✗ ${name}${detail !== undefined ? "  -> " + JSON.stringify(detail) : ""}`); }
}

// 等服务器起来
for (let i = 0; i < 50; i++) {
  try { const r = await req("GET", "/api/health"); if (r.status === 200) break; } catch { /* not yet */ }
  await new Promise((r) => setTimeout(r, 100));
}

console.log("\n1. 批量导入（含 1 条坏数据）");
const batch = await req("POST", "/api/math/questions/batch", { body: { questions: [
  { type: "mcq", topic: "行程问题", difficulty: 4, prompt: "甲乙两地相距 240 千米，汽车每小时行 60 千米，几小时到达？",
    options: ["A. 3", "B. 4", "C. 5", "D. 6"], correctAnswer: "B", explanation: "240 ÷ 60 = 4",
    sourceRef: "test-2025-q1", marks: 2 },
  { type: "fill_blank", topic: "分数", prompt: "3/4 化成小数是多少？", correctAnswer: "0.75",
    explanation: "3 ÷ 4 = 0.75", sourceRef: "test-2025-q2", needsReview: true },
  { type: "fill_blank", topic: "计数", prompt: "缺答案的题", sourceRef: "test-2025-q3" },
] } });
check("201/200", batch.status === 200, batch);
check("新增 2 题", batch.json.added === 2, batch.json);
check("拒绝 1 题并说明原因", batch.json.rejected === 1 && /correctAnswer/.test(batch.json.errors[0].error), batch.json.errors);

console.log("\n2. MCQ 的键必须落回选项原文（不能存字母）");
const q1 = (await req("GET", "/api/math/questions?search=test-2025-q1")).json.questions[0];
check("correct_answer 存的是 'B. 4'", q1 && q1.correct_answer === "B. 4", q1 && q1.correct_answer);
check("选项 JSON 解析成数组", Array.isArray(q1.options) && q1.options.length === 4, q1 && q1.options);
check("needs_review 透传", (await req("GET", "/api/math/questions?search=test-2025-q2")).json.questions[0].needs_review === true);

console.log("\n3. 同一 sourceRef 重导入 = 更新，不产生重复，也不抹掉进度");
const again = await req("POST", "/api/math/questions/batch", { body: { questions: [
  { type: "mcq", topic: "行程问题", prompt: "（改过的题干）甲乙两地相距 240 千米？", options: ["A. 3", "B. 4", "C. 5", "D. 6"],
    correctAnswer: "B", sourceRef: "test-2025-q1" },
] } });
check("updated 1 / added 0", again.json.added === 0 && again.json.updated === 1, again.json);
const q1b = (await req("GET", "/api/math/questions?search=改过的题干")).json.questions[0];
check("题干已更新", q1b && q1b.id === q1.id, q1b && { id: q1b.id, want: q1.id });

console.log("\n4. 坏数据：选择题只给 1 个选项 / 答案不在选项里");
const bad1 = await req("POST", "/api/math/questions", { body: { type: "mcq", prompt: "x", options: ["A. 1"], correctAnswer: "A. 1" } });
check("少于 2 个选项被拒", bad1.status === 400 && /2 个选项/.test(bad1.json.error), bad1.json);
const bad2 = await req("POST", "/api/math/questions", { body: { type: "mcq", prompt: "x", options: ["A. 1", "B. 2"], correctAnswer: "E" } });
check("答案不在选项里被拒", bad2.status === 400, bad2.json);
const ok3 = await req("POST", "/api/math/questions", { body: { type: "fill_blank", prompt: "1+1=?", correctAnswer: "2", topic: "计算" } });
check("正常录入通过", ok3.status === 201, ok3.json);

console.log("\n5. 鉴权");
check("没带 PIN 读题库 401", (await req("GET", "/api/math/questions", { pin: "none" })).status === 401);
check("孩子的 PIN 读题库 401", (await req("GET", "/api/math/questions", { pin: KID })).status === 401);
check("孩子的 PIN 可以录题", (await req("POST", "/api/math/questions", { pin: KID, body: { type: "fill_blank", prompt: "孩子记的题", correctAnswer: "7", topic: "计数" } })).status === 201);

console.log("\n6. 抽题 = 正确数最低优先");
const sess = await req("POST", "/api/math/sessions", { pin: KID, body: {} });
check("201 + 有题", sess.status === 201 && sess.json.items.length > 0, sess.json);
// 奥数是对照老师手写图自评的，所以载荷里就带答案/答案图/解析，由客户端在
// 「看答案」之前藏着 —— 不像英语那样需要服务器扣着不发。
check("每题带答案和解析（客户端做完才亮）", sess.json.items.every((i) => "correctAnswer" in i && "answerImage" in i), sess.json.items[0]);
check("带 type/prompt/options/answered", sess.json.items.every((i) => i.type && i.prompt && typeof i.answered === "boolean"));
const ids = sess.json.items.map((i) => i.questionId);
check("没有重复题", new Set(ids).size === ids.length, ids);

console.log("\n7. 判分：数值等价 / 字母 / 单位");
const fill = sess.json.items.find((i) => i.type === "fill_blank");
const mcq = sess.json.items.find((i) => i.type === "mcq");
const eq = await req("POST", `/api/math/sessions/${sess.json.sessionId}/items/${fill.itemId}/submit`, { body: { answer: "四分之三" } });
check("中文答案判错", eq.json.correct === false, eq.json);
check("答错回显正确答案+解析", eq.json.correctAnswer && eq.json.explanation !== undefined, eq.json);
const eq2 = await req("POST", `/api/math/sessions/${sess.json.sessionId}/items/${mcq.itemId}/submit`, { body: { answer: "B" } });
check("只打字母也算对（选了 B=4）", eq2.json.correct === true, eq2.json);

console.log("\n8. 计数器：答对 correct_count+1，答错归零 + 连错 +1");
const wrongQ = (await req("GET", `/api/math/questions?limit=200`)).json.questions.find((x) => x.id === fill.questionId);
check("答错的题 attempts=1 wrong_count=1 wrong_streak=1 correct_count=0",
  wrongQ.attempts === 1 && wrongQ.wrong_count === 1 && wrongQ.wrong_streak === 1 && wrongQ.correct_count === 0,
  { id: wrongQ.id, attempts: wrongQ.attempts, wrong_count: wrongQ.wrong_count,
    wrong_streak: wrongQ.wrong_streak, correct_count: wrongQ.correct_count });
// 抽到哪几道是 correct_count 打平后随机定的，所以参照题只能从"这一场里没被答过"
// 的那几道里挑，不能硬指某一道题号。
const poolNow = (await req("GET", "/api/math/questions?limit=200")).json.questions;
const untouched = poolNow.find((q) => q.id !== fill.questionId && q.id !== mcq.questionId);
check("没答过的题计数还是 0", untouched && untouched.attempts === 0 && untouched.wrong_streak === 0,
  untouched && { id: untouched.id, attempts: untouched.attempts });
const q1c = (await req("GET", "/api/math/questions?search=改过的题干")).json.questions[0];
check("答对的题 correct_count=1 wrong_streak=0", q1c.attempts === 1 && q1c.correct_count === 1 && q1c.wrong_streak === 0, q1c);

console.log("\n9. 重复提交同一题不重复计数");
const dup = await req("POST", `/api/math/sessions/${sess.json.sessionId}/items/${mcq.itemId}/submit`, { body: { answer: "A" } });
const q1d = (await req("GET", "/api/math/questions?search=改过的题干")).json.questions[0];
check("attempts 还是 1", q1d.attempts === 1 && dup.status === 200, q1d);

console.log("\n10. 断点续做：再 POST /sessions 拿回同一场，带 answered 标记");
const resume = await req("POST", "/api/math/sessions", { pin: KID, body: {} });
check("resumed=true 且 sessionId 相同", resume.json.resumed === true && resume.json.sessionId === sess.json.sessionId, resume.json);
const answeredOn = resume.json.items.filter((i) => i.answered).map((i) => i.itemId).sort();
check("已答的 2 题标记 answered", answeredOn.length === 2, { answeredOn, items: resume.json.items.map((i) => [i.itemId, i.answered]) });

console.log("\n11. 交卷");
const done = await req("POST", `/api/math/sessions/${sess.json.sessionId}/complete`, { pin: KID, body: {} });
check("status=reviewed 且有分数", done.json.status === "reviewed" && done.json.total === sess.json.items.length, done.json);
check("没答的题算 unanswered", done.json.unanswered === done.json.total - 2, done.json);
const sessionsList = await req("GET", "/api/math/sessions");
check("后台能列出练习记录", sessionsList.json.sessions.some((x) => x.id === sess.json.sessionId && x.correct === 1), sessionsList.json);
const detail = await req("GET", `/api/math/sessions/${sess.json.sessionId}`);
check("详情带答案与解析", detail.json.items.every((i) => i.correctAnswer), detail.json.items[0]);

console.log("\n12. 家长移出轮换后不再被抽到");
await req("PATCH", `/api/math/questions/${q1c.id}`, { body: { inMistakeBank: false } });
const removed = (await req("GET", "/api/math/questions?mistakeBank=0")).json;
check("mistakeBank=0 列出这题", removed.questions.some((x) => x.id === q1c.id), removed.total);
check("in_mistake_bank 是布尔", removed.questions.find((x) => x.id === q1c.id).in_mistake_bank === false);
// 开一场新的，确认抽不到移出的题
await req("DELETE", `/api/math/sessions/${sess.json.sessionId}`);
const s2 = await req("POST", "/api/math/sessions", { pin: KID, body: { limit: 50 } });
check("抽题池里没有移出的题", !s2.json.items.some((i) => i.questionId === q1c.id), s2.json.items.map((i) => i.questionId));
check("裸请求续上在场的半成品", (await req("POST", "/api/math/sessions", { pin: KID, body: {} })).json.sessionId === s2.json.sessionId);
check("放回后又能抽到", (await req("PATCH", `/api/math/questions/${q1c.id}`, { body: { inMistakeBank: true } })).json.question.in_mistake_bank === true);

console.log("\n13. 按知识点抽");
// 场 12 留下的还开着；点名知识点的请求不该把它续过来（这条本身就是要验的行为），
// 所以这里先把它交掉，让"新抽一场"这件事是干净的。
await req("POST", `/api/math/sessions/${s2.json.sessionId}/complete`, { pin: KID, body: {} });
const topicSess = await req("POST", "/api/math/sessions", { pin: KID, body: { mode: "topic", topic: "分数" } });
check("只抽到该知识点的题", topicSess.status === 201 && topicSess.json.items.every((i) => i.topic === "分数"), topicSess.json);
await req("DELETE", `/api/math/sessions/${topicSess.json.sessionId}`);
const badTopic = await req("POST", "/api/math/sessions", { pin: KID, body: { mode: "topic", topic: "不存在的知识点" } });
check("空知识点给中文提示", badTopic.status === 400 && /还没有题/.test(badTopic.json.error), badTopic.json);

console.log("\n14. facets / topics / settings");
const topics = await req("GET", "/api/math/topics", { pin: KID });
check("topics 带计数", topics.json.topics.some((t) => t.topic === "行程问题" && t.total >= 1), topics.json.topics);
check("汇总 inBank/needsReview", typeof topics.json.inBank === "number" && topics.json.needsReview >= 1, topics.json);
const settings = await req("GET", "/api/settings", { pin: "none" });
const mathField = settings.json.fields.find((f) => f.key === "math.drill.limit");
// 默认值是 tuned 出来的（奥数一题十几二十分钟，一场 4 题），别把具体数字写死在这儿，
// 只验它是个正经数字、有上限、并且改了真的生效（下一行就验生效）。
check("设置里有每次抽题数", mathField && mathField.value >= 1 && mathField.value <= mathField.max, mathField);
const patched = await req("PATCH", "/api/settings", { body: { settings: { "math.drill.limit": 3 } } });
check("家长可改每次抽题数", /math\.drill\.limit/.test(JSON.stringify(patched.json)), patched.json);
await req("DELETE", `/api/math/sessions/${s2.json.sessionId}`);
const small = await req("POST", "/api/math/sessions", { pin: KID, body: {} });
check("新设置生效（限 3 题）", small.json.items.length <= 3, small.json.items.length);

console.log("\n15. 删题（连带删掉作答明细）");
const delId = small.json.items[0].questionId;
const del = await req("DELETE", `/api/math/questions/${delId}`);
check("删除成功", del.status === 200, del.json);
check("题不在了", (await req("GET", `/api/math/questions?search=${encodeURIComponent("x")}`)).json.questions.every((q) => q.id !== delId));

// 裁图导入 + 自评：这是奥数专区真正的日常流程 —— 题面是卷子裁下来的图，孩子做完
// 点开老师的手写解答对照，然后自己点「对了 / 错了」。服务器不判分，只记账。
console.log("\n16. 裁图题 + 孩子自评");
const openSess = await req("GET", "/api/math/sessions?status=x");
for (const s of openSess.json.sessions.filter((x) => x.status === "in_progress")) {
  await req(`POST`, `/api/math/sessions/${s.id}/complete`, { pin: KID, body: {} });
}
const imgBatch = await req("POST", "/api/math/questions/batch", { body: { questions: [
  { type: "fill_blank", prompt: "第 5 题（见图）", sourceRef: "decamp2026d1-q05",
    image: "decamp2026d1-q05.png", answerImage: "decamp2026d1-q05-ans.png",
    topic: "数论", difficulty: 4, needsReview: true },
] } });
check("答案只有裁图、没文字答案也能入库", imgBatch.status === 200 && imgBatch.json.added === 1, imgBatch.json);
const imgRow = (await req("GET", "/api/math/questions?search=decamp2026d1-q05")).json.questions[0];
check("image / answerImage 都存住了",
  imgRow.image === "decamp2026d1-q05.png" && imgRow.answerImage === "decamp2026d1-q05-ans.png", imgRow);
check("camelCase 和 snake_case 给的是同一份值", imgRow.correctAnswer === imgRow.correct_answer, imgRow);
const imgGet = await fetch(`${BASE}/math-images/${imgRow.image}`);
check("裁图取得到", imgGet.status === 200 && String(imgGet.headers.get("content-type")).startsWith("image/"), imgGet.status);
const traversal = await fetch(`${BASE}/math-images/..%2Fserver.js`);
check("路径穿越挡掉", traversal.status === 404, traversal.status);
// 首页要先知道有没有做了一半的一组，才敢把「继续上次」摆出来 —— 练习历史那个
// 接口只给家长，孩子手上没别的地方问。
const topicsBefore = await req("GET", "/api/math/topics", { pin: KID });
check("topics 带出没做完的那一组（还没有就是 null）",
  topicsBefore.json.openSession === null || typeof topicsBefore.json.openSession.answered === "number",
  topicsBefore.json.openSession);
const sImg = await req("POST", "/api/math/sessions", { pin: KID, body: { mode: "topic", topic: "数论" } });
const sItem = sImg.json.items.find((i) => i.questionId === imgRow.id);
check("抽到的题带答案图", sItem && sItem.answerImage === "decamp2026d1-q05-ans.png", sItem);
// mac app 的 Codable 遇到数字喂 Bool? 会整条解码失败，未作答必须是 null 而不是 0
check("没做过的题 finalCorrect 是 null 不是 0/1",
  sImg.json.items.every((i) => i.finalCorrect === null), sImg.json.items.map((i) => i.finalCorrect));
const topicsHalf = (await req("GET", "/api/math/topics", { pin: KID })).json;
check("开做之后 topics 报得出半成品进度",
  topicsHalf.openSession && topicsHalf.openSession.id === sImg.json.sessionId
    && topicsHalf.openSession.total === sImg.json.items.length && topicsHalf.openSession.answered === 0,
  topicsHalf.openSession);
const noPin = await req("POST", `/api/math/sessions/${sImg.json.sessionId}/items/${sItem.itemId}/selfmark`, { pin: "none", body: { correct: false } });
check("selfmark 孩子不用 admin pin", noPin.status === 200 && noPin.json.correct === false, noPin.json);
const mark2 = await req("POST", `/api/math/sessions/${sImg.json.sessionId}/items/${sItem.itemId}/selfmark`, { pin: KID, body: { correct: true } });
check("重复自评不重复记账", mark2.status === 200, mark2.json);
// 手滑点了第二次（结论还相反）时，界面该显示库里第一次记下那句，不能跟着最后
// 一次请求跑，否则屏幕上写「做错了」、账上记的却是对
check("重复点评回的是第一次记下的结论",
  mark2.json.correct === false && mark2.json.alreadyMarked === true, mark2.json);
const imgRow2 = (await req("GET", "/api/math/questions?search=decamp2026d1-q05")).json.questions[0];
check("attempts=1 / wrong_streak=1 / correct_count 夹在 0",
  imgRow2.attempts === 1 && imgRow2.wrong_streak === 1 && imgRow2.correct_count === 0,
  { attempts: imgRow2.attempts, wrong_streak: imgRow2.wrong_streak, correct_count: imgRow2.correct_count });
const badMark = await req("POST", `/api/math/sessions/${sImg.json.sessionId}/items/${sItem.itemId}/selfmark`, { body: {} });
check("少 correct 报 400", badMark.status === 400, badMark.json);
const doneSess = await req("POST", `/api/math/sessions/${sImg.json.sessionId}/complete`, { pin: KID, body: {} });
check("交卷回包把对错都算全（app 汇总页不必自己数）",
  doneSess.json.wrong === doneSess.json.total - doneSess.json.correct - doneSess.json.unanswered,
  doneSess.json);
check("交卷之后不再有半成品",
  (await req("GET", "/api/math/topics", { pin: KID })).json.openSession === null,
  (await req("GET", "/api/math/topics", { pin: KID })).json.openSession);
// 续上的那一半场，final_correct 已经是 1/0 了 —— 出成布尔才算得开
const resumeBool = await req("POST", "/api/math/sessions", { pin: KID, body: { mode: "all" } });
check("全部重做的标签写的是实际抽法，不写「最弱优先」",
  String(resumeBool.json.label).includes("全部重做"), resumeBool.json.label);
check("续场里的作答结果是布尔不是 0/1",
  !resumeBool.json.items.some((i) => i.finalCorrect === 0 || i.finalCorrect === 1),
  resumeBool.json.items.map((i) => i.finalCorrect));
await req("POST", `/api/math/sessions/${resumeBool.json.sessionId}/complete`, { pin: KID, body: {} });

console.log("\n17. 答错不扣正确数（家长 2026-12-04：「错误就不扣正确数就好了呀」）");
const qA = (await req("GET", "/api/math/questions?search=test-2025-q1")).json.questions[0];
check("这道先前答对过：correct_count=1", qA && qA.correct_count === 1, qA);
const sAll = await req("POST", "/api/math/sessions", { pin: KID, body: { mode: "all", limit: 20 } });
const itemA = sAll.json.items.find((i) => i.questionId === qA.id && !i.answered);
check("「全部重做」里又抽到这道", !!itemA, sAll.json.items.map((i) => [i.questionId, i.answered]));
const markWrong = await req("POST", `/api/math/sessions/${sAll.json.sessionId}/items/${itemA.itemId}/selfmark`,
  { pin: KID, body: { correct: false } });
check("这次自评点了错了", markWrong.status === 200 && markWrong.json.correct === false, markWrong.json);
const qA2 = (await req("GET", "/api/math/questions?search=test-2025-q1")).json.questions[0];
check("错了也【不回落】：correct_count 还是 1", qA2.correct_count === 1,
  { correct_count: qA2.correct_count, wrong_count: qA2.wrong_count, wrong_streak: qA2.wrong_streak });
check("连错数和错次照旧记账", qA2.wrong_streak === 1 && qA2.wrong_count === 1 && qA2.attempts === 2, qA2);
await req("POST", `/api/math/sessions/${sAll.json.sessionId}/complete`, { pin: KID, body: {} });

console.log("\n18. 服务器没报错");
check("日志里没有 error", !/-> 5\d\d/.test(serverLog), serverLog.split("\n").filter((l) => /-> 5\d\d/.test(l)));

srv.kill("SIGTERM");
fs.rmSync(DB, { force: true });
console.log(`\n${fail === 0 ? "全部通过 ✅" : "有失败 ❌"}: ${pass} passed, ${fail} failed`);
process.exit(fail === 0 ? 0 : 1);
