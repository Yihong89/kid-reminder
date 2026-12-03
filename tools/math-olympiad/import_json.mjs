#!/usr/bin/env node
// 把裁图 + 题目录入奥数题库。
//
//   node ~/kidreminder/tools/math-olympiad/import_json.mjs import-decamp2026d1.json [--dry-run]
//
// 读的是 crop_questions.py 出了一半、人手填了一半的那份 JSON：prompt / 选项 /
// 老师板书的答案 / 图名。它先检查 image、answerImage 两张图是不是真在
// ~/kidreminder/math-images/ 里（图没拷过去就导入，app 里会一片空白，最难查），
// 再 POST 给 /api/math/questions/batch。按 sourceRef 幂等，重跑不出重复题。
//
// PIN 走环境变量 ADMIN_PIN（launchd 那份 plist 里有），也可以 --pin 现场给。
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const IMAGES = path.join(ROOT, "math-images");
const argv = process.argv.slice(2);
const file = argv.find((a) => !a.startsWith("--"));
// --dry 也认：这台机器上别的脚本都用 --dry，手滑写惯了就默默往真库里写，
// 「试跑」两个字骗人比报错难查得多（Day 3 第一次就栽在这儿）。
const dryRun = argv.includes("--dry-run") || argv.includes("--dry");
const portIdx = argv.indexOf("--port");
const pinIdx = argv.indexOf("--pin");
const PORT = portIdx >= 0 ? Number(argv[portIdx + 1]) : Number(process.env.PORT || 2021);
const PIN = pinIdx >= 0 ? argv[pinIdx + 1] : process.env.ADMIN_PIN;

// 不认识的参数一律停下来：这道题的库是孩子的真实数据，宁可什么都不做。
const KNOWN = new Set(["--dry-run", "--dry", "--port", "--pin"]);
const isValue = new Set([portIdx >= 0 ? argv[portIdx + 1] : null, pinIdx >= 0 ? argv[pinIdx + 1] : null]);
const unknown = argv.filter((a) => a.startsWith("--") && !KNOWN.has(a) && !isValue.has(a));
if (unknown.length) {
  console.error(`不认识的参数：${unknown.join(" ")}。停下不写，免得把「试跑」当成真跑写进题库。`);
  console.error("可用：--dry-run（或 --dry）  --port 2021  --pin xxxx");
  process.exit(2);
}

if (!file) {
  console.error("用法: node import_json.mjs <导入用的 json> [--dry-run|--dry] [--port 2021] [--pin xxxx]");
  process.exit(2);
}
if (!PIN) {
  console.error("缺 ADMIN_PIN 环境变量（或 --pin）。");
  process.exit(2);
}

const pack = JSON.parse(fs.readFileSync(file, "utf8"));
const questions = pack.questions;
if (!Array.isArray(questions) || !questions.length) {
  console.error(`${file} 里没有 questions[]`);
  process.exit(2);
}

// 图先核一遍：裁图工具是把图拷到 math-images/ 的，名字对不上就是漏拷或拼错。
const missing = [];
for (const q of questions) {
  for (const key of ["image", "answerImage"]) {
    const f = q[key];
    if (f && !fs.existsSync(path.join(IMAGES, f))) missing.push(`${q.sourceRef || "?"} 的 ${key}: ${f}`);
  }
}
if (missing.length) {
  console.error(`✗ 有 ${missing.length} 张图不在 ${IMAGES}：\n  ` + missing.join("\n  "));
  console.error("  先跑 crop_questions.py --images-dir 把图拷过来，或者把 --images-dir 指对。");
  process.exit(1);
}

const res = await fetch(`http://127.0.0.1:${PORT}/api/math/questions/batch`, {
  method: "POST",
  headers: { "Content-Type": "application/json", "X-Admin-Pin": PIN },
  body: JSON.stringify({ questions, dryRun }),
});
const out = await res.json();
if (!res.ok) {
  console.error(`✗ HTTP ${res.status}:`, JSON.stringify(out, null, 2));
  process.exit(1);
}
console.log(`${dryRun ? "（dryRun）" : ""}新增 ${out.added}，更新 ${out.updated}，被拒 ${out.rejected}，共 ${questions.length} 题`);
for (const e of out.errors || []) console.log(`  拒: ${e.label} —— ${e.error}`);
process.exit(out.rejected ? 1 : 0);
