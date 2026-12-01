// 奥数判分器单测：从 server.js 里把判分函数抠出来跑，不启动服务器。
// 用法: node ~/kidreminder/tools/math-olympiad/test_grading.mjs
import fs from "node:fs";

const src = fs.readFileSync(new URL("../../server.js", import.meta.url), "utf8");
const start = src.indexOf("const MATH_ALT_SPLIT");
const end = src.indexOf('// OEQ 的"照抄检测"');
if (start < 0 || end < 0 || end < start) {
  console.error("marker not found — server.js grading block moved?");
  process.exit(1);
}
const mod = src.slice(start, end);
const { mathAnswerMatches, mathParseNumber, mathNormalizeText } = await import(
  "data:text/javascript," + encodeURIComponent(mod + "\nexport { mathAnswerMatches, mathParseNumber, mathNormalizeText };")
);

let pass = 0, fail = 0;
const t = (given, answer, expected, note, options) => {
  const got = mathAnswerMatches(given, answer, options);
  const ok = got === expected;
  if (ok) pass++; else fail++;
  console.log(`${ok ? "✓" : "✗"} ${JSON.stringify(given)} vs ${JSON.stringify(answer)}${options ? " [mcq]" : ""} -> ${got} (want ${expected})${note ? "  // " + note : ""}`);
};

console.log("--- 填空题：数值等价 ---");
t("24", "24", true);
t(" 24 ", "24", true, "首尾空格");
t("0.75", "3/4", true, "小数 = 分数");
t("3/4", "0.75", true);
t("75%", "3/4", true, "百分数 = 分数");
t("1/2", "0.5", true);
t("1 1/2", "1.5", true, "带分数");
t("1,200", "1200", true, "千分位");
t("1250", "1,250", true);
t("-7", "-7", true, "负数");
t("2*6", "12", true, "算式");
t("(4+8)/2", "6", true);
t("3.14", "π", true, "π 的近似值");
t("π", "3.14", true, "反方向");
t("22/7", "π", true);
t("2π", "6.28", true);
t("0.33", "1/3", true, "两位小数对上 1/3");
t("24.1", "24", false, "精度不对");
t("25", "24", false);
t("", "24", false, "空作答");

console.log("\n--- 填空题：单位 ---");
t("24 个", "24", true);
t("24", "24 个", true);
t("45°", "45", true);
t("36平方厘米", "36", true);
t("1.5 小时", "1.5", true);
t("96 元", "96", true);
t("1200 米", "1.2 千米", false, "换单位不自动换算（家长把答案写清楚就行）");

console.log("\n--- 填空题：多个可接受答案 ---");
t("48", "24 / 48", true);
t("24", "24 / 48", true);
t("36", "24 / 48", false);
t("3/4", "3/4 / 0.75", true, "分数里没空格，串里带空格才分隔");

console.log("\n--- 填空题：文字答案 ---");
t("奇数", "奇数", true);
t(" 偶数 ", "奇数", false);
t("无法确定", "无法确定 / 不确定", true);
t("(3,5)", "3,5", true, "括号");

console.log("\n--- 选择题 ---");
const opts = ["A. 12", "B. 15", "C. 18", "D. 21"];
t("C. 18", "C. 18", true, "点整条选项", opts);
t("C", "C. 18", true, "只打字母", opts);
t("c", "C. 18", true, "小写", opts);
t("(C)", "C. 18", true, "带括号", opts);
t("B", "C. 18", false, "选错", opts);
t("18", "C. 18", true, "只打数值部分", opts);
t("A. 12", "B. 15", false);

console.log(`\n${fail === 0 ? "全部通过" : "有失败"}: ${pass} passed, ${fail} failed`);
process.exit(fail === 0 ? 0 : 1);
