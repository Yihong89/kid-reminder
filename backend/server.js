#!/usr/bin/env node
// Kid Reminder - simple backend server (Node.js, zero dependencies)
//
// Storage: SQLite via built-in node:sqlite
// API:
//   GET  /api/health                      -> { ok, today }
//   GET  /api/tasks                       -> today's task list (kid's app)
//   POST /api/tasks                       -> create task            [X-Admin-Pin]
//   PATCH /api/tasks/:id                  -> edit task              [X-Admin-Pin]
//   DELETE /api/tasks/:id                 -> delete task            [X-Admin-Pin]
//   POST /api/tasks/:id/toggle            -> mark done / not done   (kid's app)
//   POST /api/verify                      -> check admin PIN
//   GET  / , /admin                       -> parent web admin panel
//   GET  /api/vocab                       -> search/list dictation word bank (?language=zh|en) [X-Admin-Pin]
//   POST /api/vocab                       -> add a word (body.language: "zh"|"en", default zh) [X-Admin-Pin]
//   PATCH /api/vocab/:id                  -> edit a word                     [X-Admin-Pin]
//   DELETE /api/vocab/:id                 -> delete a word                   [X-Admin-Pin]
//   GET  /api/settings                    -> parent-editable settings (open; kid app reads dictation sizes)
//   PATCH /api/settings                   -> update settings (body {settings:{key:value}})   [X-Admin-Pin]
//   POST /api/dictation/sessions          -> resume in_progress, else generate new (kid app; body.language: "zh"|"en", default zh)
//   POST /api/dictation/sessions/:id/complete -> kid finished, awaiting grading
//   GET  /api/dictation/sessions          -> list sessions (?status=)        [X-Admin-Pin or X-Kid-Pin]
//   GET  /api/dictation/sessions/:id      -> session detail w/ answers       [X-Admin-Pin or X-Kid-Pin]
//   DELETE /api/dictation/sessions/:id    -> delete a session (any status)   [X-Admin-Pin]
//   POST /api/dictation/sessions/:id/grade -> submit ✓/✗ per item            [X-Admin-Pin]
//   GET  /dictation-audio/:id.wav         -> TTS audio for a word (dsh-sister Qwen3-TTS, cached)
//   GET  /api/dictation-lists             -> list custom 听写表 (freeform, no grading)   [X-Admin-Pin or X-Kid-Pin]
//   POST /api/dictation-lists             -> create a custom list                        [X-Admin-Pin or X-Kid-Pin]
//   GET  /api/dictation-lists/:id         -> list detail w/ items                        [X-Admin-Pin or X-Kid-Pin]
//   PATCH /api/dictation-lists/:id        -> rename a list                               [X-Admin-Pin or X-Kid-Pin]
//   DELETE /api/dictation-lists/:id       -> delete a list (+ its items/audio)            [X-Admin-Pin or X-Kid-Pin]
//   POST /api/dictation-lists/:id/items   -> add a word+sentence to a list                [X-Admin-Pin or X-Kid-Pin]
//   PATCH /api/dictation-lists/:id/items/:itemId   -> edit a word                         [X-Admin-Pin or X-Kid-Pin]
//   DELETE /api/dictation-lists/:id/items/:itemId  -> remove a word                       [X-Admin-Pin or X-Kid-Pin]
//   GET  /custom-dictation-audio/:id.wav  -> TTS audio for a custom list item (cached)
//   GET  /api/english/questions           -> search/list question bank        [X-Admin-Pin]
//   POST /api/english/questions           -> add a question (app or web)      [X-Admin-Pin or X-Kid-Pin]
//   PATCH /api/english/questions/:id      -> edit a question                  [X-Admin-Pin]
//   DELETE /api/english/questions/:id     -> delete a question                [X-Admin-Pin]
//   POST /api/english/sessions            -> generate a practice set          (kid app)
//   POST /api/english/sessions/:id/items/:itemId/submit   -> auto-graded answer
//   POST /api/english/sessions/:id/items/:itemId/override -> flip a verdict once
//   POST /api/english/sessions/:id/complete -> mark a practice set finished
//   GET  /api/english/sessions             -> list practice-set history (?status=) [X-Admin-Pin]
//   GET  /api/english/sessions/:id         -> practice-set detail w/ answers       [X-Admin-Pin]
//   DELETE /api/english/sessions/:id       -> delete a practice-set record         [X-Admin-Pin]
//   GET  /english-audio/:id.wav           -> TTS audio for a spelling question (cached)
//   GET  /api/wordwise                    -> Word Wise accumulation list (?search=)  [X-Admin-Pin or X-Kid-Pin]
//   GET  /api/epaper/answers              -> 纸面题答案包: 改写+阅读的答案/得分点/翻译/思路 [X-Admin-Pin]
//   POST /api/epaper/answers              -> (re)generate the AI translation/analysis  [X-Admin-Pin]
//   POST /api/epaper/answers/grade        -> 人工批改纸面题 (判对/判错, 错题本联动)   [X-Admin-Pin]
//   POST /api/wordwise                    -> add a word + example sentence (dupes rejected)  [X-Admin-Pin or X-Kid-Pin]
//   PATCH /api/wordwise/:id               -> fix a word/sentence typo              [X-Admin-Pin or X-Kid-Pin]
//   DELETE /api/wordwise/:id              -> remove an entry                       [X-Admin-Pin or X-Kid-Pin]
//   GET  /api/math/questions              -> 奥数题库 search/list (?type=&topic=&difficulty=&mistakeBank=) [X-Admin-Pin]
//   POST /api/math/questions              -> add one 奥数题 (app or web)          [X-Admin-Pin or X-Kid-Pin]
//   POST /api/math/questions/batch        -> 批量导入 / upsert by sourceRef        [X-Admin-Pin or X-Kid-Pin]
//   PATCH /api/math/questions/:id         -> edit a question / 移出错题本           [X-Admin-Pin]
//   DELETE /api/math/questions/:id        -> delete a question                     [X-Admin-Pin]
//   GET  /api/math/topics                 -> 知识点计数 (app 筛选条 + 后台 chip 行)  [X-Admin-Pin or X-Kid-Pin]
//   POST /api/math/sessions               -> 抽一批题 (mode=weakest|topic|all)，有未做完的自动续上
//   POST /api/math/sessions/:id/items/:itemId/selfmark -> 孩子对完答案自己点「对了/错了」
//   POST /api/math/sessions/:id/items/:itemId/submit   -> 机器判分（后台测试用，正常流程走 selfmark）
//   POST /api/math/sessions/:id/complete  -> mark a practice set finished
//   GET  /api/math/sessions               -> 练习历史 (?status=)                    [X-Admin-Pin]
//   GET  /api/math/sessions/:id           -> 一次练习的详情                        [X-Admin-Pin]
//   DELETE /api/math/sessions/:id         -> 删掉一次练习记录                      [X-Admin-Pin]
//   GET  /math-images/<file>              -> 题目/答案裁图（题面从卷子 PDF 裁，见 tools/math-olympiad）；
//                                            同名路由也放行 .pdf，家长在手机上直接打开练习册打印
//
// Env vars: PORT (default 2021), ADMIN_PIN (default 1234), DB_PATH,
//           TTS_SERVICE_URL (default http://127.0.0.1:3091), TTS_INSTRUCT (voice style),
//           SAY_VOICE_ZH / SAY_VOICE_EN (macOS `say` fallback voices, used when the
//           Qwen3 TTS service is busy/unavailable after one retry)

const http = require("node:http");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const crypto = require("node:crypto");
const { execFileSync, execFile } = require("node:child_process");
const { DatabaseSync } = require("node:sqlite");

const PORT = parseInt(process.env.PORT || "2021", 10);
const ADMIN_PIN = process.env.ADMIN_PIN || "1234";
const KID_PIN = process.env.KID_PIN || "4321"; // unlock the kid view (change before deploying)
const DB_PATH = process.env.DB_PATH || path.join(__dirname, "kidreminder.db");
const ADMIN_HTML_PATH = path.join(__dirname, "admin.html");

// Local-AI second opinion on OEQ mark points the keyword matcher missed.
// Runs entirely against Ollama on this same Mac — a child's answers never leave
// the house. Opt out with AI_GRADING=0 (grading then behaves exactly as before).
const AI_GRADING = process.env.AI_GRADING !== "0";
// 判分服务：与 kid-reminder 同机的 oeq-grader（DeepSeek，3 票多数表决）。
// 原先走本机 Ollama，2026-10-17 改为调用它 —— 规则是用老师批改过的卷子校准的，
// 而且会按 point_kind 分流（textual_evidence 允许照抄、inference 要求推理）。
const OEQ_GRADER_URL = process.env.OEQ_GRADER_URL || "http://127.0.0.1:8790";
// A whole paper's worth of OEQ can queue up; keep the window short so the 10 GB
// model doesn't hold the machine in swap (it peaked at 12 GB swap while loaded).
const AI_TIMEOUT_MS = parseInt(process.env.AI_TIMEOUT_MS || "180000", 10);
// Rest reminder the kid's app pops up after finishing a paper. Server-supplied
// so this can be tuned from the plist without rebuilding and re-copying the app
// to the kid's MacBook. The app falls back to 30 if the field is absent.
const EPAPER_REST_MINUTES = parseInt(process.env.EPAPER_REST_MINUTES || "30", 10);
const SPRITES_DIR = path.join(__dirname, "sprites");
// Science question crops, produced offline by tools/science-oeq/crop_questions.py.
// Read-only like sprites/ — nothing in the server ever writes here, so there is
// no upload path to secure.
const SCIENCE_IMAGES_DIR = path.join(__dirname, "science-images");
// English Paper 2 question crops (posters/ads in the comprehension-MCQ
// section only — most of the paper is plain text). Produced offline by
// tools/english-papers/crop_questions.py. Read-only, same as science-images/.
const EPAPER_IMAGES_DIR = path.join(__dirname, "epaper-images");
// 奥数题的图和答案：题面（孩子做题时看）和老师的手写解答（做完对照用）都是从家长
// 发来的卷子 PDF 上裁出来的，由 tools/math-olympiad/crop_questions.py 生成，文件名
// <卷名>-q05.png / <卷名>-q05-ans.png，放在这里。跟 science-images/ 一样只读：
// 上传走离线工具，服务器只提供 GET，所以没有要加固的写路径。
const MATH_IMAGES_DIR = path.join(__dirname, "math-images");
const DRILLS_DIR = path.join(__dirname, "drills");
const STUDIO_URL = process.env.STUDIO_URL || "http://127.0.0.1:8001";  // Mac Studio omlx
const QWEN_MODEL = process.env.QWEN_MODEL || "qwen38-flash-next-oQ5e-unc";
// 密钥单点存放：沿用 ~/.oeq-grader.env 里的 SCIENCE_AI_KEY，这里不再抄一份明文，
// 免得两处漂移。读不到就不启动提问功能，其余路由照常。
function studioKey() {
  if (process.env.STUDIO_KEY) return process.env.STUDIO_KEY;
  try {
    for (const ln of fs.readFileSync(path.join(os.homedir(), ".oeq-grader.env"), "utf8").split("\n")) {
      if (ln.startsWith("SCIENCE_AI_KEY=")) return ln.split("=").slice(1).join("=").trim();
    }
  } catch {}
  return "";
}
const STUDIO_KEY = studioKey();       // 错题分册 + 索引页
const DICTATION_AUDIO_DIR = path.join(__dirname, "dictation-audio");
const ENGLISH_AUDIO_DIR = path.join(__dirname, "english-audio");
const CUSTOM_DICTATION_AUDIO_DIR = path.join(__dirname, "custom-dictation-audio");
// 构建好的客户端安装包（Mac app 等），由工具 scp 上来。同局域网直接从这里下载，
// 比从 GitHub Releases 快得多；GitHub 那边仍然是自动更新的正式来源。
const DOWNLOADS_DIR = path.join(__dirname, "downloads");
fs.mkdirSync(DICTATION_AUDIO_DIR, { recursive: true });
fs.mkdirSync(ENGLISH_AUDIO_DIR, { recursive: true });
fs.mkdirSync(CUSTOM_DICTATION_AUDIO_DIR, { recursive: true });
fs.mkdirSync(SCIENCE_IMAGES_DIR, { recursive: true });
fs.mkdirSync(EPAPER_IMAGES_DIR, { recursive: true });
fs.mkdirSync(MATH_IMAGES_DIR, { recursive: true });
fs.mkdirSync(DRILLS_DIR, { recursive: true });

// ---------------------------------------------------------------- TTS (dsh-sister's Qwen3-TTS, loopback-only)
// Reuses the existing dsh-sister-tts service (Qwen3-TTS-VoiceDesign on MLX) rather than
// macOS's built-in `say` — much more natural, but slower (single dedicated generation
// thread, shared with dsh-sister) and billed per request, so results are cached forever
// per word_id (see ensureDictationAudio). Uses /tts-stream, not the plain /tts endpoint:
// per the service's own docs, streaming starts producing audio in ~1s instead of paying a
// multi-second fixed per-call cost before any audio exists at all — worth it even though we
// wait for the full stream here, because it's the faster generation path for short clips.
const TTS_SERVICE_URL = process.env.TTS_SERVICE_URL || "http://127.0.0.1:3091";
const TTS_INSTRUCT = process.env.TTS_INSTRUCT ||
  "温柔知性、成熟大方的大姐姐嗓音，语速适中、吐字清晰标准，语气温暖有耐心，" +
  "像在陪伴弟弟妹妹认真学习时耐心引导、适时给予鼓励的感觉，不要撒娇卖萌。";
const TTS_INSTRUCT_EN = process.env.TTS_INSTRUCT_EN ||
  "清晰标准的英语女声朗读，语速适中偏慢、发音清楚、每个单词吐字分明，" +
  "像老师在念听写单词和例句一样，方便孩子听音辨词、练习拼写。";

// Fallback when the Qwen3 service is unavailable/backlogged (shared with dsh-sister,
// so it does get busy): macOS's built-in `say` — much lower quality, but instant and
// always available, so the kid gets *some* audio instead of a dead 🔊 button.
const SAY_VOICE_ZH = process.env.SAY_VOICE_ZH || "Tingting"; // built-in zh_CN voice
const SAY_VOICE_EN = process.env.SAY_VOICE_EN || "Samantha"; // built-in en_US voice
function synthesizeWithSay(text, voice, outFile) {
  execFileSync("say", ["-v", voice, "-o", outFile, "--file-format=WAVE", "--data-format=LEI16@22050", text], {
    timeout: 15000,
  });
}

// Tries the Qwen3 service (with one retry after a brief pause), falling back to `say`
// if both attempts fail — so a busy/unavailable TTS backend still yields *some* audio
// for the 🔊 button instead of a dead one. Writes the result straight to `file`.
//
// 自定义听写表是自由文本，语言只能按字符占比估：CJK 字符占多数就当中文，
// 明显是拉丁字母的当英文，各占一半这种拿不准的留给 auto（服务端默认）。
function langForText(text) {
  const cjk = (text.match(/[\u4e00-\u9fff]/g) || []).length;
  const latin = (text.match(/[A-Za-z]/g) || []).length;
  if (cjk === 0 && latin === 0) return null;
  return cjk >= latin ? "chinese" : "english";
}

async function synthesizeToFile(file, text, instruct, sayVoice, lang = null) {
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      fs.writeFileSync(file, await synthesizeSpeech(text, instruct, lang));
      return;
    } catch (err) {
      if (attempt === 0) await new Promise((r) => setTimeout(r, 2000));
      else console.error(`[kid-reminder] Qwen3 TTS failed twice (${err.message}), falling back to say`);
    }
  }
  synthesizeWithSay(text, sayVoice, file);
}

// Minimal canonical-PCM-WAV reader. The TTS service writes plain libsndfile PCM_16 WAVs
// (no exotic chunks), so a straightforward RIFF walk is enough — no library needed.
function parseWav(buf) {
  if (buf.toString("ascii", 0, 4) !== "RIFF" || buf.toString("ascii", 8, 12) !== "WAVE") {
    throw new Error("not a RIFF/WAVE file");
  }
  let offset = 12;
  let fmt = null, data = null;
  while (offset + 8 <= buf.length) {
    const id = buf.toString("ascii", offset, offset + 4);
    const size = buf.readUInt32LE(offset + 4);
    const body = buf.subarray(offset + 8, offset + 8 + size);
    if (id === "fmt ") {
      fmt = { channels: body.readUInt16LE(2), sampleRate: body.readUInt32LE(4), bitsPerSample: body.readUInt16LE(14) };
    } else if (id === "data") {
      data = body;
    }
    offset += 8 + size + (size % 2); // chunks are word-aligned
  }
  if (!fmt || !data) throw new Error("wav chunk missing fmt/data");
  return { ...fmt, data };
}

// Builds one canonical 16-bit PCM WAV from raw sample bytes (the inverse of parseWav).
function buildWav({ sampleRate, channels, bitsPerSample, data }) {
  const blockAlign = channels * (bitsPerSample / 8);
  const header = Buffer.alloc(44);
  header.write("RIFF", 0, "ascii");
  header.writeUInt32LE(36 + data.length, 4);
  header.write("WAVE", 8, "ascii");
  header.write("fmt ", 12, "ascii");
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(1, 20); // PCM
  header.writeUInt16LE(channels, 22);
  header.writeUInt32LE(sampleRate, 24);
  header.writeUInt32LE(sampleRate * blockAlign, 28);
  header.writeUInt16LE(blockAlign, 32);
  header.writeUInt16LE(bitsPerSample, 34);
  header.write("data", 36, "ascii");
  header.writeUInt32LE(data.length, 40);
  return Buffer.concat([header, data]);
}

// Calls /tts-stream (Server-Sent Events: `data: {"audio": "<base64 wav segment>", "isFinal": bool}`
// per ~2s segment) and stitches the segments back into one complete WAV.
async function synthesizeSpeech(text, instruct = TTS_INSTRUCT, lang = null) {
  // lang pins the model's output channel ("chinese"/"english"). Never leave
  // dictation text to the service's auto-detector: on 2026-11-23 it read an
  // unmistakably-Mandarin 听写 sentence ("慨然。他慨然答应帮助同学补习数学…")
  // as Cantonese and the kid got 粤语 for a P5 Chinese word. Callers know the
  // language; say so. (null = auto, fine for genuinely mixed content.)
  const params = { text, instruct };
  if (lang) params.lang = lang;
  const url = `${TTS_SERVICE_URL}/tts-stream?${new URLSearchParams(params)}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`tts service HTTP ${res.status}`);
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffered = "";
  let fmt = null;
  const chunks = [];
  outer: while (true) {
    const { value, done: streamDone } = await reader.read();
    if (streamDone) break;
    buffered += decoder.decode(value, { stream: true });
    let idx;
    while ((idx = buffered.indexOf("\n\n")) !== -1) {
      const rawEvent = buffered.slice(0, idx);
      buffered = buffered.slice(idx + 2);
      const lines = rawEvent.split("\n");
      const eventType = (lines.find((l) => l.startsWith("event:")) || "").slice(6).trim();
      const dataLine = lines.find((l) => l.startsWith("data:"));
      if (!dataLine) continue;
      const payload = JSON.parse(dataLine.slice(5).trim());
      if (eventType === "error") throw new Error(payload.error || "tts generation failed");
      const wav = parseWav(Buffer.from(payload.audio, "base64"));
      if (!fmt) fmt = { sampleRate: wav.sampleRate, channels: wav.channels, bitsPerSample: wav.bitsPerSample };
      chunks.push(wav.data);
      if (payload.isFinal) break outer;
    }
  }
  if (!fmt || !chunks.length) throw new Error("tts stream produced no audio");
  return buildWav({ ...fmt, data: Buffer.concat(chunks) });
}

// 听写：生成/缓存一个词的朗读音频（词语 + 例句）。每个 word_id 只合成一次，缓存成
// dictation-audio/<id>.wav；vocab_words 的文字被编辑或删除时，对应缓存会被清掉
// （见 /api/vocab 的 PATCH/DELETE），下次用到再重新生成。一次重试：TTS 服务和
// dsh-sister 共用同一条生成队列，偶尔会因为并发繁忙短暂 503，等一下再试一次；两次都
// 失败就退回本机自带的 say 朗读（音质差很多，但总比按了🔊没反应强）。
//
// inFlight 去重：一份听写表生成后会在后台预热整份表的音频（见 precacheDictationAudio），
// 如果孩子playback的请求和预热请求前后脚打到同一个 word_id，两边都等同一个 Promise，
// 不会对同一个词并发合成两次、抢同一个文件写。
const inFlightDictationAudio = new Map(); // word_id -> Promise<string filePath>
async function ensureDictationAudio(wordId, word, sentence, language) {
  const file = path.join(DICTATION_AUDIO_DIR, `${wordId}.wav`);
  if (fs.existsSync(file)) return file;
  if (inFlightDictationAudio.has(wordId)) return inFlightDictationAudio.get(wordId);
  const promise = (async () => {
    const isEn = language === "en";
    // Chinese uses the full-width period as a natural pause between word and example
    // sentence; English dictation reads the same way but with a regular period+space —
    // ASCII punctuation here, not the zh one, or the TTS mispronounces the pause.
    const text = isEn ? `${word}. ${sentence}` : `${word}。${sentence}`;
    await synthesizeToFile(file, text, isEn ? TTS_INSTRUCT_EN : TTS_INSTRUCT, isEn ? SAY_VOICE_EN : SAY_VOICE_ZH, isEn ? "english" : "chinese");
    return file;
  })();
  inFlightDictationAudio.set(wordId, promise);
  try {
    return await promise;
  } finally {
    inFlightDictationAudio.delete(wordId);
  }
}

// 后台预热：一份听写表生成/续上后，按听写顺序依次把整份表的音频合成好，这样孩子点
// "下一题"时大概率已经缓存好，不用现场等 TTS。故意串行（不是 Promise.all 并发炸一遍）——
// TTS 服务和 dsh-sister 共用同一条生成队列，并发轰炸只会让谁都变慢。已缓存的词
// ensureDictationAudio 会立刻返回，不占用生成队列。单个词失败不影响其他词继续预热，
// 也不影响孩子真正播放时按需生成的兜底路径。
function precacheDictationAudio(wordIds) {
  const getWord = db.prepare("SELECT word, sentence, language FROM vocab_words WHERE id = ?");
  (async () => {
    for (const wordId of wordIds) {
      const word = getWord.get(wordId);
      if (!word) continue;
      try {
        await ensureDictationAudio(wordId, word.word, word.sentence, word.language);
      } catch (err) {
        console.error(`[kid-reminder] precache failed for word ${wordId}: ${err.message}`);
      }
    }
  })();
}
function deleteDictationAudio(wordId) {
  try { fs.unlinkSync(path.join(DICTATION_AUDIO_DIR, `${wordId}.wav`)); } catch { /* no cache yet */ }
}

// 自定义听写表：跟 ensureDictationAudio 完全一样的缓存/去重/say兜底逻辑，只是词来自
// dictation_list_items（自由文本，不是 vocab_words），缓存到单独的目录，用
// item_id（而不是 vocab_words 的 id）做文件名，避免两边 id 撞在一起。
const inFlightCustomDictationAudio = new Map(); // list_item_id -> Promise<string filePath>
async function ensureCustomDictationAudio(itemId, text) {
  const file = path.join(CUSTOM_DICTATION_AUDIO_DIR, `${itemId}.wav`);
  if (fs.existsSync(file)) return file;
  if (inFlightCustomDictationAudio.has(itemId)) return inFlightCustomDictationAudio.get(itemId);
  const promise = (async () => {
    // 自由文本可能中文也可能英文短语，按字符占比猜一个再显式传给 TTS（宁缺毋猜时
    // 传 null=auto）。兜底 say 语音仍按表配置的中文声，与历史行为一致。
    await synthesizeToFile(file, text, TTS_INSTRUCT, SAY_VOICE_ZH, langForText(text));
    return file;
  })();
  inFlightCustomDictationAudio.set(itemId, promise);
  try {
    return await promise;
  } finally {
    inFlightCustomDictationAudio.delete(itemId);
  }
}
// 后台预热：跟 precacheDictationAudio 一样的思路，串行、跳过已缓存的、单条失败不影响
// 其他条。触发点是 GET /api/dictation-lists/:id ——家长/孩子打开"管理"或者孩子开始
// 播放这份表时都会调用，所以加完词看一眼、或者点开始听写，都会顺带把还没缓存的补上。
function precacheCustomDictationAudio(items) {
  (async () => {
    for (const item of items) {
      try {
        await ensureCustomDictationAudio(item.id, item.text);
      } catch (err) {
        console.error(`[kid-reminder] precache failed for custom list item ${item.id}: ${err.message}`);
      }
    }
  })();
}
function deleteCustomDictationAudio(itemId) {
  try { fs.unlinkSync(path.join(CUSTOM_DICTATION_AUDIO_DIR, `${itemId}.wav`)); } catch { /* no cache yet */ }
}

// Fills a fill_blank prompt's blank marker with the correct answer, for the 🔊
// replay-sentence button on spelling items. The source data uses a few different
// blank-marker conventions (bold parenthetical, escaped underscores, plain
// underscores) — try each in turn; if none match, just read prompt + answer.
// Markdown bold markers are stripped afterwards so TTS doesn't read "asterisk".
function fillBlankSentence(prompt, correctAnswer) {
  const answer = correctAnswer.split("/")[0].trim(); // first alternative only
  const blankPatterns = [/\*\*\([^)]*\)\*\*/, /\*\*\\_+\*\*/, /\\_+/, /\*\*_+\*\*/, /_{2,}/];
  let sentence = null;
  for (const p of blankPatterns) {
    if (p.test(prompt)) { sentence = prompt.replace(p, answer); break; }
  }
  if (!sentence) sentence = `${prompt} — ${answer}`;
  return sentence.replace(/\*\*/g, "");
}

// 英语错题练习：拼写题的🔊按钮朗读"填对后的完整句子"。缓存规则和听写一样，按
// question_id 存一次；题目文字被编辑/删除时缓存会被清掉，下次用到再重新生成。同样在
// Qwen3 两次都失败后退回本机 say。
async function ensureEnglishAudio(questionId, prompt, correctAnswer) {
  const file = path.join(ENGLISH_AUDIO_DIR, `${questionId}.wav`);
  if (fs.existsSync(file)) return file;
  const text = fillBlankSentence(prompt, correctAnswer);
  await synthesizeToFile(file, text, TTS_INSTRUCT_EN, SAY_VOICE_EN, "english");
  return file;
}
function deleteEnglishAudio(questionId) {
  try { fs.unlinkSync(path.join(ENGLISH_AUDIO_DIR, `${questionId}.wav`)); } catch { /* no cache yet */ }
}

// Pokémon collection: 9 generations (Kanto..Paldea). The kid spends stamps to
// randomly unlock sprites (served from sprites/<dex>.png). A generation becomes
// available once the previous one is fully caught. Non-commercial private use of
// public PokéAPI sprite art. info.json = { "<dex>": {name, types} }.
const GENERATIONS = [
  { name: "Kanto",   start: 1,   end: 151 },
  { name: "Johto",   start: 152, end: 251 },
  { name: "Hoenn",   start: 252, end: 386 },
  { name: "Sinnoh",  start: 387, end: 493 },
];
const POKEDEX_INFO = (() => {
  try { return JSON.parse(fs.readFileSync(path.join(__dirname, "sprites", "info.json"), "utf8")); }
  catch { return {}; }
})();

function pokemonInfo(dex) {
  const info = POKEDEX_INFO[String(dex)] || {};
  const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : "???");
  return { dex, name: cap(info.name || "Pokémon #" + dex), types: info.types || [] };
}

// generation index for a dex number (0-based), or null
function generationOf(dex) {
  return GENERATIONS.findIndex((g) => dex >= g.start && dex <= g.end);
}

// all dex numbers in a generation
function generationDexes(genIdx) {
  const g = GENERATIONS[genIdx];
  const out = [];
  for (let dex = g.start; dex <= g.end; dex++) out.push(dex);
  return out;
}

// which generations are playable: gen 0 always; gen N when gen N-1 fully caught
function generationAvailability(caughtSet) {
  const available = [];
  for (let i = 0; i < GENERATIONS.length; i++) {
    const prevDone = i === 0 || generationDexes(i - 1).every((dex) => caughtSet.has(dex));
    available.push(prevDone);
  }
  return available;
}

// ---------------------------------------------------------------- database
const db = new DatabaseSync(DB_PATH);
db.exec(`
  CREATE TABLE IF NOT EXISTS tasks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    emoji           TEXT NOT NULL DEFAULT '',
    recurring       INTEGER NOT NULL DEFAULT 1,   -- legacy column, kept for migration; use repeat
    repeat          TEXT NOT NULL DEFAULT 'daily',-- daily | weekly | biweekly | monthly | once
    active          INTEGER NOT NULL DEFAULT 1,
    sort            INTEGER NOT NULL DEFAULT 0,
    target_date     TEXT,                          -- task date / schedule anchor / countdown target
    countdown_enabled INTEGER NOT NULL DEFAULT 0,  -- show a countdown towards target_date
    countdown_start INTEGER NOT NULL DEFAULT 7,    -- days before target when countdown activates
    created_by      TEXT NOT NULL DEFAULT 'admin', -- "admin" | "kid" (kids can only delete their own)
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS completions (
    task_id      INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    date         TEXT NOT NULL,              -- YYYY-MM-DD (server-local)
    minutes      INTEGER NOT NULL DEFAULT 0, -- time spent completing, entered when marked done
    completed_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (task_id, date)
  );
  CREATE TABLE IF NOT EXISTS stamps (
    date         TEXT PRIMARY KEY,           -- YYYY-MM-DD (one stamp per day)
    note         TEXT NOT NULL DEFAULT '',   -- e.g. "All tasks done!"
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS unlocks (
    dex          INTEGER PRIMARY KEY,        -- 1..151 which Pokémon was unlocked
    unlocked_at  TEXT NOT NULL DEFAULT (datetime('now'))
  );
  -- Who changed what, so questions like "who awarded these 5 stamps?" have an
  -- answer. Only mutating /api calls are recorded (see AUDIT_PATHS). Stores the
  -- role a request authenticated AS — never the PIN it used.
  CREATE TABLE IF NOT EXISTS audit_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    at           TEXT NOT NULL DEFAULT (datetime('now')),  -- UTC, like every other table here
    role         TEXT NOT NULL,              -- 'admin' | 'kid' | 'none'
    ip           TEXT NOT NULL DEFAULT '',
    method       TEXT NOT NULL,
    path         TEXT NOT NULL,              -- includes ?query when present
    status       INTEGER NOT NULL,           -- response status, so rejected attempts are visible too
    detail       TEXT NOT NULL DEFAULT ''    -- truncated JSON of the request body
  );
  CREATE INDEX IF NOT EXISTS idx_audit_at ON audit_log(at);
  CREATE TABLE IF NOT EXISTS vocab_words (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    language     TEXT NOT NULL DEFAULT 'zh',   -- 'zh' now; 'en' later for English dictation
    level        TEXT NOT NULL,                 -- P1..P6
    lesson_index INTEGER NOT NULL,
    lesson       TEXT NOT NULL,                 -- e.g. "第一课"
    category     TEXT NOT NULL,                 -- 'read' (识读字) | 'write' (识写字)
    character    TEXT NOT NULL,                 -- the base 生字
    word         TEXT NOT NULL,                 -- compound word (词语)
    pinyin       TEXT NOT NULL,
    sentence     TEXT NOT NULL,                 -- example sentence
    correct_count INTEGER NOT NULL DEFAULT 0,   -- 听写正确数：答对+1，答错-1，用来加权随机出题
    source       TEXT NOT NULL DEFAULT 'manual',
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE UNIQUE INDEX IF NOT EXISTS vocab_words_unique
    ON vocab_words (language, level, lesson_index, category, character, word);
  CREATE TABLE IF NOT EXISTS dictation_sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    status       TEXT NOT NULL DEFAULT 'in_progress', -- in_progress | pending_grading | graded
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    graded_at    TEXT
  );
  CREATE TABLE IF NOT EXISTS dictation_items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES dictation_sessions(id) ON DELETE CASCADE,
    word_id    INTEGER NOT NULL REFERENCES vocab_words(id),
    seq        INTEGER NOT NULL,      -- 1..N, the order it was/will be dictated in
    result     TEXT                    -- NULL (ungraded) | 'correct' | 'incorrect'
  );
  -- 自定义听写表: freeform text entries the parent or kid type in themselves (not drawn
  -- from vocab_words — could be anything: a single word, a phrase, a whole sentence,
  -- e.g. this week's spelling list, or a set of sentences to dictate). No grading, no
  -- session/progress tracking: the app just fetches the list and plays through it in a
  -- fixed order, any number of times.
  CREATE TABLE IF NOT EXISTS dictation_lists (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    created_by TEXT NOT NULL DEFAULT 'admin', -- 'admin' | 'kid'
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS dictation_list_items (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    list_id INTEGER NOT NULL REFERENCES dictation_lists(id) ON DELETE CASCADE,
    seq     INTEGER NOT NULL,     -- fixed playback order, 1..N
    text    TEXT NOT NULL          -- read aloud as-is; a word, a phrase, or a whole sentence
  );
  CREATE TABLE IF NOT EXISTS english_questions (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    type           TEXT NOT NULL,                -- 'fill_blank' | 'mcq' | 'sentence_transform'
    topic          TEXT NOT NULL DEFAULT '',      -- e.g. "Grammar: Verb Tenses", "Spelling Errors"
    prompt         TEXT NOT NULL,                 -- the question sentence, with a blank
    options        TEXT,                          -- JSON array of 4 strings, mcq only; NULL otherwise
    correct_answer TEXT NOT NULL,                 -- may contain "alt1 / alt2 / alt3" — any counts as correct
    explanation    TEXT NOT NULL DEFAULT '',       -- shown after answering, regardless of right/wrong
    needs_audio    INTEGER NOT NULL DEFAULT 0,    -- 1 = show a 🔊 replay-sentence button (spelling items)
    correct_count  INTEGER NOT NULL DEFAULT 0,    -- answer +1 / wrong -1, floored at 0 — same as vocab_words
    source_number  INTEGER,                        -- original wrong-answers.md question number, if imported
    source         TEXT NOT NULL DEFAULT 'manual', -- 'wrong-answers-import' | 'manual'
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS english_quiz_sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    status       TEXT NOT NULL DEFAULT 'in_progress', -- in_progress | completed
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT
  );
  CREATE TABLE IF NOT EXISTS english_quiz_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER NOT NULL REFERENCES english_quiz_sessions(id),
    question_id INTEGER NOT NULL REFERENCES english_questions(id),
    seq         INTEGER NOT NULL,
    answer      TEXT,                 -- what the kid typed/picked
    result      TEXT,                 -- NULL (not yet answered) | 'correct' | 'incorrect'
    overridden  INTEGER NOT NULL DEFAULT 0  -- 1 if the kid flipped an auto-grade via self-override
  );

  -- 科学 (PSLE Science open-ended). Unlike the English bank, a question is NOT
  -- scored right/wrong: PSLE awards one mark per distinct scoring point, so a
  -- question is stored decomposed into its mark points and graded per point.
  -- Each point is tagged with its KIND, which is what makes the diagnosis work:
  -- a missed point says *which* answering technique failed (stopped at the
  -- observation, used an everyday word, ignored the data, missed the controlled
  -- variable), not merely that a mark was lost.
  CREATE TABLE IF NOT EXISTS science_questions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source_ref    TEXT NOT NULL,        -- e.g. 'acsj-2025-q31b'; unique, makes re-import idempotent
    school        TEXT NOT NULL DEFAULT '',
    year          INTEGER,
    question_no   INTEGER,
    part          TEXT NOT NULL DEFAULT '',
    theme         TEXT NOT NULL DEFAULT '',  -- Diversity | Cycles | Systems | Interactions | Energy
    topic         TEXT NOT NULL DEFAULT '',
    question_type TEXT NOT NULL DEFAULT '',  -- explain | predict_explain | compare | data | experimental_design | draw_label
    answer_mode   TEXT NOT NULL DEFAULT 'text', -- text | short | drawing ('drawing' can't be typed)
    marks         INTEGER NOT NULL,
    context       TEXT NOT NULL DEFAULT '',    -- shared stem shown above the prompt
    prompt        TEXT NOT NULL,
    model_answer  TEXT NOT NULL DEFAULT '',
    image         TEXT NOT NULL DEFAULT '',    -- filename in science-images/
    do_not_accept TEXT NOT NULL DEFAULT '',    -- JSON [{answer, reason}] from the paper's own scheme
    attempts      INTEGER NOT NULL DEFAULT 0,
    -- Unfloored on purpose. The English bank floors this at 0 (server.js
    -- correct_count = MAX(0, ...)), which makes "wrong once" and "wrong eight
    -- times" indistinguishable and breaks weakest-first selection.
    score_total   INTEGER NOT NULL DEFAULT 0,  -- marks earned across all attempts
    -- Groups questions into one paper (e.g. 'acsj-2025') and orders them within
    -- it, so "做完整张卷子" can replay the exam's own question order.
    paper_key     TEXT NOT NULL DEFAULT '',
    paper_seq     INTEGER NOT NULL DEFAULT 0,
    -- Follows the final verdict: a reviewed miss sets this to 1, and a reviewed
    -- full-marks answer sets it back to 0. It used to be sticky (never
    -- auto-cleared) so the parent alone decided when something was mastered, but
    -- that left questions in 错题本 long after they had been re-graded correct —
    -- 34 of 123 flags across the prelim papers. PATCH inMistakeBank still works
    -- for an explicit parent override in either direction.
    in_mistake_bank INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE UNIQUE INDEX IF NOT EXISTS science_questions_ref ON science_questions(source_ref);

  CREATE TABLE IF NOT EXISTS science_mark_points (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL REFERENCES science_questions(id),
    seq         INTEGER NOT NULL,
    point_kind  TEXT NOT NULL,        -- mechanism | observation | keyword | data | comparison | ...
    description TEXT NOT NULL DEFAULT '',  -- model phrasing, shown after answering
    keywords    TEXT NOT NULL DEFAULT '',  -- JSON [[a,b],[c]] = (a OR b) AND c
    any_of      TEXT NOT NULL DEFAULT '',  -- JSON [[groups],[groups]] for the scheme's "Any two"
    need_n      INTEGER NOT NULL DEFAULT 0 -- how many of any_of must match
  );
  CREATE INDEX IF NOT EXISTS science_mark_points_q ON science_mark_points(question_id);

  -- Parent-reviewed, like dictation — not auto-graded like English. The keyword
  -- verdict is provisional and only speeds the review up.
  CREATE TABLE IF NOT EXISTS science_sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    status       TEXT NOT NULL DEFAULT 'in_progress', -- in_progress | pending_review | reviewed
    -- 'paper' = one full exam paper in its own order; 'mistakes' = the 错题本
    -- pool in random order; 'weakest' = the original weakest-first pool
    -- (kept for admin/testing, not offered in the app UI anymore).
    mode         TEXT NOT NULL DEFAULT 'weakest',
    paper_key    TEXT NOT NULL DEFAULT '',
    -- school/year are denormalized from the paper's questions at session-create
    -- time, purely so a session list can show "ACS(J) 2025" without a join.
    school       TEXT NOT NULL DEFAULT '',
    year         INTEGER,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    reviewed_at  TEXT
  );
  CREATE TABLE IF NOT EXISTS science_session_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER NOT NULL REFERENCES science_sessions(id),
    question_id INTEGER NOT NULL REFERENCES science_questions(id),
    seq         INTEGER NOT NULL,
    answer      TEXT,
    auto_score  INTEGER,               -- NULL until answered
    final_score INTEGER                -- NULL until a parent reviews
  );
  CREATE INDEX IF NOT EXISTS science_session_items_s ON science_session_items(session_id);
  -- One row per mark point per answer. This table is the point of the whole
  -- design: without it "which kind of point does he keep missing?" is
  -- unanswerable.
  CREATE TABLE IF NOT EXISTS science_item_points (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id       INTEGER NOT NULL REFERENCES science_session_items(id),
    mark_point_id INTEGER NOT NULL REFERENCES science_mark_points(id),
    auto_hit      INTEGER NOT NULL DEFAULT 0,
    final_hit     INTEGER               -- NULL until reviewed; then 0/1
  );
  CREATE INDEX IF NOT EXISTS science_item_points_i ON science_item_points(item_id);

  -- 英语试卷 (PSLE English Paper 2, every question — not just the open-ended
  -- ones). Two grading tiers live in one table, picked by question_type:
  -- mcq/fill_blank are objectively right or wrong and grade instantly at
  -- submit; oeq (the ~10 comprehension questions per paper) is decomposed
  -- into mark points and graded like science — provisional until a parent
  -- reviews it. Mirrors science_questions' paper_key/paper_seq/
  -- in_mistake_bank shape closely on purpose.
  CREATE TABLE IF NOT EXISTS epaper_questions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source_ref    TEXT NOT NULL,        -- e.g. 'aitong-2025-q1'; unique, idempotent re-import
    paper_key     TEXT NOT NULL,        -- e.g. 'aitong-2025'
    paper_seq     INTEGER NOT NULL,     -- original question order in the paper
    school        TEXT NOT NULL DEFAULT '',
    year          INTEGER,
    section       TEXT NOT NULL DEFAULT '',   -- grammar_mcq | vocab_mcq | cloze_mcq |
                                                -- comprehension_mcq | cloze_wordbank |
                                                -- editing | cloze_open | synthesis |
                                                -- comprehension_oeq
    question_type TEXT NOT NULL,         -- 'mcq' | 'fill_blank' | 'oeq'  (grading path)
    context       TEXT NOT NULL DEFAULT '', -- shared passage/cloze text shown above the prompt
    passage       TEXT NOT NULL DEFAULT '', -- full comprehension passage (one paper's oeq article)
    prompt        TEXT NOT NULL,
    options       TEXT,                  -- JSON array of strings, mcq only
    correct_answer TEXT,                 -- mcq/fill_blank only; "alt1 / alt2" = either counts
    marks         INTEGER NOT NULL DEFAULT 1,
    image         TEXT NOT NULL DEFAULT '',  -- filename in epaper-images/, posters/ads only
    explanation   TEXT NOT NULL DEFAULT '',  -- shown after grading; doubles as oeq model answer
    attempts      INTEGER NOT NULL DEFAULT 0,
    score_total   INTEGER NOT NULL DEFAULT 0,   -- unfloored, same reasoning as science
    in_mistake_bank INTEGER NOT NULL DEFAULT 0, -- follows the final verdict, all tiers
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE UNIQUE INDEX IF NOT EXISTS epaper_questions_ref ON epaper_questions(source_ref);
  CREATE INDEX IF NOT EXISTS epaper_questions_paper ON epaper_questions(paper_key, paper_seq);

  CREATE TABLE IF NOT EXISTS epaper_mark_points (   -- rows only for question_type = 'oeq'
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL REFERENCES epaper_questions(id),
    seq         INTEGER NOT NULL,
    point_kind  TEXT NOT NULL,   -- keyword | textual_evidence | inference | multi_part
    description TEXT NOT NULL DEFAULT '',
    keywords    TEXT NOT NULL DEFAULT ''   -- JSON [[a,b],[c]] = (a OR b) AND c
  );
  CREATE INDEX IF NOT EXISTS epaper_mark_points_q ON epaper_mark_points(question_id);

  -- AI 生成的家长辅助内容（DeepSeek via oeq-grader），按内容哈希自动失效：
  -- kind='passage' ref=paper_key，kind='question' ref=source_ref。
  CREATE TABLE IF NOT EXISTS epaper_ai (
    kind         TEXT NOT NULL,
    ref          TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    zh           TEXT NOT NULL,
    model        TEXT NOT NULL DEFAULT '',
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (kind, ref)
  );

  CREATE TABLE IF NOT EXISTS epaper_sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    mode         TEXT NOT NULL DEFAULT 'paper',  -- 'paper' | 'mistakes'
    paper_key    TEXT NOT NULL DEFAULT '',
    status       TEXT NOT NULL DEFAULT 'in_progress', -- in_progress -> reviewed (no oeq items)
                                                          -- or -> pending_review -> reviewed
    score_earned INTEGER,
    marks_total  INTEGER,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    reviewed_at  TEXT
  );

  CREATE TABLE IF NOT EXISTS epaper_session_items (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id     INTEGER NOT NULL REFERENCES epaper_sessions(id),
    question_id    INTEGER NOT NULL REFERENCES epaper_questions(id),
    seq            INTEGER NOT NULL,
    answer         TEXT,
    auto_correct   INTEGER,   -- mcq/fill_blank only, set at submit; NULL for oeq items
    final_correct  INTEGER    -- mcq/fill_blank only; defaults to auto_correct, parent can flip
  );
  CREATE INDEX IF NOT EXISTS epaper_session_items_s ON epaper_session_items(session_id);

  CREATE TABLE IF NOT EXISTS epaper_item_points (   -- rows only for oeq items
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id       INTEGER NOT NULL REFERENCES epaper_session_items(id),
    mark_point_id INTEGER NOT NULL REFERENCES epaper_mark_points(id),
    auto_hit      INTEGER NOT NULL DEFAULT 0,
    final_hit     INTEGER      -- NULL until reviewed; then 0/1
  );
  CREATE INDEX IF NOT EXISTS epaper_item_points_i ON epaper_item_points(item_id);

  -- Parent-editable runtime settings (key/value). A table rather than hardcoded
  -- constants so that changing something like the dictation set size does not
  -- need a code change + redeploy (family request, 2026-09-19).
  CREATE TABLE IF NOT EXISTS app_settings (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  -- Word Wise (2026-11): the kid's own accumulation journal — every word they
  -- met and didn't know goes in here with the sentence it came from, one entry
  -- per word (UNIQUE on lower(word) so a re-add is a 409, not a second row).
  -- created_at uses localtime on purpose: this table is browsed grouped by
  -- "the day the kid found the word", and on a UTC+8 machine datetime('now')
  -- would file any pre-08:00 entry under yesterday.
  CREATE TABLE IF NOT EXISTS word_wise (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    word         TEXT NOT NULL,
    sentence     TEXT NOT NULL,
    created_by   TEXT NOT NULL DEFAULT 'kid',   -- 'kid' | 'admin', same distinction as tasks.created_by
    created_at   TEXT NOT NULL DEFAULT (datetime('now','localtime'))
  );
  CREATE UNIQUE INDEX IF NOT EXISTS word_wise_unique ON word_wise (lower(word));

  -- 奥数专区 (2026-12): 孩子做错的奥数题，孩子在 mac app 里重做。
  -- 只有两种题型 —— 选择题 (mcq，A–E 个选项) 和填空题 (fill_blank，数或简答)。
  -- 判分方式跟英语/科学不一样，是**孩子自评**（家长 2026-12-01 指定）：题面和答案
  -- 都是从卷子 PDF 上裁下来的图（tools/math-olympiad/crop_questions.py），孩子先在
  -- 草稿纸上做，做完点开老师的解答对照，然后自己点「对了 / 错了」。所以服务器不
  -- 判分，只记自评结果；correct_answer 存着是为了后台列表可读、也留着以后想用。
  -- correct_count 与 english_questions/epaper_questions 同口径：答对 +1 / 答错 -1，
  -- 下限 0。抽题一律按它升序（"每次按正确数最低的抽"，家长 2026-12-01 指定），
  -- 所以连错多轮的题永远排在最前面。wrong_streak 单独存一列，因为 correct_count
  -- 被下限夹住之后"错 1 次"和"错 8 次"看不出区别（science.score_total 那段注释
  -- 讲过同一个坑），后台要靠它标"连错 N 次"。
  -- in_mistake_bank 默认 1（进来的就是错题），而且只有家长点「移出错题本」才置 0 ——
  -- 奥数错题的重做周期比英语长得多，答对一次就自动掉出去会让孩子再也碰不到它。
  CREATE TABLE IF NOT EXISTS math_questions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    type            TEXT NOT NULL,                 -- 'mcq' | 'fill_blank'
    topic           TEXT NOT NULL DEFAULT '',      -- 知识点：行程问题/数论/计数/几何…
    difficulty      INTEGER NOT NULL DEFAULT 3,    -- 1..5，家长给
    prompt          TEXT NOT NULL,                 -- 题干；裁图题可以只写"第 5 题（见图）"
    options         TEXT,                          -- JSON 数组，A–E 选项（含 "A." 前缀），mcq only
    correct_answer  TEXT NOT NULL DEFAULT '',      -- mcq: 选项原文；fill_blank: "1 / 2" 多个都算对
    explanation     TEXT NOT NULL DEFAULT '',      -- 文字解析（可空，答案常常只在答案图里）
    image           TEXT NOT NULL DEFAULT '',      -- math-images/ 里的题目裁图（孩子看这张做题）
    answer_image    TEXT NOT NULL DEFAULT '',      -- math-images/ 里的答案裁图（老师手写，做完才给看）
    marks           INTEGER NOT NULL DEFAULT 1,
    source          TEXT NOT NULL DEFAULT 'manual',-- 卷名（'2026 DEC Camp Day 1'）| 'manual' | 'kid'
    source_ref      TEXT NOT NULL DEFAULT '',      -- 'decamp2026d1-q05'，重复导入时幂等用
    attempts        INTEGER NOT NULL DEFAULT 0,    -- 重做过几次
    correct_count   INTEGER NOT NULL DEFAULT 0,    -- 自评对 +1 / 自评错 -1，下限 0
    wrong_count     INTEGER NOT NULL DEFAULT 0,    -- 累计答错次数
    wrong_streak    INTEGER NOT NULL DEFAULT 0,    -- 连错几轮，答对即归零
    last_result     TEXT,                          -- NULL | 'correct' | 'incorrect'
    last_attempted_at TEXT,
    last_wrong_at   TEXT,
    in_mistake_bank INTEGER NOT NULL DEFAULT 1,    -- 0 = 家长已移出轮换
    needs_review    INTEGER NOT NULL DEFAULT 0,    -- 1 = 答案看不准/有出入，待家长核对
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE INDEX IF NOT EXISTS math_questions_bank ON math_questions(in_mistake_bank, correct_count);
  CREATE INDEX IF NOT EXISTS math_questions_topic ON math_questions(topic);
  -- Partial, exactly like english_questions_source_number: hand-typed rows leave
  -- source_ref empty, and a plain UNIQUE would let only one of them exist.
  CREATE UNIQUE INDEX IF NOT EXISTS math_questions_ref
    ON math_questions(source_ref) WHERE source_ref <> '';

  -- One practice set. No parent-review tier and no machine grading: the kid works
  -- it out on paper, opens the teacher's answer crop, and self-marks right/wrong,
  -- so a finished session goes straight to 'reviewed'.
  CREATE TABLE IF NOT EXISTS math_sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    mode         TEXT NOT NULL DEFAULT 'weakest',   -- 'weakest' | 'topic' | 'all'
    topic        TEXT NOT NULL DEFAULT '',
    label        TEXT NOT NULL DEFAULT '',          -- "奥数 · 行程问题 · 12 题"
    status       TEXT NOT NULL DEFAULT 'in_progress',
    score_earned INTEGER,
    marks_total  INTEGER,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    reviewed_at  TEXT
  );

  CREATE TABLE IF NOT EXISTS math_session_items (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id    INTEGER NOT NULL REFERENCES math_sessions(id),
    question_id   INTEGER NOT NULL REFERENCES math_questions(id),
    seq           INTEGER NOT NULL,
    answer        TEXT,
    auto_correct  INTEGER,    -- set at submit by the math grader
    final_correct INTEGER     -- defaults to auto_correct; parent can flip it
  );
  CREATE INDEX IF NOT EXISTS math_session_items_s ON math_session_items(session_id);
`);
// migrate older databases that predate newer columns
try { db.exec("ALTER TABLE completions ADD COLUMN minutes INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
try { db.exec("ALTER TABLE tasks ADD COLUMN target_date TEXT"); } catch { /* exists */ }
try { db.exec("ALTER TABLE tasks ADD COLUMN countdown_start INTEGER NOT NULL DEFAULT 7"); } catch { /* exists */ }
try { db.exec("ALTER TABLE tasks ADD COLUMN created_by TEXT NOT NULL DEFAULT 'admin'"); } catch { /* exists */ }
try { db.exec("ALTER TABLE tasks ADD COLUMN parent_only INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ } // 1 = only the parent sees/manages it
try {
  db.exec("ALTER TABLE tasks ADD COLUMN repeat TEXT NOT NULL DEFAULT 'daily'");
  db.exec("UPDATE tasks SET repeat = 'once' WHERE recurring = 0"); // migrate legacy one-offs
} catch { /* exists */ }
try {
  db.exec("ALTER TABLE tasks ADD COLUMN countdown_enabled INTEGER NOT NULL DEFAULT 0");
  db.exec("UPDATE tasks SET countdown_enabled = 1 WHERE target_date IS NOT NULL"); // migrate legacy countdowns
} catch { /* exists */ }
try { db.exec("ALTER TABLE vocab_words ADD COLUMN correct_count INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
// English dictation (2026-09): vocab_words.language already had an 'en' slot reserved
// ("'zh' now; 'en' later for English dictation") — these two migrations are what turn
// that reservation into a real, working second language sharing the same tables.
try { db.exec("ALTER TABLE vocab_words ADD COLUMN topic TEXT NOT NULL DEFAULT ''"); } catch { /* exists */ }
try { db.exec("ALTER TABLE dictation_sessions ADD COLUMN language TEXT NOT NULL DEFAULT 'zh'"); } catch { /* exists */ }
// 网页端「在线做题」刷的这一批是哪一批（"错题本 · 语法 · 63 题"）。纸面模式下报告
// 标题取自卷名，但一次刷题可能横跨好几份卷子、也可能只按题型筛，卷名说不了这件事，
// 所以单独存一行说明，报告页直接拿它当标题（2026-10-16）。
try { db.exec("ALTER TABLE epaper_sessions ADD COLUMN label TEXT NOT NULL DEFAULT ''"); } catch { /* exists */ }
try { db.exec("ALTER TABLE science_questions ADD COLUMN paper_key TEXT NOT NULL DEFAULT ''"); } catch { /* exists */ }
try { db.exec("ALTER TABLE science_questions ADD COLUMN paper_seq INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
try { db.exec("ALTER TABLE science_questions ADD COLUMN in_mistake_bank INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
try { db.exec("ALTER TABLE science_sessions ADD COLUMN mode TEXT NOT NULL DEFAULT 'weakest'"); } catch { /* exists */ }
try { db.exec("ALTER TABLE science_sessions ADD COLUMN paper_key TEXT NOT NULL DEFAULT ''"); } catch { /* exists */ }
try { db.exec("ALTER TABLE science_sessions ADD COLUMN school TEXT NOT NULL DEFAULT ''"); } catch { /* exists */ }
try { db.exec("ALTER TABLE science_sessions ADD COLUMN year INTEGER"); } catch { /* exists */ }
// AI 复核（oeq-grader 科学路径 → Mac Studio Qwen 对照 R1–R9 判分标准）。
// auto_hit 仍是提交那一刻的关键词基线（审计不动它）；ai_hit 为复核结果，
// NULL = 还没复核/复核不可用 —— 读取方按 COALESCE(ai_hit, auto_hit) 出有效分。
try { db.exec("ALTER TABLE science_item_points ADD COLUMN ai_hit INTEGER"); } catch { /* exists */ }
try { db.exec("ALTER TABLE science_item_points ADD COLUMN ai_reason TEXT NOT NULL DEFAULT ''"); } catch { /* exists */ }
// Full comprehension passage for a paper's comprehension_oeq questions, shown
// once on the right of the runner. Stored per-question (duplicated across that
// paper's oeq rows) so the grouping step can pick it up from any item; empty
// for non-oeq rows. IMPORTANT: this ALTER must come AFTER the CREATE TABLE IF
// NOT EXISTS epaper_questions block just above, which is a no-op on an
// already-deployed DB; doing it in the migration section (like the science
// paper_key/paper_seq ALTERs) is exactly how those columns were added safely.
try { db.exec("ALTER TABLE epaper_questions ADD COLUMN passage TEXT NOT NULL DEFAULT ''"); } catch { /* exists */ }
// answer +1 / wrong -1, floored at 0 — same convention as vocab_words/
// english_questions' correct_count, shown as a "正确数" badge in the admin
// 错题本 list so a parent can see progress on a mistake-bank question across
// repeat attempts without it silently dropping out of the bank.
try { db.exec("ALTER TABLE epaper_questions ADD COLUMN correct_count INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
// 纸面题（句子改写）家长线下核对后在网页「纸面答案」里人工判对/判错，存最后一次
// 判定用于回显按钮状态。判错 = 进错题本 + correct_count 归零（在不在错题本都归零，
// 2026-11-24 家长要求：重错的题之前攒的正确数不作数）；判对 = correct_count +1。
// 错题本仍是 sticky —— 只有错题本管理页能移出。
try { db.exec("ALTER TABLE epaper_questions ADD COLUMN manual_verdict TEXT NOT NULL DEFAULT ''"); } catch { /* exists */ }
// Local-AI second opinion on OEQ mark points the keyword matcher missed
// (auto_hit = 0). NULL = not analysed — feature off, Ollama unavailable, or the
// background job hasn't finished yet. Purely additive: when it's NULL the parent
// review falls back to auto_hit exactly as it did before this existed.
try { db.exec("ALTER TABLE epaper_item_points ADD COLUMN ai_hit INTEGER"); } catch { /* exists */ }
try { db.exec("ALTER TABLE epaper_item_points ADD COLUMN ai_reason TEXT NOT NULL DEFAULT ''"); } catch { /* exists */ }
// Same second opinion, for sentence-level fill_blank items (synthesis). Those
// have no mark points to hang ai_hit on, and equality-based grading cannot tell
// a correct paraphrase from a wrong sentence — so the verdict lives on the item.
// NULL = not analysed. Additive: NULL leaves final_correct exactly as it was.
try { db.exec("ALTER TABLE epaper_session_items ADD COLUMN ai_correct INTEGER"); } catch { /* exists */ }
try { db.exec("ALTER TABLE epaper_session_items ADD COLUMN ai_reason TEXT NOT NULL DEFAULT ''"); } catch { /* exists */ }
// 语法扣分：OEQ 按内容给分，但批改时每个语言错误扣 0.5 分，所以每题的
// 错误个数要单独存。0 = 没扣。总分是 sum(要点命中) - 0.5 × grammar_errors。
try { db.exec("ALTER TABLE epaper_session_items ADD COLUMN grammar_errors INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
// 老师的三条扣分规则，逐题由家长勾选（前两条由检测器预勾）：
//   照抄原文          -> 该题直接 0 分
//   无关内容/偏长      -> 扣该题一半的分（"simplify"）
//   语法/时态与题目不符 -> 扣 1 分
try { db.exec("ALTER TABLE epaper_session_items ADD COLUMN lift_zero INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
try { db.exec("ALTER TABLE epaper_session_items ADD COLUMN simplify_half INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
try { db.exec("ALTER TABLE epaper_session_items ADD COLUMN tense_error INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
// 句子改写（synthesis）老师的两条规则：
//   意思改变（meaning changed）-> 本题 0 分（例：把 "on the plate" 挪到句尾，变成修饰 mouse）
//   语法／标点错误            -> 扣 1 分（例：Had Aidah not moved away in time 后面漏了逗号）
try { db.exec("ALTER TABLE epaper_session_items ADD COLUMN syn_meaning_changed INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
try { db.exec("ALTER TABLE epaper_session_items ADD COLUMN syn_lang_error INTEGER NOT NULL DEFAULT 0"); } catch { /* exists */ }
// Created here, not in the CREATE TABLE block above: on an already-deployed DB,
// "CREATE TABLE IF NOT EXISTS science_questions" is a no-op (the table already
// exists without paper_key/paper_seq), so an index on those columns placed in
// that block would run BEFORE the ALTER TABLE lines above ever add them and
// fail with "no such column: paper_key" — which crashed the server at startup
// the first time this shipped. Placing the index after the ALTERs guarantees
// the columns exist either way (freshly created here, or already in the
// CREATE TABLE for a brand-new database).
try { db.exec("CREATE INDEX IF NOT EXISTS science_questions_paper ON science_questions(paper_key, paper_seq)"); } catch { /* exists */ }
console.log(`[kid-reminder] db ready at ${DB_PATH}`);

// ---------------------------------------------------------------- helpers

// ---------------------------------------------------------------- settings
// Parent-editable runtime settings, stored in app_settings (key/value). Read
// through getSetting() so a missing/corrupt row falls back to the default
// instead of breaking a request, and so an out-of-range value can never reach
// a query.
//
// Three shapes so far:
//   type "int"   — a bounded number          (dictation set sizes)
//   type "level" — one of the levels present in the bank, or "" for no priority
//   type "bool"  — an on/off switch
const SETTING_DEFS = {
  "dictation.zh.size": { type: "int", def: 40, min: 1, max: 200, label: "中文听写每套词数" },
  "dictation.en.size": { type: "int", def: 20, min: 1, max: 200, label: "英语听写每套词数" },
  "dictation.zh.priorityLevel": {
    type: "level", def: "", label: "中文听写优先年级",
    hint: "选了以后，这个年级的词会排在抽题最前面（该年级内部仍是没答对的优先）。空=不特别优先。",
  },
  // --- 期末临时规则：考完把这俩关掉就恢复原样 -----------------------------
  "dictation.zh.writeOnly": {
    type: "bool", def: false, label: "只听写识写字",
    hint: "打开后只抽「识写字」（category=write），跳过认读字。",
  },
  "dictation.zh.charCap": {
    // def 10 = 从不降权，也就是这个功能出现之前的行为。期末复习才调成 2。
    type: "int", def: 10, min: 1, max: 10, label: "同一个字答对几个词后往后排",
    hint: "某个字只要有这么多词答对过，它剩下的词不会被删掉，只是在「正确数相同」的词里排到最后。填 10 相当于不降权。",
  },
  "epaper.drill.limit": {
    // 网页端「在线做题」每次最多抽几题。0 = 不限制（把当前筛选的整批做完）。
    type: "int", def: 0, min: 0, max: 500, label: "英语错题在线做题每次最多几题",
    hint: "0 = 不限制（当前筛选的题全部做完）。抽题仍是「最弱优先」，所以限制成 N 时，抽到的是最该练的前 N 题。",
  },
  "math.drill.limit": {
    // 奥数专区一次练习抽几题。一题思考量是英语填空的好几倍（营地卷一道题孩子要
    // 磨十几二十分钟），8 题就是小半天，默认给到 4：一场坐得住，也够把最弱的几题
    // 过一遍。想多做几题在 App 里传 limit，或在这里改默认值。
    type: "int", def: 4, min: 1, max: 100, label: "奥数专区每次抽几题",
    hint: "先在「正确数最低」的那一档里随机抽，所以抽到的永远是最该练的那几题，同分的题不会谁永远顶在前面。孩子对完答案图自己点「对了/错了」，答对 +1、往后排；答错不动正确数，下次照旧可能被抽到。",
  },
};
// Levels actually present in the Chinese bank, so the picker can never offer a
// level with no words in it (and "" for "no priority").
function levelChoices() {
  return ["", ...db.prepare(
    "SELECT DISTINCT level FROM vocab_words WHERE language = 'zh' ORDER BY level"
  ).all().map((r) => r.level)];
}
function getSettingRaw(key) {
  const row = db.prepare("SELECT value FROM app_settings WHERE key = ?").get(key);
  return row ? row.value : null;
}
function getSetting(key) {
  const meta = SETTING_DEFS[key];
  if (!meta) throw new Error(`unknown setting: ${key}`);
  const raw = getSettingRaw(key);
  if (meta.type === "int") {
    const n = parseInt(raw, 10);
    return (!Number.isInteger(n) || n < meta.min || n > meta.max) ? meta.def : n;
  }
  if (meta.type === "level") {
    const v = String(raw == null ? "" : raw).trim().toUpperCase();
    return levelChoices().includes(v) ? v : meta.def;
  }
  if (meta.type === "bool") {
    return raw === "1" || raw === "true";
  }
  throw new Error(`unhandled setting type: ${meta.type}`);
}
function setSetting(key, value) {
  const meta = SETTING_DEFS[key];
  if (!meta) throw new Error(`unknown setting: ${key}`);
  let stored;
  if (meta.type === "int") {
    const n = parseInt(value, 10);
    if (!Number.isInteger(n) || n < meta.min || n > meta.max) {
      return { ok: false, error: `${meta.label}要在 ${meta.min}–${meta.max} 之间` };
    }
    stored = String(n);
  } else if (meta.type === "level") {
    const v = String(value == null ? "" : value).trim().toUpperCase();
    if (!levelChoices().includes(v)) return { ok: false, error: `${meta.label}只能是 ${levelChoices().filter(Boolean).join(" / ")}，或留空` };
    stored = v;
  } else if (meta.type === "bool") {
    stored = (value === true || value === 1 || value === "1" || value === "true") ? "1" : "0";
  } else {
    throw new Error(`unhandled setting type: ${meta.type}`);
  }
  db.prepare(
    `INSERT INTO app_settings (key, value, updated_at) VALUES (?, ?, datetime('now'))
     ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at`
  ).run(key, stored);
  return { ok: true, value: getSetting(key) };
}
// The dictation sizes the kid's app should advertise. Both the GET endpoint and
// the session response use this, so the two can never disagree.
function dictationSizes() {
  return {
    zh: getSetting("dictation.zh.size"),
    en: getSetting("dictation.en.size"),
  };
}

function today() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

// daysBetween(from, to): whole days from "YYYY-MM-DD" to "YYYY-MM-DD" (can be negative)
function daysBetween(from, to) {
  const [y1, m1, d1] = from.split("-").map(Number);
  const [y2, m2, d2] = to.split("-").map(Number);
  const a = Date.UTC(y1, m1 - 1, d1);
  const b = Date.UTC(y2, m2 - 1, d2);
  return Math.round((b - a) / 86400000);
}

// scheduledOn: does a weekly / bi-weekly / monthly task fall on date d?
// anchor is the task's first date (target_date or creation date).
function scheduledOn(repeat, anchor, d) {
  if (d < anchor) return false;
  if (repeat === "weekly") return weekdayOf(d) === weekdayOf(anchor);
  if (repeat === "biweekly") return daysBetween(anchor, d) % 14 === 0;
  if (repeat === "monthly") return dayOfMonth(d) === dayOfMonth(anchor);
  return false;
}
function weekdayOf(iso) { const [y, m, dd] = iso.split("-").map(Number); return new Date(Date.UTC(y, m - 1, dd)).getUTCDay(); }
function dayOfMonth(iso) { return Number(iso.slice(8, 10)); }

// listTasks(dateStr): tasks as-of a given date (default today).
//   recurring tasks appear every day; a one-off task appears until the day it
//   is completed (then hides the next day). "done" reflects that date's record.
function listTasks(dateStr, type) {
  const d = dateStr && /^\d{4}-\d{2}-\d{2}$/.test(dateStr) ? dateStr : today();
  let sql = "SELECT * FROM tasks WHERE active = 1";
  if (type === "todo") sql += " AND countdown_enabled = 0";          // today's checklist
  if (type === "countdown") sql += " AND countdown_enabled = 1 AND target_date IS NOT NULL"; // events
  sql += " ORDER BY sort, id";
  const tasks = db.prepare(sql).all();
  const doneOn = new Map(
    db.prepare("SELECT task_id, minutes FROM completions WHERE date = ?").all(d).map((r) => [r.task_id, r.minutes])
  );
  const doneBefore = new Set(
    db.prepare("SELECT DISTINCT task_id FROM completions WHERE date < ?").all(d).map((r) => r.task_id)
  );
  const result = [];
  for (const task of tasks) {
    if (String(task.created_at).slice(0, 10) > d) continue; // not created yet on that date
    const repeat = task.repeat || "daily";
    if (repeat === "once") {
      if (task.countdown_enabled) {
        // countdown event: hide once it has any completion (today or earlier),
        // so a finished event never reappears in the countdown panel.
        if (doneBefore.has(task.id) || doneOn.has(task.id)) continue;
      } else {
        // a non-countdown one-off shows only on its own day (its date, or the
        // day it was created) and never rolls over.
        if (doneBefore.has(task.id)) continue;
        const onceDate = task.target_date || String(task.created_at).slice(0, 10);
        if (d !== onceDate) continue;
      }
    }
    const anchor = task.target_date || String(task.created_at).slice(0, 10);
    if (repeat !== "daily" && repeat !== "once" && !scheduledOn(repeat, anchor, d)) continue; // off-schedule
    result.push({
      id: task.id,
      title: task.title,
      emoji: task.emoji,
      repeat,
      done: doneOn.has(task.id),
      minutes: doneOn.get(task.id) || 0,
      targetDate: task.target_date || null,
      countdownEnabled: !!task.countdown_enabled,
      countdownStart: task.countdown_start,
      daysLeft: task.target_date ? daysBetween(d, task.target_date) : null,
      createdBy: task.created_by,
      parentOnly: !!task.parent_only,
    });
  }
  return result;
}

// toggleTask(id, minutes): mark done/undone for today. If marking done, stores
// the minutes the kid says they spent on it.
function toggleTask(id, minutes) {
  const task = db.prepare("SELECT id FROM tasks WHERE id = ? AND active = 1").get(id);
  if (!task) return { status: 404, json: { error: "task not found" } };
  const t = today();
  const existing = db.prepare("SELECT task_id FROM completions WHERE task_id = ? AND date = ?").get(id, t);
  if (existing) {
    db.prepare("DELETE FROM completions WHERE task_id = ? AND date = ?").run(id, t);
    return { status: 200, json: { done: false, minutes: 0 } };
  } else {
    const m = Math.max(0, Math.min(999, Math.round(Number(minutes) || 0)));
    db.prepare("INSERT INTO completions (task_id, date, minutes) VALUES (?, ?, ?)").run(id, t, m);
    return { status: 200, json: { done: true, minutes: m } };
  }
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = "";
    req.on("data", (c) => (data += c));
    req.on("end", () => {
      if (!data.trim()) return resolve({});
      try {
        const parsed = JSON.parse(data);
        req._auditBody = parsed; // stashed so the audit row can summarize it
        resolve(parsed);
      } catch {
        reject(Object.assign(new Error("invalid JSON body"), { status: 400 }));
      }
    });
    req.on("error", reject);
  });
}

// ------------------------------------------------------------------- audit log
// Mutating /api calls are recorded to audit_log so "who did this, from where,
// when" is answerable after the fact. Reads are not logged — they are high
// volume and were never the question.
//
// Deliberately NOT logged: /api/verify. It is the one endpoint that takes a PIN
// in the request *body*, so recording its body would write the admin PIN into
// the database in plaintext. scrubBody() strips pin-like keys as a second layer
// in case a future endpoint does the same thing.
const AUDIT_PATHS = /^\/api\/(stamps|unlock|tasks|vocab|wordwise|dictation|dictation-lists|english|science|epaper|math)(\/|$)/;
const AUDIT_METHODS = new Set(["POST", "PATCH", "PUT", "DELETE"]);

function auditRole(req) {
  if (req.headers["x-admin-pin"] === ADMIN_PIN) return "admin";
  if (req.headers["x-kid-pin"] === KID_PIN) return "kid";
  return "none";
}

// 提问限流：每个 IP 一个 60 秒滑动窗口，12 次。够孩子连着追问，又不至于刷屏把
// Studio 占满 —— 那台机器同时还在给科学判分干活。
const askHits = new Map();
function askRate(ip) {
  const now = Date.now(), win = 60000, cap = 12;
  const keep = (askHits.get(ip) || []).filter((t) => now - t < win);
  if (keep.length >= cap) {
    askHits.set(ip, keep);
    return { ok: false, wait: Math.max(1, Math.ceil((win - (now - keep[0])) / 1000)) };
  }
  keep.push(now);
  askHits.set(ip, keep);
  if (askHits.size > 500) {
    for (const [k, v] of askHits) if (!v.length || now - v[v.length - 1] > win) askHits.delete(k);
  }
  return { ok: true, left: cap - keep.length };
}

function clientIP(req) {
  const fwd = String(req.headers["x-forwarded-for"] || "").split(",")[0].trim();
  return (fwd || req.socket?.remoteAddress || "").replace(/^::ffff:/, "");
}

// Small, non-sensitive summary of the request body. Capped so a long 听写表 or
// composition body can't bloat the table.
function scrubBody(body) {
  if (!body || typeof body !== "object") return "";
  const safe = {};
  for (const [k, v] of Object.entries(body)) {
    if (/pin|password|secret|token/i.test(k)) continue;
    safe[k] = typeof v === "string" ? v.slice(0, 120) : v;
  }
  const json = JSON.stringify(safe);
  return json.length > 500 ? json.slice(0, 500) + "…" : json;
}

function recordAudit(req, method, pathWithQuery, status) {
  try {
    db.prepare(
      "INSERT INTO audit_log (role, ip, method, path, status, detail) VALUES (?, ?, ?, ?, ?, ?)"
    ).run(auditRole(req), clientIP(req), method, pathWithQuery, status, scrubBody(req._auditBody));
  } catch (e) {
    // Logging must never take the server down or fail a legitimate request.
    console.error("audit_log insert failed:", e.message);
  }
}

// normalizes a typed English answer for lenient comparison against correct_answer
// (case/whitespace/punctuation-insensitive) — used by /api/english/sessions/*/submit
function normalizeEnglishAnswer(s) {
  return String(s || "").trim().toLowerCase().replace(/\s+/g, " ").replace(/[.,!?;:"'()]/g, "").trim();
}

// An MCQ's answer key has to be the OPTION TEXT, because grading compares what
// the kid tapped against it — "Whom", never "C". Nine hand-entered questions had
// the letter stored instead, and no option text can ever equal "C", so the kid
// was told he was wrong every single time he was right (found 2026-10-13, after
// he said so twice). Accept a letter at entry and turn it into the option text;
// return null when the answer is neither, so callers can refuse it instead of
// storing something that can never match.
function coerceMcqAnswer(options, correctAnswer) {
  const opts = (Array.isArray(options) ? options : []).map((o) => String(o).trim());
  const raw = String(correctAnswer == null ? "" : correctAnswer).trim();
  if (!raw || !opts.length) return null;
  const eq = (a, b) => String(a).trim().toLowerCase() === String(b).trim().toLowerCase();
  const resolveOne = (part) => {
    const hit = opts.find((o) => eq(o, part));
    if (hit) return hit;                                  // already the option text
    const letter = part.toUpperCase();
    if (/^[A-Z]$/.test(letter)) {
      const i = letter.charCodeAt(0) - 65;
      // only read it as an index when the letter is not itself an option
      if (i >= 0 && i < opts.length && !opts.some((o) => eq(o, letter))) return opts[i];
    }
    return null;
  };
  const parts = raw.split("/").map((p) => p.trim()).filter(Boolean);
  if (!parts.length) return null;
  const resolved = parts.map(resolveOne);
  if (resolved.some((r) => r === null)) return null;
  return resolved.join(" / ");
}

// ----------------------------------------------------- 科学 mark-point matching
// Science OEQ answers are free prose, so the English module's exact-after-
// normalisation comparison is useless here. Instead each mark point declares the
// terms that must appear:
//
//   keywords [[a,b],[c]]  ->  (a OR b) AND c
//   any_of + need_n       ->  at least need_n alternatives match ("Any two ...")
//
// Substring matching is deliberate — storing the stem "evaporat" covers
// evaporate/evaporates/evaporation without a stemmer.
//
// This verdict is PROVISIONAL. It cannot see whether the reasoning actually
// hangs together, so a parent confirms every answer before it counts; only the
// confirmed verdict feeds score_total and the failure-mode stats.
function scienceParse(json, fallback) {
  if (!json) return fallback;
  try { return JSON.parse(json); } catch { return fallback; }
}

function scienceGroupHit(text, group) {
  return group.some((term) => text.includes(normalizeEnglishAnswer(term)));
}

function scienceAutoHit(markPoint, answer) {
  const text = normalizeEnglishAnswer(answer);
  if (!text) return false;
  const anyOf = scienceParse(markPoint.any_of, null);
  if (Array.isArray(anyOf) && anyOf.length) {
    const need = markPoint.need_n > 0 ? markPoint.need_n : 1;
    const matched = anyOf.filter((alt) => alt.every((g) => scienceGroupHit(text, g))).length;
    return matched >= need;
  }
  const groups = scienceParse(markPoint.keywords, []);
  if (!Array.isArray(groups) || !groups.length) return false;
  return groups.every((g) => scienceGroupHit(text, g));
}

// ------------------------------------------------------- 英语试卷 grading/scoring
// mcq/fill_blank: identical rule to the existing English wrong-answer bank —
// "alt1 / alt2" in correct_answer means either counts, compared after the
// same normalization (lowercase, collapsed whitespace, stripped punctuation).
//
// `tolerant` is for sentence-level answers (synthesis) only. Two things a human
// marker accepts but exact equality does not:
//   - the answer repeats words the prompt ALREADY printed. "Neither ________"
//     answered with the whole "Neither the players nor the coach was pleased..."
//     is the right sentence, not a wrong one. Same for a blank whose stem is
//     "Mrs Chan told the pupils ______" and an answer starting "Mrs Chan told
//     her pupils ...".
//   - a synonymous word or two inside an otherwise correct sentence.
// So a sentence answer also counts when it CONTAINS an accepted alternative, or
// is contained by one. The length ratio stops that from swallowing a long
// rambling answer that merely mentions the key words.
//
// Measured 2026-09-28 on the Rulang paper: a synthesis set that a marker would
// have scored 8/10 was scored 2/10 by equality alone. Single-word sections
// (editing / cloze_open / cloze_wordbank) stay exact — "the dries" must not pass
// for "dries".
const SENTENCE_ANSWER_MAX_RATIO = 2.0;

// 英语试卷 OEQ：内容分照给，但每个语言错误（拼写/语法/错词）倒扣 0.5 分。
// 正式 PSLE 的 OEQ 是纯内容给分（语法另有改错题），这是家里要求更严的规则，
// 所以在家长批改时由家长逐个标出错误数，不做自动判定。
const EPAPER_GRAMMAR_PENALTY = 0.5;
function epaperGradeObjective(answer, correctAnswer, { tolerant = false } = {}) {
  const alts = String(correctAnswer || "").split("/").map((a) => normalizeEnglishAnswer(a)).filter(Boolean);
  const got = normalizeEnglishAnswer(answer);
  if (!got) return false;
  if (alts.includes(got)) return true;
  if (!tolerant) return false;
  return alts.some((alt) =>
    (got.includes(alt) && got.length <= alt.length * SENTENCE_ANSWER_MAX_RATIO) ||
    alt.includes(got)
  );
}

// ------------------------------------------------- 奥数专区 (Math Olympiad) grading
// 奥数答案跟英语填空不是一回事，所以不复用 epaperGradeObjective：
//   · 数值要等价，不是字符串相等。3/4 = 0.75 = 75%；1,200 = 1200；
//     选项 "C" 和孩子点的第三个选项要能对上。
//   · " / " 在这套系统里是"多个答案都算对"的分隔符（全项目一致），但奥数里
//     3/4 是个分数。所以分割只在斜杠**两边都有空格**时发生：
//       "24 / 48"   -> 两个可接受答案
//       "3/4"       -> 一个分数
//       "1 / 3 / 4" -> 三个可接受答案（不会被读成 0.0833）
//   · 单位要忽略。"24 个" == "24"，"45°" == "45"，"1.5 小时" == "1.5"。
//   · 约等要接受。老师收 3.14 当 π，也收 22/7；按孩子写的精度四舍五入相同即算对
//     （3.141592 与 3.14 对；12 与 12.5 不对）。
const MATH_ALT_SPLIT = /\s+\/\s+/;

/** full-width → half-width, 去掉"答案："这类前缀，统一斜杠与乘除号。 */
function mathNormalizeText(s) {
  let out = String(s == null ? "" : s).trim();
  out = out.normalize("NFKC");                       // ３／４ -> 3/4, ℃ -> °C
  out = out.replace(/^\s*(?:答案|答|answer)\s*[:：=]?\s*/i, "");
  out = out.replace(/[×∙*]/g, "*").replace(/[÷]/g, "/");
  out = out.replace(/[–—−]/g, "-").replace(/[“”‘’]/g, "");
  out = out.replace(/°/g, "");                       // 45° == 45
  out = out.replace(/π|pi/gi, "pi");
  return out.trim();
}

/** 千分位逗号 -> 无；"1,200" -> "1200"，但 "3,4"（坐标）不动。 */
function mathStripThousands(s) {
  return s.replace(/(\d),(?=\d{3}(?!\d))/g, "$1");
}

/**
 * 把一个答案串解析成数值。支持：整数/小数/负数/百分数/真假分数/带分数
 * ("1 3/4")/简单加减乘除式（"3*4+2"）。解析不出来返回 null（走字符串比较）。
 */
function mathParseNumber(s) {
  let t = mathStripThousands(mathNormalizeText(s)).replace(/\s+/g, " ").trim();
  if (!t) return null;
  const percent = /%$/.test(t);
  t = t.replace(/%$/, "");
  // 带分数 "1 3/4" -> 1.75
  let m = t.match(/^(-?\d+)\s+(\d+)\/(\d+)$/);
  if (m) {
    const whole = Number(m[1]);
    const frac = Number(m[2]) / Number(m[3]);
    const v = whole < 0 ? whole - frac : whole + frac;
    return percent ? v / 100 : v;
  }
  if (/^-?\d+(\.\d+)?\/-?\d+(\.\d+)?$/.test(t)) {          // 纯分数
    const [a, b] = t.split("/").map(Number);
    if (Number.isFinite(b) && b !== 0) return percent ? (a / b) / 100 : a / b;
    return null;
  }
  if (/^-?\d+(\.\d+)?$/.test(t)) {                          // 纯数
    const v = Number(t);
    return percent ? v / 100 : v;
  }
  // π：老师收 "π"，也收 "3.14"，还收 "22/7"，所以 π 要能被解析成数值来比。
  m = t.match(/^(-?\d+(?:\.\d+)?)?\*?pi$/i);
  if (m) {
    const coef = m[1] === undefined ? 1 : Number(m[1]);
    return percent ? (coef * Math.PI) / 100 : coef * Math.PI;
  }
  // 极简算术式（只有 + - * / 和括号），自己写的递归下降，避免 eval。
  try {
    const v = mathEvalExpression(t.replace(/\s+/g, "").replace(/pi/gi, String(Math.PI)));
    if (v === null || !Number.isFinite(v)) return null;
    return percent ? v / 100 : v;
  } catch { return null; }
}

/** 只支持 + - * / ( ) 和数字的小解析器。 */
function mathEvalExpression(src) {
  let i = 0;
  const fail = () => { throw new Error("bad expr"); };
  function parseExpr() {
    let v = parseTerm();
    while (i < src.length && (src[i] === "+" || src[i] === "-")) {
      const op = src[i++];
      const r = parseTerm();
      v = op === "+" ? v + r : v - r;
    }
    return v;
  }
  function parseTerm() {
    let v = parseFactor();
    while (i < src.length && (src[i] === "*" || src[i] === "/")) {
      const op = src[i++];
      const r = parseFactor();
      if (op === "/" && r === 0) fail();
      v = op === "*" ? v * r : v / r;
    }
    return v;
  }
  function parseFactor() {
    if (src[i] === "+") { i++; return parseFactor(); }
    if (src[i] === "-") { i++; return -parseFactor(); }
    if (src[i] === "(") {
      i++;
      const v = parseExpr();
      if (src[i] !== ")") fail();
      i++;
      return v;
    }
    const m = /^\d+(\.\d+)?/.exec(src.slice(i));
    if (!m) fail();
    i += m[0].length;
    return Number(m[0]);
  }
  const v = parseExpr();
  return i === src.length ? v : null;
}

function mathDecimals(s) {
  const m = /(?:^|\D)(\d*)\.(\d+)/.exec(String(s));
  return m ? m[2].length : 0;
}

/**
 * 去掉尾巴上的量词/英文单位，只用于数值比较前的清洗。
 * 只有整串是「数字（或简单算式）+ 一点点单位」时才剥，免得把
 * "3个苹果和4个梨" 这种带解释的答案剪成 "3"。
 */
const MATH_NUM_HEAD = /^-?\d+(?:[.,]\d+)?(?:\s*[*/+\-]\s*-?\d+(?:[.,]\d+)?)*\s*/;
function mathStripUnits(s) {
  const t = mathNormalizeText(s);
  const head = MATH_NUM_HEAD.exec(t);
  if (!head) return t;
  const tail = t.slice(head[0].length);
  // "2pi" 里的 pi 是 π 不是单位，剥掉就变成 2 了（判分必错，2026-12-01 自测抓到）
  if (/^pi$/i.test(tail.trim())) return t;
  // 尾巴上只剩 ≤4 个汉字或 ≤6 个字母（+ 可选标点）才认作单位
  if (/^(?:[\u4e00-\u9fa5]{1,4}|[a-zA-Z]{1,6})?\s*[。，,、;：;.]*\s*$/.test(tail)) return head[0].trim();
  return t;
}

/** 串开头的数值（"5米/秒" -> 5）。解析不出整个串时用它兜一下。 */
function mathLeadingNumber(s) {
  const m = /^(-?\d+(?:\.\d+)?)/.exec(mathStripUnits(s));
  return m ? Number(m[1]) : null;
}

/**
 * 一个答案串对一组可接受答案。返回 true/false。
 * `options` 传进来时（选择题）额外接受"A"/"(C)"/"C."这种字母作答。
 */
function mathAnswerMatches(given, correctAnswer, options) {
  const gotRaw = mathNormalizeText(given);
  if (!gotRaw) return false;
  const alts = String(correctAnswer == null ? "" : correctAnswer)
    .split(MATH_ALT_SPLIT).map((a) => a.trim()).filter(Boolean);
  if (!alts.length) alts.push(String(correctAnswer == null ? "" : correctAnswer).trim());

  // 选择题：字母作答先翻成选项原文（和 coerceMcqAnswer 同一套规则）。
  const letter = gotRaw.replace(/[().、\s]/g, "").toUpperCase();
  if (Array.isArray(options) && options.length && /^[A-Z]$/.test(letter)) {
    const idx = letter.charCodeAt(0) - 65;
    if (idx >= 0 && idx < options.length) {
      const chosen = String(options[idx]).trim();
      if (alts.some((a) => a.toLowerCase() === chosen.toLowerCase())) return true;
    }
  }
  // 选项原文可能带 "A. " 前缀，孩子在 app 里点的就是这个串，也会带前缀进来。
  const bare = (s) => String(s).trim().replace(/^[(（]?[A-Da-d][)）]?[.、:：]?\s*/, "");
  const gotBare = bare(gotRaw);
  for (const alt of alts) {
    const altBare = bare(alt);
    const g = mathStripUnits(gotBare);
    const a = mathStripUnits(altBare);
    if (!g) continue;
    if (g.toLowerCase() === a.toLowerCase()) return true;
    const gv = mathParseNumber(g);
    const av = mathParseNumber(a);
    if (gv !== null && av !== null) {
      if (Math.abs(gv - av) <= 1e-9) return true;
      // π 的近似值：新加坡卷子里 π 常按 22/7 或 3.14 算，两者相差 0.04%，
      // 所以只要有一边带 π，就放宽到 0.1% 以内算对（3.1 就差 1.3%，不收）。
      if ((/pi/i.test(g) || /pi/i.test(a)) && Math.abs(gv - av) <= Math.abs(av) * 0.001) return true;
      // 约等：按**作答那一方写的精度**四舍五入后相同 —— 3.14 收（π、22/7），
      // 0.33 收（1/3），但 24.1 对 24 不收。两边各试一次，所以孩子写 "π"
      // 而答案是 "3.14" 也算对。
      const sameAt = (d) => {
        if (d <= 0 || d > 6) return false;
        const p = 10 ** d;
        return Math.round(gv * p) === Math.round(av * p);
      };
      if (sameAt(mathDecimals(g)) || sameAt(mathDecimals(a))) return true;
      continue;
    }
    // 纯文本：括号和空格不算差异，"(3,5)" == "3,5"（坐标是奥数填空常见答法）。
    const compact = (x) => x.replace(/[()\s]/g, "");
    if (compact(g).toLowerCase() === compact(a).toLowerCase()) return true;
    // 一边是数、一边是带单位的串：答案 "36 平方厘米" 对上孩子打的 "36"。
    if (gv !== null || av !== null) {
      const numSide = gv !== null ? gv : av;
      const txtSide = gv !== null ? a : g;
      const lead = mathLeadingNumber(txtSide);
      if (lead !== null && Math.abs(lead - numSide) <= 1e-9) return true;
    }
  }
  return false;
}


// OEQ 的"照抄检测"。老师说 "Lifting too much from text — out of point"，但新加坡的
// 评分要点是**有条件**的：题目要求"用自己的话"、或照抄段落里夹带无关内容时才扣；
// 而"从文中摘录"的题（例如 "pick out a five-word phrase"）照抄反而是正确做法。
// 所以这里只**测量**：滑窗取 5 个连续词，看有多少能在原文里原样找到。
// 返回 0–1，null = 答案太短/没原文，谈不上照抄。不做任何自动判分。
// 有些题本来就要求"从文中摘录"，这时照抄是对的，重合度高不该报警。
// 判据只看题目的措辞 —— 宁可漏报也不要错报，真正的判断留给家长。
const EPAPER_LIFT_EXPECTED_RE =
  /\b(pick out|quote|copy out|which (phrase|words?|sentence)|what evidence|state what .{0,40}(observed|saw|said)|complete the sentence with words from)\b/i;
function epaperLiftExpected(prompt) {
  return EPAPER_LIFT_EXPECTED_RE.test(String(prompt || ""));
}

// 真正的问题不是字数，而是**答案里混进了与任何得分点都无关的内容** —— 老师写的是
// "Lifting too much from text — out of point"。这些无关内容通常就是照抄来的场景句：
//   "Gita stood nearby, pretending to use her phone though the signal was weak."
// 做法：把答案拆成句子/小问，逐句看它有没有为**任何一个**得分点贡献关键词；
// 一句都不贡献的就算无关。返回 null = 答案只有一句，看不出冗余（交给字数提示）。
function epaperAnswerParts(answer) {
  return String(answer || "")
    .split(/\n+|(?<=[.!?])\s+|(?=\b[a-d]\)\s)/i)   // 换行、(a)(b) 标记、句末标点
    .map((s) => s.trim())
    .filter((s) => s.replace(/[^A-Za-z]/g, "").length >= 3);
}
// 带 (a)/(b)/(c) 标记的句子按**结构**就绑定了对应小问 —— 它可能在答错，但不可能
// "无关"。只有没有标记的自由句才检查无关性，否则会把"答错"误报成"离题"
// （实测：acsj-2025 Q71 的 "a) The author felt nervous." 就被误报过）。
const EPAPER_SUBPART_RE = /^\s*\(?\s*[a-d]\s*\)\s*/i;
function epaperOffPoint(answer, markPoints, passage) {
  const parts = epaperAnswerParts(answer).filter((p) => !EPAPER_SUBPART_RE.test(p));
  if (parts.length < 2) return null;
  let idle = 0;
  const samples = [];
  for (const part of parts) {
    const text = normalizeEnglishAnswer(part);
    const useful = markPoints.some((mp) =>
      scienceParse(mp.keywords, []).some((g) => scienceGroupHit(text, g)));
    if (useful) continue;
    // 只有"既没贡献得分点、又是从原文抄来的"才算填充 —— 单纯用词不同（把 terrified
    // 答成 nervous）是答错，不是离题。实测：没有这个条件时 acsj-2025 Q71 会被误报。
    const lifted = epaperLiftRatio(part, passage);
    if (lifted !== null && lifted >= 0.6) {
      idle++;
      if (samples.length < 3) samples.push(part.slice(0, 90));
    }
  }
  if (!idle) return { idle: 0, total: parts.length, ratio: 0, samples: [] };
  return { idle, total: parts.length, ratio: idle / parts.length, samples };
}

// 老师还会写 "Simplify" —— OEQ 答案写太长会把要点淹没，而且往往就是照抄造成的。
// 经验值：一个得分点大约 15 个词（2 分题 ≈ 两句话 30 词）。只作提示，不扣分；
// 带 (a)(b)(c) 分小问的题目本来就需要更多词，家长看到题面自己会判断。
const EPAPER_WORDS_PER_MARK = 15;
function epaperAnswerWords(answer) {
  const m = String(answer || "").match(/[A-Za-z][A-Za-z'\u2019-]*/g);
  return m ? m.length : 0;
}

function epaperLiftRatio(answer, passage) {
  const words = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9\s]/g, " ").split(/\s+/).filter(Boolean);
  const a = words(answer);
  if (a.length < 5) return null;
  const p = " " + words(passage).join(" ") + " ";
  let hit = 0, total = 0;
  for (let i = 0; i + 5 <= a.length; i++) {
    total++;
    if (p.includes(" " + a.slice(i, i + 5).join(" ") + " ")) hit++;
  }
  return total ? hit / total : null;
}

// cloze_wordbank answer keys are stored inconsistently across imported papers:
// some hold the word ("can"), others hold the option letter ("D") — while the
// paper itself always lets the child give either, because the word bank prints
// both side by side. Comparing the two forms literally made every such item
// ungradeable (catholichigh-2025: 10/10 false negatives, all rescued by hand
// during parent review).
//
// The word bank is printed once per paper, in the context of its first
// cloze_wordbank item (paper_seq 26 in every imported paper). Parse letter<->word
// from there and accept either form, routed through the existing "a / b"
// alternative-answer mechanism rather than a second comparison path.
function epaperWordBank(db, question) {
  if (!question || question.section !== "cloze_wordbank") return null;
  const row = db.prepare(`
    SELECT context FROM epaper_questions
     WHERE paper_key = ? AND section = 'cloze_wordbank' AND context LIKE '%Word bank%'
     ORDER BY paper_seq LIMIT 1`).get(question.paper_key);
  if (!row || !row.context) return null;
  // Stop at the blank line that separates the bank from the passage body, and
  // only accept "(LETTER) word" pairs — passage blanks are ___(26)___ (digits),
  // so they can never collide with this pattern.
  const seg = row.context.slice(row.context.indexOf("Word bank")).split("\n\n")[0];
  const byLetter = new Map();
  for (const m of seg.matchAll(/\(([A-Z])\)\s*([A-Za-z][A-Za-z'’-]*)/g)) {
    byLetter.set(m[1].toLowerCase(), m[2].toLowerCase());
  }
  return byLetter.size ? byLetter : null;
}

// Returns correct_answer with the equivalent letter/word form appended, so the
// single existing grader accepts either. No-op for every other section.
function epaperAcceptedAnswers(db, question) {
  const base = String(question.correct_answer || "");
  const bank = epaperWordBank(db, question);
  if (!bank) return base;
  const key = normalizeEnglishAnswer(base);
  let alt = null;
  if (key.length === 1) {
    alt = bank.get(key) || null; // key stores the letter -> also accept the word
  } else {
    for (const [letter, word] of bank) {
      if (word === key) { alt = letter; break; } // key stores the word -> also accept the letter
    }
  }
  return alt ? `${base} / ${alt}` : base;
}

// oeq: the exact same AND-of-ORs keyword matcher as science, minus any_of/
// need_n (not needed for this module's "Any two of..." style — English
// comprehension mark schemes tested so far don't use that pattern; add it
// back symmetrically with science if a later paper needs it).
function epaperAutoHit(markPoint, answer) {
  const text = normalizeEnglishAnswer(answer);
  const groups = scienceParse(markPoint.keywords, []);
  return groups.every((g) => scienceGroupHit(text, g));
}

// ------------------------------------ 科学 OEQ: AI 对照判分标准复核（Qwen-Studio）
// 科学关键词和英语同款问题：精确但召回差，而这边更严重 —— 库内校准过的
// final_hit ≠ auto_hit 覆盖率达到两成。epaper 的经验直接搬：提交后把**全部**
// 得分点（不只漏判的 —— 关键词误命中也在翻错方向）交给 oeq-grader 的
// section=science 路径，由 Mac Studio 上的 Qwen 对照 R1–R9 判分标准逐点复核
// （3 票多数，标准与翻车案例都在 oeq-grader/lib/science.js）。
// Fire-and-forget 与 epaperRunAiSuggest 同款：孩子的答案已落库，10-30s 的
// 模型调用绝不吊在请求上；失败静默，ai_hit 保持 NULL（= 没复核，读取方
// 回退关键词分）。
function scienceRunAiSuggest(item, question, answer, points) {
  (async () => {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 180000);
    try {
      const res = await fetch(`${OEQ_GRADER_URL}/api/v1/grade`, {
        method: "POST",
        signal: ctrl.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: {
            prompt: question.prompt,
            marks: Number(question.marks) || 1,
            section: "science",
            context: question.context || "",
            questionType: question.question_type || "",
            topic: question.topic || "",
            doNotAccept: scienceParse(question.do_not_accept, []),
          },
          markPoints: points.map((p) => ({
            seq: p.seq,
            description: p.description,
            pointKind: p.point_kind,
            keywords: scienceParse(p.keywords, []),
            anyOf: scienceParse(p.any_of, null) || undefined,
          })),
          answer: answer || "",
        }),
      });
      if (!res.ok) { console.error(`[sci-ai] item ${item.id}: grader HTTP ${res.status}`); return; }
      const out = await res.json();
      const bySeq = new Map(points.map((p) => [p.seq, p.id]));
      let wrote = 0;
      for (const p of out.points || []) {
        const v = String(p.aiVerdict || "").toLowerCase();
        if (v !== "yes" && v !== "no") continue;   // 平票/没判 → 不写，回退关键词
        const mpId = bySeq.get(Number(p.seq));
        if (mpId == null) continue;
        db.prepare("UPDATE science_item_points SET ai_hit = ?, ai_reason = ? WHERE item_id = ? AND mark_point_id = ?")
          .run(v === "yes" ? 1 : 0, String(p.aiReason || "").slice(0, 400), item.id, mpId);
        wrote++;
      }
      console.log(`[sci-ai] item ${item.id}: ${wrote}/${points.length} 点复核落库 (${out.ai?.model || "?"}, ${out.ai?.ms || "?"}ms)`);
    } catch (e) {
      console.error(`[sci-ai] item ${item.id}: ${e.message}`);   // 失败静默 —— 只是没有建议
    } finally { clearTimeout(timer); }
  })();
}

// ------------------------------------ 英语试卷 OEQ: 本地 AI 复核（兜底建议）
// The keyword matcher above is precise but has poor recall: a correct answer
// that paraphrases the mark point scores 0. Measured on this DB, 37 mark points
// in the 2025 papers have keywords that appear nowhere in their passage, and the
// parent overrode auto_hit on 4/15 synthesis and several OEQ points by hand.
// So the points the matcher MISSED get a second opinion from a local model.
//
// Output format is deliberately dumb. A nested-JSON schema made the model emit
// an immediate stop (1 token, nothing parseable) on ~23% of mark points, while
// plain "1: YES" lines did not miss once — measured against the parent's own
// verdicts, 27B@Q2_K agreed on 81% of points, 8B@Q4 on only 67%.
  "\nAnswer with one line per mark point, exactly like:\n1: YES\n2: NO\nNo other text.";

async function epaperAiSuggest(question, answer, points) {
  if (!AI_GRADING || !points.length) return null;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), AI_TIMEOUT_MS);
  try {
    const res = await fetch(`${OEQ_GRADER_URL}/api/v1/grade`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: controller.signal,
      body: JSON.stringify({
        question: {
          prompt: question.prompt,
          marks: Number(question.marks) || 1,
          section: question.section || "comprehension_oeq",
          passage: question.passage || "",
        },
        markPoints: points.map((p) => ({
          seq: p.seq,
          description: p.description,
          pointKind: p.point_kind || "keyword",
        })),
        answer: answer || "",
      }),
    });
    if (!res.ok) return null;
    const out = await res.json();
    const verdicts = new Map();
    const reasons = new Map();
    for (const p of out.points || []) {
      const v = String(p.aiVerdict || "").toLowerCase();
      // unknown/空 → 不表态，保持「不确定就不写」；平票时 grader 就是这么返回的
      if (v === "yes") verdicts.set(Number(p.seq), 1);
      else if (v === "no") verdicts.set(Number(p.seq), 0);
      if (p.aiReason) reasons.set(Number(p.seq), String(p.aiReason).slice(0, 300));
    }
    if (!verdicts.size) return null;
    return { verdicts, reasons };
  } catch {
    return null;   // grader down, timed out, or disabled — simply no suggestion
  } finally {
    clearTimeout(timer);
  }
}

// Fire-and-forget. The submit handler must NOT await this: the kid's answer is
// already stored, and letting a 10-30s model call sit on the request would make
// submitting a paper feel broken. Failures are swallowed by design — a missing
// suggestion is exactly the behaviour before this feature existed.
function epaperRunAiSuggest(itemId, question, answer, missed) {
  if (!AI_GRADING || !missed.length) return;
  epaperAiSuggest(question, answer, missed).then((result) => {
    if (!result) return;
    for (const p of missed) {
      const hit = result.verdicts.get(p.seq);
      if (hit === undefined) continue;
      try {
        db.prepare(
          "UPDATE epaper_item_points SET ai_hit = ?, ai_reason = ? WHERE item_id = ? AND mark_point_id = ?"
        ).run(hit, result.reasons.get(p.seq) || "", itemId, p.id);
      } catch { /* row re-graded or session deleted while we were thinking */ }
    }
    if (AI_GRADING) console.log(`[ai] session item ${itemId}: suggested on ${missed.length} missed point(s)`);
  }).catch(() => { /* never let an AI failure surface anywhere */ });
}

// Sentence-level fill_blank (synthesis) carries no mark points, so the OEQ
// helper above cannot be reused as-is. Ask the same local model one direct
// yes/no question instead. Only fires after the deterministic comparison has
// already said "wrong", and only for synthesis — every other fill_blank section
// is a single word, which equality (plus the containment rule) handles fine.
async function epaperAiJudgeObjective(question, answer) {
  if (!AI_GRADING) return null;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), AI_TIMEOUT_MS);
  try {
    const res = await fetch(`${OEQ_GRADER_URL}/api/v1/grade`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: controller.signal,
      body: JSON.stringify({
        question: {
          prompt: question.prompt,
          marks: Number(question.marks) || 2,
          section: "synthesis",
          correctAnswer: question.correct_answer || "",
          context: question.context || "",
        },
        markPoints: [],
        answer: answer || "",
      }),
    });
    if (!res.ok) return null;
    const out = await res.json();
    const max = Number(out.maxScore) || Number(question.marks) || 2;
    const score = Number(out.score) || 0;
    // 只有「满分 = 意思完全一致」才提示；部分分（扣了拼写/标点）不改变孩子的判定
    const hit = score >= max ? 1 : 0;
    const why = (out.reasons || []).join(" / ") || (out.points || []).map((x) => x.aiReason).filter(Boolean).join(" / ");
    return { hit, raw: String(why).slice(0, 200) };
  } catch {
    return null;   // grader down, timed out, or disabled — simply no suggestion
  } finally {
    clearTimeout(timer);
  }
}

// Fire-and-forget, same policy as epaperRunAiSuggest: the answer is already
// stored and scored, so a 10-30s model call must never sit on the kid's request.
function epaperRunAiJudgeObjective(itemId, question, answer) {
  if (!AI_GRADING) return;
  epaperAiJudgeObjective(question, answer).then((r) => {
    if (!r) return;
    try {
      db.prepare("UPDATE epaper_session_items SET ai_correct = ?, ai_reason = ? WHERE id = ?")
        .run(r.hit, r.raw, itemId);
    } catch { /* item re-graded or session deleted while we were thinking */ }
    if (r.hit) console.log(`[ai] item ${itemId}: sentence answer judged correct`);
  }).catch(() => { /* never let an AI failure surface anywhere */ });
}

// Always recomputed from current DB state, never incremented by hand — so
// there is no drift between what's stored on epaper_sessions and what the
// items/points actually say. Called at both complete and review.
function epaperComputeScore(db, sessionId) {
  const items = db.prepare(`
    SELECT i.id, i.final_correct, i.grammar_errors, i.lift_zero, i.simplify_half, i.tense_error,
           i.syn_meaning_changed, i.syn_lang_error,
           q.marks, q.question_type, q.section
      FROM epaper_session_items i JOIN epaper_questions q ON q.id = i.question_id
     WHERE i.session_id = ?`).all(sessionId);
  let marksTotal = 0, scoreEarned = 0;
  for (const it of items) {
    marksTotal += it.marks;
    if (it.question_type === "oeq") {
      const pts = db.prepare(
        "SELECT auto_hit, final_hit FROM epaper_item_points WHERE item_id = ?"
      ).all(it.id);
      const hits = pts.reduce((s, p) => s + (p.final_hit !== null ? p.final_hit : p.auto_hit), 0);
      // 照抄直接归零；其余按项倒扣，一题不会被扣成负分
      if (it.lift_zero) {
        scoreEarned += 0;
      } else {
        // 老师的三条规则。原先还有一条"每个语法错误扣 0.5"，实测会和新规则在同一批题上
        // 重叠，把分数压到老师给的分以下（老师并不为拼写/用词小错扣分），已去掉。
        let penalty = 0;
        if (it.simplify_half) penalty += it.marks * 0.5;   // "simplify" 扣一半
        if (it.tense_error) penalty += 1;                  // 语法/时态与题目不符
        scoreEarned += Math.max(0, hits - penalty);
      }
    } else if (it.section === "synthesis") {
      // 意思改变直接 0 分；句子对但语法/标点有错，扣 1 分（老师给 Q62 的 1/2 就是这么来的）
      if (it.syn_meaning_changed || !it.final_correct) scoreEarned += 0;
      else scoreEarned += Math.max(0, it.marks - (it.syn_lang_error ? 1 : 0));
    } else {
      scoreEarned += it.final_correct ? it.marks : 0;
    }
  }
  return { marksTotal, scoreEarned };
}

// ------------------------------------------------- 家长端「孩子作答 PDF」
// 只放需要手写答案的三段：cloze_open / synthesis / comprehension_oeq，内容是
// 原题 + 孩子的答案（不含正确答案、不含分数）。阅读理解用扫描图，因为题目会
// 引用行号。
//
// 用 pdfkit 在后台生成 —— 这是本仓库唯一的第三方依赖（纯 JS，不需要编译）。
// 惰性 require：万一部署时忘了 npm install，服务器照样起得来，只有这个接口报错。
const EPAPER_PDF_SECTIONS = [
  { key: "editing", title: "Editing", range: "Questions 36\u201345",
    marks: 10, shareContext: true, compact: true,
    instr: "Each numbered word contains either a spelling or grammatical error. " +
           "Write the correct word in each box. (10 marks)" },
  { key: "cloze_open", title: "Cloze Passage (open)", range: "Questions 46\u201360",
    marks: 15, shareContext: true,
    instr: "Fill in each blank with a suitable word. (15 marks)" },
  { key: "synthesis", title: "Sentence Synthesis", range: "Questions 61\u201365",
    marks: 10, shareContext: false,
    instr: "For each of the questions 61 to 65, rewrite the given sentence(s) using the " +
           "word(s) provided. Your answer must be in one sentence. The meaning of your " +
           "sentence must be the same as the meaning(s) of the given sentence(s). (10 marks)" },
  { key: "comprehension_oeq", title: "Comprehension (written answers)", range: "Questions 66\u201375",
    marks: 20, shareContext: false, showImage: true,
    instr: "Read the passage and answer questions 66 to 75. (20 marks)" },
];

function epaperAnswersPdf(db, sessionId) {
  return new Promise((resolve, reject) => {
    let PDFDocument;
    try {
      PDFDocument = require("pdfkit");
    } catch {
      return reject(new Error("pdfkit 未安装 —— 在部署目录执行 npm install"));
    }

    const session = db.prepare("SELECT * FROM epaper_sessions WHERE id = ?").get(sessionId);
    if (!session) return reject(new Error("session not found"));
    const rows = db.prepare(`
      SELECT i.answer, q.paper_seq, q.section, q.marks, q.prompt, q.context, q.image
        FROM epaper_session_items i JOIN epaper_questions q ON q.id = i.question_id
       WHERE i.session_id = ?
         AND q.section IN ('editing', 'cloze_open', 'synthesis', 'comprehension_oeq')
       ORDER BY q.paper_seq`).all(sessionId);
    if (!rows.length) return reject(new Error("这份卷子没有需要手写答案的部分"));

    const W = 595.28, H = 841.89, ML = 52, MR = 52, MT = 54, MB = 56, CW = W - ML - MR;
    const INK = "#1a1a1a", GRAY = "#6b7280", ACCENT = "#0f766e";
    const ANS_BG = "#f0f9ff", ANS_BD = "#bae6fd", ANS_LB = "#0369a1", RULE = "#e5e7eb";

    const doc = new PDFDocument({
      size: [W, H], autoFirstPage: false, bufferPages: false,
      margins: { top: MT, bottom: MB, left: ML, right: MR },
      info: { Title: session.paper_key + " — my answers", Author: "Kid Reminder" },
    });
    const chunks = [];
    doc.on("data", (c) => chunks.push(c));
    doc.on("end", () => resolve(Buffer.concat(chunks)));
    doc.on("error", reject);

    let y = MT;
    const newPage = () => { doc.addPage(); y = MT; };
    const need = (h) => { if (y + h > H - MB) newPage(); };
    const put = (str, o = {}) => {
      const width = o.width === undefined ? CW : o.width;
      doc.font(o.font || "Helvetica").fontSize(o.size || 10)
         .fillColor(o.color || INK)
         .text(String(str == null ? "" : str), o.x === undefined ? ML : o.x, y,
               { width, align: o.align || "left", lineGap: o.lineGap || 0 });
      y = doc.y + (o.after || 0);
    };
    const para = (str, font, size, color, after) => {
      const h = doc.font(font).fontSize(size).heightOfString(String(str), { width: CW });
      need(h + 2);
      put(str, { font, size, color, after });
    };

    // ---- 抬头 ----
    newPage();
    put(String(session.paper_key || "paper").toUpperCase().replace(/-/g, " "),
        { font: "Helvetica-Bold", size: 13.5, after: 7 });
    put("English Language \u00b7 Paper 2 \u00b7 my own answers", { size: 9.5, color: GRAY, after: 2 });
    put("Editing \u00b7 Cloze (open) \u00b7 Sentence Synthesis \u00b7 Comprehension (written answers)",
        { size: 9, color: ACCENT, after: 9 });
    doc.moveTo(ML, y).lineTo(W - MR, y).lineWidth(1.4).strokeColor(INK).stroke(); y += 3;
    doc.moveTo(ML, y).lineTo(W - MR, y).lineWidth(0.5).strokeColor(INK).stroke(); y += 12;

    for (const sec of EPAPER_PDF_SECTIONS) {
      const list = rows.filter((r) => r.section === sec.key);
      if (!list.length) continue;

      // 小标题
      need(52);
      y += 10;
      doc.rect(ML, y - 2, 4.5, 17).fill(ACCENT);
      doc.font("Helvetica-Bold").fontSize(12).fillColor(INK)
         .text(sec.title, ML + 12, y + 1, { width: CW - 90, lineBreak: false });
      doc.font("Helvetica").fontSize(9).fillColor(GRAY)
         .text(sec.range, W - MR - 90, y + 3, { width: 90, align: "right", lineBreak: false });
      y += 22;
      para(sec.instr, "Helvetica-Oblique", 8.6, GRAY, 9);

      // 阅读理解：照原样放扫描图（题目引用行号）
      if (sec.showImage) {
        const name = (list.find((r) => r.image) || {}).image;
        const full = name ? path.join(EPAPER_IMAGES_DIR, path.basename(name)) : null;
        if (full && fs.existsSync(full)) {
          const img = doc.openImage(full);
          const avail = H - MT - MB - 8;
          const scale = Math.min(CW / img.width, avail / img.height);
          const dw = img.width * scale, dh = img.height * scale;
          need(dh);
          doc.image(full, ML + (CW - dw) / 2, y, { width: dw, height: dh });
          y += dh + 12;
        }
      }

      // 共享的原文（开放填空的整篇短文只出现一次）
      if (sec.shareContext) {
        const ctx = (list.find((r) => r.context) || {}).context;
        if (ctx) para(ctx, "Helvetica", 9.2, INK, 9);
      }

      for (const it of list) {
        need(66);
        y += 12;
        // 题号方块
        const num = String(it.paper_seq);
        doc.rect(ML, y, 26, 17).fill(INK);
        doc.font("Helvetica-Bold").fontSize(9.5).fillColor("#ffffff")
           .text(num, ML, y + 4.5, { width: 26, align: "center", lineBreak: false });
        doc.font("Helvetica").fontSize(8).fillColor(GRAY)
           .text(it.marks + (it.marks > 1 ? " marks" : " mark"), ML + 33, y + 5,
                 { width: 80, lineBreak: false });
        y += 24;

        // 改错那 10 题的题干是同一句"Write the correct word."，重复印十遍只是噪音；
        // 要考哪个词，看原文里那个 (36) (37) 的编号就够了。
        if (!sec.compact) para(it.prompt, "Helvetica", 9.6, INK, 5);
        else y += 2;

        // 答案框
        const label = "My answer", fs2 = 8;
        const indent = doc.font("Helvetica-Bold").fontSize(fs2).widthOfString(label) + 26;
        const ans = String(it.answer || "").trim() || "(no answer)";
        const lines = doc.font("Helvetica").fontSize(9.6)
                        .heightOfString(ans, { width: CW - 24 - indent });
        const boxH = Math.max(26, lines + 14);
        if (y + boxH > H - MB) newPage();
        const top = y;
        doc.roundedRect(ML, top, CW, boxH, 4).fillAndStroke(ANS_BG, ANS_BD);
        doc.font("Helvetica-Bold").fontSize(fs2).fillColor(ANS_LB)
           .text(label, ML + 10, top + 9, { width: 80, lineBreak: false });
        doc.font("Helvetica").fontSize(9.6).fillColor(INK)
           .text(ans, ML + 10 + indent, top + 8, { width: CW - 24 - indent });
        y = top + boxH + 12;

        doc.moveTo(ML, y).lineTo(W - MR, y).lineWidth(0.6).strokeColor(RULE).stroke();
        y += 6;
      }
    }
    doc.end();
  });
}

// ------------------------------------------------- 英语试卷 mistake report (HTML)
// Renders a self-contained, kid-facing HTML page for one *reviewed* paper-mode
// session: every wrong mcq/fill_blank item, plus every missed oeq mark point,
// each with the original question, the correct answer/model point, a
// plain-language reason it was marked wrong, and a concrete tip. Written in
// English throughout — no exam jargon — so the kid can read it without a
// parent translating (family request, 2026-09-08).
const EPAPER_SECTION_LABELS = {
  grammar_mcq: "Grammar",
  vocab_mcq: "Vocabulary",
  cloze_mcq: "Cloze Passage",
  comprehension_mcq: "Comprehension (multiple-choice)",
  cloze_wordbank: "Cloze Passage (word bank)",
  editing: "Editing",
  cloze_open: "Cloze Passage (open)",
  synthesis: "Sentence Synthesis",
  comprehension_oeq: "Comprehension (written answers)",
};
// Sections whose reading text is ONE passage shared by a whole run of
// questions (mirrors EnglishPaperRunnerView.groupableSections) — shown once
// per section instead of repeated under every question.
// cloze_mcq 也是「一整段短文 + 5 道词义题」的结构（Q16-20 那种）。有些卷子只在第一题
// 上存了短文，其余各题 context 为空 —— 于是孩子在 app 里只看到一句 "The word … means"，
// 没有短文可读（2026-10-17 反馈 SCGS Q17-20）。把它也算共享原文的段落。
const EPAPER_SHARED_TEXT_SECTIONS = new Set(["cloze_wordbank", "cloze_mcq", "editing", "cloze_open", "comprehension_oeq"]);

// 分组段落（改错、完形、阅读理解）的原文只存在该段**第一题**上。app 里同段题目按卷面
// 顺序连着显示，第一题在，所以原文就在。网页端「在线做题」把题目按「最弱优先」重排、
// 还可能只抽其中几题，那个第一题不一定被抽到，孩子就只看到一句「Write the correct
// word.」而没有短文，没法答。所以按「卷子 + 题型」把该段原文找回来（2026-10-17）。
// 带缓存是因为一次组卷会对同一段反复问。
function epaperSectionTextLookup(db) {
  const cache = new Map();
  return (paperKey, section, column) => {
    const key = `${paperKey}|${section}|${column}`;
    if (!cache.has(key)) {
      const row = db.prepare(
        `SELECT ${column} AS t FROM epaper_questions
          WHERE paper_key = ? AND section = ? AND ${column} IS NOT NULL AND ${column} != ''
          ORDER BY paper_seq ASC LIMIT 1`
      ).get(paperKey, section);
      cache.set(key, row ? row.t : "");
    }
    return cache.get(key);
  };
}
// 一道题真正要展示的原文：自己的优先，自己没有就从同段别的题借。
function epaperEffectiveText(db, q, lookup) {
  const own = { context: q.context || "", passage: q.passage || "" };
  if (!EPAPER_SHARED_TEXT_SECTIONS.has(q.section)) return own;
  // 同一张卷子、同一题型里可能有**两段不同的文章**（GEP 卷就有两个 cloze_open：
  // 一段填动词形式、一段开放式填空）。原来 context 空缺时一律向「同题型第一题」
  // 去借，结果开放式填空的孩子看到的是动词形式那一段 —— 他照着看得见的文章填，
  // 被判全错（2026-10-24 实测 15 题）。所以：先用自己的 passage 补，
  // 只有连 passage 都没有时才去借。
  if (!own.context) own.context = own.passage;
  if (!own.context) own.context = lookup(q.paper_key, q.section, "context");
  if (!own.passage) own.passage = own.context || lookup(q.paper_key, q.section, "passage");
  return own;
}

// ------------------------------------------------- 英语错题本：筛选条件
// Shared by the admin list and the redo PDF so that 导出 always matches what the
// parent is looking at. Returns SQL fragments plus a human-readable note that
// gets printed in the PDF header.
function epaperQuestionFilters(url) {
  const paperKey = url.searchParams.get("paperKey") || "";
  const mistakeOnly = url.searchParams.get("mistakeBank") === "1";
  // Multi-select: "cloze_open,editing" — the parent wants to pull the cloze and
  // the editing questions into one worksheet. A single value still works.
  const sections = (url.searchParams.get("section") || "")
    .split(",").map((s) => s.trim()).filter(Boolean);
  const kw = (url.searchParams.get("q") || "").trim();
  // 按「答对过几次」筛：错题本里 105 道从没答对过、106 道答对过一次，混在一起看不出
  // 该练哪一批。maxCorrect=0 就是「还没答对过的」，也是家长最常要的那一档。
  const maxCorrectRaw = (url.searchParams.get("maxCorrect") || "").trim();
  const clauses = [], args = [], notes = [];
  if (paperKey) { clauses.push("paper_key = ?"); args.push(paperKey); notes.push(paperKey); }
  if (mistakeOnly) clauses.push("in_mistake_bank = 1");
  if (maxCorrectRaw !== "") {
    const n = Number(maxCorrectRaw);
    if (Number.isFinite(n) && n >= 0) {
      clauses.push("correct_count <= ?");
      args.push(Math.floor(n));
      // 这行说明会印在重做 PDF 的页眉上，而 PDF 用的是内置 Helvetica（没有中文字形），
      // 所以这里必须写 ASCII —— 中文会变成乱码（2026-10-17 实测踩到）。
      notes.push(n === 0 ? "never correct" : `correct <= ${Math.floor(n)} times`);
    }
  }
  if (sections.length) {
    clauses.push(`section IN (${sections.map(() => "?").join(", ")})`);
    args.push(...sections);
    notes.push(sections.map((s) => EPAPER_SECTION_LABELS[s] || s).join(" + "));
  }
  if (kw) {
    clauses.push("(prompt LIKE ? OR context LIKE ? OR passage LIKE ?)");
    const like = "%" + kw + "%";
    args.push(like, like, like);
    notes.push('"' + kw + '"');
  }
  return { paperKey, mistakeOnly, sections, kw, clauses, args, filterNote: notes.join(" \u00b7 ") };
}

// ------------------------------------------------- 一道阅读题给几个作答空
// app 按卷面画几个框，所以这个数只能从**题目本身**读，不能看得分点：
// acsj-p5-2025 Q69 要填 4 个空却只有 1 个得分点，aitong-2025 Q68 两个空正好
// 两个得分点 —— 两者并不相等。读得出来的信号按可靠性排序：
//   1. 标号 a) b) c) …
//   2. 题干里直接把空印出来了（多个 ___）
//   3. 「Write 1, 2 and 3 in the blanks」这类数字序列
//   4. 明说「state two/three …」（但 "a two-word phrase" 说的是一个短语，不算）
// 读不出来就是 1 个空 —— 绝大多数题本来就只有一个作答空间。
// aitong-2025 Q68 就是因为只有一个框，孩子把两个点写成一句照抄原文的话，
// 撞上「照抄归零」白丢了 2 分（家长 2026-10-14 报的）。
function epaperAnswerBlanks(prompt) {
  const p = String(prompt || "");
  const labels = new Set();
  for (const m of p.matchAll(/(?:^|[\s;(])([a-h])\)/gi)) labels.add(m[1].toLowerCase());
  if (labels.size >= 2) return Math.min(labels.size, 8);
  const blanks = (p.match(/_{2,}/g) || []).length;
  if (blanks >= 2) return Math.min(blanks, 8);
  if (/\b(write|fill|number)\b/i.test(p)) {
    const uniq = [...new Set((p.match(/\b[1-6]\b/g) || []).map(Number))].sort((a, b) => a - b);
    if (uniq.length >= 2 && uniq.every((n, i) => n === i + 1)) return Math.min(uniq.length, 8);
  }
  const w = p.match(/\b(two|three|four)\b(?![\s-]*(?:word|words|mark|marks|line|lines)\b)/i);
  if (w && /\b(state|give|name|list|provide|pick|identify|describe)\b/i.test(p)) {
    return { two: 2, three: 3, four: 4 }[w[1].toLowerCase()];
  }
  return 1;
}

// ------------------------------------------------- 家长端「英语错题本重做 PDF」
// A printable worksheet of the mistake bank: the questions as they were set,
// with room to write, and the answers on their own last page — so the kid can
// redo the set on paper (parent request, 2026-10-13). It honours the same query
// params the admin list uses, so 导出 always matches what is on screen.
//
// Grouped by (paper, section): a passage shared by a run of questions is printed
// once, and a comprehension item gets its line-numbered scan rather than the
// flattened text, because those questions cite lines.
const EPAPER_MISTAKE_ORDER = [
  "grammar_mcq", "vocab_mcq", "cloze_mcq", "comprehension_mcq",
  "cloze_wordbank", "editing", "cloze_open", "synthesis", "comprehension_oeq",
];
const EPAPER_MISTAKE_INSTR = {
  grammar_mcq: "Choose the correct answer and write its number (1, 2, 3 or 4).",
  vocab_mcq: "Choose the correct answer and write its number (1, 2, 3 or 4).",
  cloze_mcq: "Choose the word closest in meaning to the underlined word. Write its number.",
  comprehension_mcq: "Read the texts and choose the best answer. Write its number.",
  cloze_wordbank: "Choose the most suitable word from the word bank. Write its letter in the blank.",
  editing: "Each numbered word contains a spelling or grammatical error. Write the correct word.",
  cloze_open: "Fill in each blank with a suitable word.",
  synthesis: "Rewrite the given sentence(s) using the word(s) provided. One sentence, same meaning.",
  comprehension_oeq: "Read the passage and answer the questions.",
};

function epaperMistakesPdf(db, { rows, filterNote, part = "questions" }) {
  return new Promise((resolve, reject) => {
    let PDFDocument;
    try { PDFDocument = require("pdfkit"); }
    catch { return reject(new Error("pdfkit 未安装 —— 在部署目录执行 npm install")); }
    if (!rows.length) return reject(new Error("没有符合筛选条件的错题"));

    const W = 595.28, H = 841.89, ML = 52, MR = 52, MT = 54, MB = 56, CW = W - ML - MR;
    const INK = "#1a1a1a", GRAY = "#6b7280", ACCENT = "#0f766e", RULE = "#cbd5e1";

    const doc = new PDFDocument({
      size: [W, H], autoFirstPage: false,
      margins: { top: MT, bottom: MB, left: ML, right: MR },
      info: { Title: "English Paper 2 — mistake bank", Author: "Kid Reminder" },
    });
    const chunks = [];
    doc.on("data", (c) => chunks.push(c));
    doc.on("end", () => resolve(Buffer.concat(chunks)));
    doc.on("error", reject);

    let y = MT;
    const newPage = () => { doc.addPage(); y = MT; };
    const need = (h) => { if (y + h > H - MB) newPage(); };
    const put = (str, o = {}) => {
      const width = o.width === undefined ? CW : o.width;
      doc.font(o.font || "Helvetica").fontSize(o.size || 10)
         .fillColor(o.color || INK)
         .text(String(str == null ? "" : str), o.x === undefined ? ML : o.x, y,
               { width, align: o.align || "left", lineGap: o.lineGap || 0 });
      y = doc.y + (o.after || 0);
    };
    const para = (str, font, size, color, after, opts = {}) => {
      const width = opts.width === undefined ? CW : opts.width;
      const h = doc.font(font).fontSize(size).heightOfString(String(str), { width });
      need(Math.min(h, H - MT - MB) + 2);
      put(str, { font, size, color, after, width, x: opts.x, lineGap: opts.lineGap });
    };
    // Ruled writing lines.
    const writingLines = (n, gap = 19) => {
      for (let i = 0; i < n; i++) {
        need(gap);
        doc.moveTo(ML, y).lineTo(W - MR, y).lineWidth(0.5).strokeColor(RULE).stroke();
        y += gap;
      }
      y += 6;
    };
    const questionHead = (it) => {
      need(40);
      y += 10;
      doc.rect(ML, y, 30, 17).fill(INK);
      doc.font("Helvetica-Bold").fontSize(9.5).fillColor("#ffffff")
         .text(String(it.paper_seq), ML, y + 4.5, { width: 30, align: "center", lineBreak: false });
      doc.font("Helvetica").fontSize(8).fillColor(GRAY)
         .text(it.marks + (it.marks > 1 ? " marks" : " mark"), ML + 37, y + 5, { width: 80, lineBreak: false });
      y += 23;
    };

    // The shared passage is stored on the FIRST question of a run (q26/q36/q46),
    // and the mistake bank usually does NOT contain that one — so read it from
    // the paper instead of hoping it survived the filter. Without this the cloze
    // sections printed as bare numbered boxes with nothing to fill in.
    const sharedContextFor = (paperKey, sec) => {
      if (!EPAPER_SHARED_TEXT_SECTIONS.has(sec) || sec === "comprehension_oeq") return "";
      const r = db.prepare(
        `SELECT context FROM epaper_questions
          WHERE paper_key = ? AND section = ? AND context <> ''
          ORDER BY paper_seq LIMIT 1`).get(paperKey, sec);
      return r ? r.context : "";
    };

    // ---------------- 抬头 ----------------
    // Two files are produced from one export click: the worksheet, and the
    // answers on their own (parent, 2026-10-13) so the kid never has them in hand.
    const answersOnly = part === "answers";
    newPage();
    put(answersOnly ? "ENGLISH PAPER 2 \u00b7 MISTAKE BANK \u00b7 ANSWERS"
                    : "ENGLISH PAPER 2 \u00b7 MISTAKE BANK",
        { font: "Helvetica-Bold", size: 14, after: 6 });
    if (answersOnly) {
      put("For the parent \u2014 keep this away from the kid until the set is done.",
          { size: 9.5, color: GRAY, after: 2 });
    } else {
      put("Redo this set on paper. The answers are in the separate answers file.",
          { size: 9.5, color: GRAY, after: 2 });
      put("Comprehension questions are not included \u2014 redo those in the app, where the passage is on screen.",
          { size: 8.5, color: GRAY, after: 2 });
    }
    // 页眉这行只能有 ASCII：Helvetica 没有中文字形，中文会印成乱码。筛选题型/卷子的
    // 说明本来就是英文，但家长如果用中文当搜索词，那一段就会是中文 —— 逐段清掉非
    // ASCII 的片段（中文关键字本来也搜不到英文题干），留下能显示的部分（2026-10-17）。
    const printableNote = String(filterNote || "")
      .split(" \u00b7 ")
      .map((part) => part.replace(/[^\x20-\x7E]/g, "").replace(/^["\s]+|["\s]+$/g, "").trim())
      .filter((part) => /[A-Za-z0-9]/.test(part))   // 清完变成空壳的（如中文关键字）整段丢掉
      .join("  \u00b7  ");
    put(new Date().toISOString().slice(0, 10) + "  \u00b7  " + rows.length +
        (rows.length === 1 ? " question" : " questions") +
        (printableNote ? "  \u00b7  " + printableNote : ""), { size: 9, color: ACCENT, after: 9 });
    doc.moveTo(ML, y).lineTo(W - MR, y).lineWidth(1.4).strokeColor(INK).stroke(); y += 3;
    doc.moveTo(ML, y).lineTo(W - MR, y).lineWidth(0.5).strokeColor(INK).stroke(); y += 12;
    if (answersOnly) { y -= 12; }

    // ---------------- 题目 ----------------
    const byPaper = new Map();
    for (const r of rows) {
      if (!byPaper.has(r.paper_key)) byPaper.set(r.paper_key, []);
      byPaper.get(r.paper_key).push(r);
    }

    if (!answersOnly) {
    for (const [paperKey, list] of byPaper) {
      const first = list[0];
      need(74);
      y += 14;
      doc.rect(ML, y - 2, 4.5, 17).fill(INK);
      doc.font("Helvetica-Bold").fontSize(12).fillColor(INK)
         .text(String(first.school || paperKey) + (first.year ? "  " + first.year : ""),
               ML + 12, y + 1, { width: CW - 90, lineBreak: false });
      doc.font("Helvetica").fontSize(8.5).fillColor(GRAY)
         .text(list.length + " \u00d7", W - MR - 60, y + 3, { width: 60, align: "right", lineBreak: false });
      y += 20;

      for (const sec of EPAPER_MISTAKE_ORDER) {
        const group = list.filter((r) => r.section === sec).sort((a, b) => a.paper_seq - b.paper_seq);
        if (!group.length) continue;

        const imgInfo = null;   // only comprehension sections carry images, and those are excluded

        need(64);
        y += 10;
        doc.font("Helvetica-Bold").fontSize(10.5).fillColor(ACCENT)
           .text(EPAPER_SECTION_LABELS[sec] || sec, ML, y, { width: CW - 100, lineBreak: false });
        const groupMarks = group.reduce((n, r) => n + r.marks, 0);
        const seqLabel = group[0].paper_seq === group[group.length - 1].paper_seq
          ? "Q" + group[0].paper_seq
          : "Q" + group[0].paper_seq + "\u2013" + group[group.length - 1].paper_seq;
        doc.font("Helvetica").fontSize(8.5).fillColor(GRAY)
           .text(seqLabel + "  (" + groupMarks + (groupMarks === 1 ? " mark)" : " marks)"),
                 W - MR - 110, y + 2, { width: 110, align: "right", lineBreak: false });
        y += 15;
        para(EPAPER_MISTAKE_INSTR[sec] || "", "Helvetica-Oblique", 8.6, GRAY, 8);

        // 共享原文：每段只印一次。优先回卷子取（错题本里常常没有第一题），
        // 退回筛选结果里带的那份（cloze_mcq 这类每题都带 context 的段落）。
        if (EPAPER_SHARED_TEXT_SECTIONS.has(sec) && sec !== "comprehension_oeq") {
          const ctx = sharedContextFor(paperKey, sec)
            || (group.find((r) => (r.context || "").trim()) || {}).context;
          if (ctx) para(ctx, "Helvetica", 9.2, INK, 10);
        }

        let printedCtx = null;   // 上一题印过的原文，同一段不重复印
        for (const it of group) {
          // 改错/填空三类：题干都是同一句指令，原文里的空号已经指明题号，重复十遍只是噪音
          const compact = ["cloze_wordbank", "editing", "cloze_open"].includes(sec);
          const opts = it.question_type === "mcq" && it.options ? JSON.parse(it.options) : [];
          // 段落自带原文：句子改写的 context 是「要改写的原句」（每题一条），
          // 词汇/cloze 选择的 context 是含划线词的那整段短文（一组共享）。
          // 共享的只印一次，逐题的每题都印 —— 不印这些题根本没法做。
          const ctxText = (!EPAPER_SHARED_TEXT_SECTIONS.has(sec)
                           && String(it.context || "").trim()
                           && String(it.context).trim() !== printedCtx)
            ? String(it.context).trim() : "";
          // Reserve the whole block (head + context + prompt + options) up front:
          // printing the head first left an MCQ's number at the foot of a page
          // with its four options overleaf.
          const promptText = compact ? ""
            : (sec === "synthesis" ? epaperSynthesisPrompt(it.prompt) : String(it.prompt || ""));
          const promptH = compact ? 0 : doc.font("Helvetica").fontSize(9.6)
            .heightOfString(promptText, { width: CW });
          const ctxH = ctxText ? doc.font("Helvetica").fontSize(9.2)
            .heightOfString(ctxText, { width: CW }) + 6 : 0;
          const optsH = opts.length ? doc.font("Helvetica").fontSize(9.4)
            .heightOfString(opts.map((o, i) => "(" + (i + 1) + ")  " + o).join("\n"),
                            { width: CW - 14, lineGap: 2 }) : 0;
          need(34 + ctxH + promptH + optsH + 16);

          if (ctxText) { para(ctxText, "Helvetica", 9.2, INK, 6); printedCtx = ctxText; }
          else if (!String(it.context || "").trim()) printedCtx = null;

          questionHead(it);
          if (!compact) para(promptText, "Helvetica", 9.6, INK, 5);

          if (opts.length) {
            opts.forEach((o, i) => put("(" + (i + 1) + ")  " + o,
              { x: ML + 14, width: CW - 14, size: 9.4, after: 2 }));
            y += 4;
          } else if (sec === "comprehension_oeq") {
            writingLines(Math.max(2, Math.min(5, it.marks + 1)));
          } else if (compact) {
            need(22);
            doc.moveTo(ML + 4, y + 12).lineTo(ML + 190, y + 12).lineWidth(0.6).strokeColor(RULE).stroke();
            y += 24;
          } else {
            writingLines(it.marks >= 2 ? 2 : 1);
          }
          y += 2;
        }
      }
    }
    }

    // ---------------- 答案 ----------------
    if (part !== "questions") {
      // In the combined file this starts a fresh page under an "ANSWERS"
      // heading; in the answers-only file the page header already says it.
      if (!answersOnly) {
        newPage();
        put("ANSWERS", { font: "Helvetica-Bold", size: 13, after: 4 });
        put("For the parent \u2014 the kid should not need this page until the set is done.",
            { size: 9, color: GRAY, after: 10 });
        doc.moveTo(ML, y).lineTo(W - MR, y).lineWidth(1).strokeColor(INK).stroke(); y += 10;
      }

      for (const [paperKey, list] of byPaper) {
        const first = list[0];
      need(50); y += 8;
      put(String(first.school || paperKey) + (first.year ? "  " + first.year : ""),
          { font: "Helvetica-Bold", size: 10.5, after: 6 });
      for (const sec of EPAPER_MISTAKE_ORDER) {
        const group = list.filter((r) => r.section === sec).sort((a, b) => a.paper_seq - b.paper_seq);
        if (!group.length) continue;
        need(40); y += 4;
        para(EPAPER_SECTION_LABELS[sec] || sec, "Helvetica-Bold", 9.2, ACCENT, 4);

        // 填空题答案用逗号连成一两行，阅读理解逐题列得分点
        if (group[0].question_type !== "oeq") {
          const parts = group.map((r) => r.paper_seq + ". " + (String(r.correct_answer || "").trim() || "—"));
          para(parts.join("    "), "Helvetica", 9.2, INK, 8, { lineGap: 3 });
        } else {
          for (const r of group) {
            const pts = db.prepare(
              `SELECT seq, description FROM epaper_mark_points WHERE question_id = ? ORDER BY seq`).all(r.id);
            need(28);
            put(r.paper_seq + ".  (" + r.marks + (r.marks > 1 ? " marks" : " mark") + ")",
                { font: "Helvetica-Bold", size: 9.2, after: 2 });
            const lines = pts.length ? pts.map((p) => "\u2022 " + (p.description || "")).join("\n")
                                     : (String(r.correct_answer || "").trim() || "\u2014");
            para(lines, "Helvetica", 9, INK, 7, { x: ML + 14, width: CW - 14, lineGap: 2 });
          }
        }
      }
      }
    }

    doc.end();
  });
}


// 句子改写的题干自带一句套话（"Rewrite, keeping the same meaning, in ONE sentence:"），
// 每道题都印一遍很吵，而段落小标题下面已经写了同样的要求，所以印的时候去掉。
// 只在前缀里没有引号时才去 —— 引号说明这句带着具体考点（"beginning with \"No
// sooner\""、"using the word \"so\""），那是必须留给孩子的信息。
function epaperSynthesisPrompt(prompt) {
  const s = String(prompt || "").trim();
  if (!/^Rewrite\b/i.test(s)) return s;
  const colon = s.indexOf(":");
  const quotes = [s.indexOf("\""), s.indexOf("\u201c"), s.indexOf("'")].filter((i) => i >= 0);
  const firstQuote = quotes.length ? Math.min(...quotes) : Infinity;
  if (colon >= 0 && colon < firstQuote) return s.slice(colon + 1).trim();
  const m = /^(Rewrite[^"\u201c']*?\.)\s+/.exec(s);
  if (m) return s.slice(m[0].length).trim();
  return s;
}

function epaperEscapeHtml(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

// Cheap Levenshtein distance — used only to tell "misspelled a word you
// clearly know" apart from "picked a genuinely different word" in Editing.
function epaperEditDistance(a, b) {
  a = String(a || "").toLowerCase().trim();
  b = String(b || "").toLowerCase().trim();
  const m = a.length, n = b.length;
  const d = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
  for (let i = 0; i <= m; i++) d[i][0] = i;
  for (let j = 0; j <= n; j++) d[0][j] = j;
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      d[i][j] = a[i - 1] === b[j - 1] ? d[i - 1][j - 1]
        : 1 + Math.min(d[i - 1][j], d[i][j - 1], d[i - 1][j - 1]);
    }
  }
  return d[m][n];
}

// Picks a plain-language "why" + "how to improve" for one wrong mcq/fill_blank
// item, based on its section and (for editing) how close the answer was.
function epaperItemTip(section, kidAnswer, correctAnswer) {
  switch (section) {
    case "editing":
      return epaperEditDistance(kidAnswer, correctAnswer) <= 2
        ? { why: "This is a spelling slip — you already know the word, you just missed a letter or two.",
            tip: "Write the correct spelling out 5 times, saying each letter out loud as you write it." }
        : { why: "This wasn't quite the fix the sentence needed.",
            tip: "Read the sentence slowly, word by word — the mistake is often a small word that's easy to skim past." };
    case "cloze_open":
      return { why: "Your word fits the general idea, but it's not the exact word this sentence is looking for.",
               tip: "Reread the sentence (and the one before it) and ask which exact word matches the feeling the writer wants." };
    case "synthesis":
      return { why: "The meaning is close, but the sentence structure or grammar doesn't fully match what the question asked for.",
               tip: "Practice this exact pattern a few more times with new sentences, until the structure feels automatic." };
    case "vocab_mcq":
      return { why: "You picked a word that's close in meaning, but not the best match here.",
               tip: "Try each option in the sentence out loud — ask which one an English speaker would really say." };
    default:
      return { why: "This one didn't match the answer key.",
               tip: "Read the explanation below, then try explaining in your own words why the correct answer works." };
  }
}

// Same idea, for one missed oeq mark point — grouped by point_kind, which
// captures WHY that kind of point tends to get missed regardless of paper.
function epaperPointTip(pointKind) {
  switch (pointKind) {
    case "textual_evidence":
      return { why: "Your answer didn't refer to this exact detail from the passage.",
               tip: "Go back to the passage and use the writer's own words/details, not just your memory of what happened." };
    case "inference":
      return { why: "You described what happened, but not what it shows or why it matters — that's what this mark is for.",
               tip: "After writing the fact, add one more sentence: “This shows that…” or “This means…”." };
    case "multi_part":
      return { why: "This question has more than one part, and your answer didn't fully cover this part.",
               tip: "Number each part of your answer to match the parts of the question, so nothing gets left out." };
    default: // "keyword"
      return { why: "Your answer was missing this specific idea.",
               tip: "Check the passage again for this exact point and add it in, even if you think you implied it." };
  }
}

// 把错题报告的 HTML 渲染成 PDF。
//
// 为什么不直接让浏览器 window.print()：那只会弹打印框，家长点了「保存 PDF」也不一定
// 能把文件存下来（2026-10-17 反馈：「显示的是打印，然后又没有保存下来」）。所以服务端
// 用本机 Chrome 的 --print-to-pdf 把**同一份** HTML 渲染成 PDF 直接下载 —— 排版和屏幕
// 上看到的一致，也不用再写一套 pdfkit 渲染器。
// Chrome 路径可用 REPORT_CHROME_PATH 覆盖；找不到就抛错，由路由回退成打开 HTML。
const REPORT_CHROME_CANDIDATES = [
  process.env.REPORT_CHROME_PATH,
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/Applications/Chromium.app/Contents/MacOS/Chromium",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
].filter(Boolean);

function findReportChrome() {
  for (const p of REPORT_CHROME_CANDIDATES) {
    try { if (fs.statSync(p).isFile()) return p; } catch { /* try the next one */ }
  }
  return null;
}

function epaperReportPdf(html, timeoutMs = 25000) {
  return new Promise((resolve, reject) => {
    const chrome = findReportChrome();
    if (!chrome) return reject(new Error("本机没有找到 Chrome，暂时无法直接生成 PDF"));
    let dir;
    try {
      dir = fs.mkdtempSync(path.join(os.tmpdir(), "epaper-report-"));
    } catch (e) {
      return reject(e);
    }
    const htmlPath = path.join(dir, "report.html");
    const pdfPath = path.join(dir, "report.pdf");
    const cleanup = () => { try { fs.rmSync(dir, { recursive: true, force: true }); } catch { /* best effort */ } };
    try {
      fs.writeFileSync(htmlPath, html, "utf8");
    } catch (e) {
      cleanup();
      return reject(e);
    }
    execFile(chrome, [
      "--headless=new", "--no-sandbox", "--disable-gpu",
      "--no-pdf-header-footer", "--virtual-time-budget=2000",
      `--print-to-pdf=${pdfPath}`, "file://" + htmlPath,
    ], { timeout: timeoutMs, killSignal: "SIGKILL" }, (err) => {
      try {
        if (err) return reject(new Error("渲染 PDF 失败：" + err.message));
        const buf = fs.readFileSync(pdfPath);
        if (buf.length < 5 || buf.subarray(0, 4).toString("latin1") !== "%PDF") {
          return reject(new Error("渲染出来的文件不是 PDF"));
        }
        resolve(buf);
      } catch (e) {
        reject(e);
      } finally {
        cleanup();
      }
    });
  });
}

// 句子改写 + 阅读理解「Booklet B」打印讲义 -----------------------------------
// 这两类题不在线上作答（paper 模式开 session 时已排除，见 POST /api/epaper/sessions）：
// 孩子把线上题做完，app 自动把这份 PDF 下载到「下载」文件夹并打开，打印后在纸上完成。
// 2026-11-03 曾一次性批量生成过全部旧卷，之后新导入的卷没有讲义，app 又静默跳过，
// 于是 2026-11-24 家长投诉「app 让孩子在屏幕上做句子改写」。现在改成服务端按需生成：
// 版式复刻原版（蓝色章节条、原文整页图、红色分值、答题横线、表格），走 mistakes.pdf
// 同一套本机 Chrome 渲染。缓存在 handouts/<paper_key>.pdf，自愈式失效：题干或原文图
// 只要比 PDF 新就重渲染，导入工具重新导卷后无需任何手动清理。
const HANDOUTS_DIR = path.join(__dirname, "handouts");
// 模版改版时 +1：由**本服务**生成过的讲义（带旁车 .ver 文件）会重渲染。
// 3: 原文图限高整页显示（v2 把竖长原文图劈成了两页）。
// 11-03 那批没有旁车文件的旧 PDF 视为合格存量，不主动重刷（版式更好，含特例表格），
// 题干/原文图更新后仍会按 mtime 自动重建。
// 4: 去掉图页后重复的分页符（v3 多出一页空白页）。
// 5: 句型转换原句与开局词分行（家长反馈老卷挤一行、新卷 context 里的原句没显示）。
// 6: context 卷的开局词也走加粗缩进样式，与其余卷一致。
const HANDOUT_TEMPLATE_VERSION = "6";
const handoutInFlight = new Map(); // paperKey -> Promise<Buffer|null>

function epaperHandoutFresh(db, paperKey, file) {
  let mt;
  try { mt = fs.statSync(file).mtimeMs; } catch { return false; }
  try {
    if (fs.readFileSync(file + ".ver", "utf8").trim() !== HANDOUT_TEMPLATE_VERSION) return false;
  } catch { /* 无旁车 = 11-03 存量批次，照常供给 */ }
  // created_at 是 datetime('now')（UTC 文本）；mtimeMs 是纪元毫秒，可直接比。
  const q = db.prepare(
    `SELECT MAX(datetime(created_at)) AS newest FROM epaper_questions
      WHERE paper_key = ? AND section IN ('synthesis', 'comprehension_oeq')`
  ).get(paperKey);
  if (q && q.newest && Date.parse(q.newest.replace(" ", "T") + "Z") > mt) return false;
  try {
    if (fs.statSync(path.join(EPAPER_IMAGES_DIR, `${paperKey}-passage.png`)).mtimeMs > mt) return false;
  } catch { /* 没有原文图不算过期 */ }
  return true;
}

function handoutEsc(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// 题干 → HTML。支持：[2m] 分值标红、markdown 管道表格（True/False 那类）、换行。
function handoutPromptHTML(raw) {
  let t = handoutEsc(raw);
  t = t.replace(/\[(\d+\s*m)\]/g, '<span class="mk">[$1]</span>');
  const out = [];
  let table = [];
  const flush = () => {
    if (!table.length) return;
    const rows = table.map((line) => line.replace(/^\||\|$/g, "").split("|").map((c) => c.trim()));
    let head = null;
    const body = [];
    for (const cells of rows) {
      if (cells.every((c) => /^:?-{2,}:?$/.test(c) || c === "")) { continue; }
      if (head === null) head = cells; else body.push(cells);
    }
    let html = '<table class="tbl">';
    if (head) html += "<tr>" + head.map((c) => `<th>${c}</th>`).join("") + "</tr>";
    for (const cells of body) html += "<tr>" + cells.map((c) => `<td>${c}</td>`).join("") + "</tr>";
    out.push(html + "</table>");
    table = [];
  };
  for (const line of t.split("\n")) {
    if (/^\s*\|/.test(line)) { table.push(line); continue; }
    flush();
    out.push(line);
  }
  flush();
  return out.join("<br>").replace(/(?:<br>)+$/, "");
}

// 句型转换的存法在各卷之间不统一：新卷原句在 context；老卷混在 prompt 里（有的
// 带 "Rewrite…" 指令 + 引号原句，有的干脆原句和开局词连写）。统一拆成
// {original, opening}，打印讲义和家长答案包共用这一份拆解逻辑。
function epaperSynthesisParts(q) {
  const ctx = (q.context || "").trim();
  if (ctx) return { original: ctx, opening: (q.prompt || "").trim() };
  const p = (q.prompt || "").trim();
  const m = /^Rewrite\b[^:]*:\s*(?:"((?:[^"\\]|\\.)+)"|'((?:[^'\\]|\\.)+)')\s*([\s\S]*)$/.exec(p);
  if (m) return { original: m[1] || m[2] || "", opening: (m[3] || "").trim() };
  if (/_{3,}/.test(p)) {
    const sents = p.split(/(?<=\.)\s+/);
    const gi = sents.findIndex((s) => /_{3,}/.test(s));
    if (gi > 0) return { original: sents.slice(0, gi).join(" "), opening: sents.slice(gi).join(" ") };
  }
  return { original: "", opening: p };
}

function handoutSynthesisHTML(q) {
  const { original, opening } = epaperSynthesisParts(q);
  const bits = [];
  if (original) bits.push(`<span class="src">${handoutPromptHTML(original)}</span>`);
  if (opening) bits.push(`<b class="go">${handoutPromptHTML(opening)}</b>`);
  return bits.join("<br>");
}

function epaperBuildHandoutHTML(db, paperKey) {
  const rows = db.prepare(
    `SELECT * FROM epaper_questions
      WHERE paper_key = ? AND section IN ('synthesis', 'comprehension_oeq')
      ORDER BY CASE section WHEN 'synthesis' THEN 0 ELSE 1 END, paper_seq ASC`
  ).all(paperKey);
  if (!rows.length) return null;

  const meta = db.prepare(
    "SELECT school, year FROM epaper_questions WHERE paper_key = ? LIMIT 1"
  ).get(paperKey) || {};
  const school = meta.school || paperKey;
  const lv = /\(P(\d)\)/.exec(school);
  const levelTag = lv ? "" : "P6 ";
  const synth = rows.filter((r) => r.section === "synthesis");
  const oeq = rows.filter((r) => r.section === "comprehension_oeq");
  const marks = (list) => list.reduce((a, r) => a + (r.marks || 1), 0);
  const total = marks(synth) + marks(oeq);

  const imgFile = path.join(EPAPER_IMAGES_DIR, `${paperKey}-passage.png`);
  let passageTag = "";
  let passageNote = "原文见试卷；题目里的行号就是原文右侧的编号。";
  try {
    const b64 = fs.readFileSync(imgFile).toString("base64");
    passageTag = `<div class="passage-page"><img src="data:image/png;base64,${b64}" alt="passage"></div>`;
    passageNote = "根据上一页的原文回答。题目里的行号就是原文右侧的编号。";
  } catch { /* 没裁原文图：不带图页 */ }

  const lines = (n) => '<div class="ans">' + '<div class="rl"></div>'.repeat(n) + "</div>";
  const uni = synth.length && synth.every((r) => (r.marks || 1) === (synth[0].marks || 1))
    ? ` (${synth.length} × ${synth[0].marks || 1} = ${marks(synth)} marks)` : ` (${marks(synth)} marks)`;

  const secA = synth.length ? `
    <h2>Section A · Sentence Synthesis${uni}</h2>
    <div class="note">For each question, rewrite the sentence(s) in ONE sentence, keeping the same meaning, beginning with the words given.</div>
    ${synth.map((r, i) => `<div class="q"><b>Q${i + 1}</b> ${handoutSynthesisHTML(r)}${lines(2)}</div>`).join("")}` : "";
  const secB = oeq.length ? `
    ${synth.length ? '<div class="brk"></div>' : ""}
    ${passageTag}
    <h2>Section B · Comprehension Open-Ended (${marks(oeq)} marks)</h2>
    <div class="note zh">${passageNote}</div>
    ${oeq.map((r, i) => `<div class="q"><b class="num">${i + 1}.</b> ${handoutPromptHTML(r.prompt)}${lines((r.marks || 1) + 1)}</div>`).join("")}` : "";

  return `<!doctype html><html><head><meta charset="utf-8"><style>
    @page { size: A4; margin: 16mm 18mm; }
    body { font-family: "Times New Roman", "Songti SC", serif; font-size: 12pt; color: #111; margin: 0; }
    h1 { font-family: -apple-system, "Helvetica Neue", sans-serif; font-size: 19pt; margin: 0 0 2px; }
    .sub { font-family: -apple-system, sans-serif; color: #333; font-size: 10pt; margin-bottom: 14px; }
    h2 { font-family: -apple-system, sans-serif; background: #2563a8; color: #fff; font-size: 12.5pt;
         padding: 8px 12px; border-radius: 5px; margin: 14px 0 10px; }
    .note { background: #eef4fb; border-left: 3px solid #2563a8; color: #333; font-size: 9.5pt;
            font-family: -apple-system, sans-serif; padding: 7px 10px; margin-bottom: 12px; }
    .note.zh { font-size: 10pt; }
    .q { margin: 0 0 14px; page-break-inside: avoid; }
    .q b { margin-right: 6px; }
    .q .src, .q .go { display: block; margin: 1px 0 0 22px; }
    .q .num { display: inline-block; min-width: 22px; }
    .mk { color: #b00000; font-weight: bold; }
    .rl { border-bottom: 1px solid #888; height: 27px; }
    .ans { margin-top: 8px; }
    .tbl { border-collapse: collapse; width: 100%; margin-top: 6px; font-size: 11pt; }
    .tbl th { background: #ececec; border: 1px solid #999; padding: 6px 8px; text-align: left;
              font-family: -apple-system, sans-serif; font-size: 10pt; }
    .tbl td { border: 1px solid #999; padding: 14px 8px; min-width: 40px; }
    .passage-page { page-break-after: always; }
    .passage-page img { max-width: 100%; max-height: 263mm; display: block; margin: 0 auto; }
    .brk { page-break-after: always; }
  </style></head><body>
    <h1>${handoutEsc(school)} · ${levelTag}English Prelim ${meta.year || ""}</h1>
    <div class="sub">Booklet B — Sentence Synthesis &amp; Comprehension Open-Ended&nbsp;&nbsp;|&nbsp;&nbsp;${total} marks</div>
    ${secA}
    ${secB}
  </body></html>`;
}

async function ensureEpaperHandout(db, paperKey) {
  const file = path.join(HANDOUTS_DIR, `${paperKey}.pdf`);
  if (epaperHandoutFresh(db, paperKey, file)) return fs.readFileSync(file);
  if (handoutInFlight.has(paperKey)) return handoutInFlight.get(paperKey);
  const p = (async () => {
    const html = epaperBuildHandoutHTML(db, paperKey);
    if (!html) return null;
    const buf = await epaperReportPdf(html);
    fs.mkdirSync(HANDOUTS_DIR, { recursive: true });
    const tmp = `${file}.tmp${process.pid}`;
    fs.writeFileSync(tmp, buf);
    fs.renameSync(tmp, file);
    fs.writeFileSync(file + ".ver", HANDOUT_TEMPLATE_VERSION);
    console.log(`[kid-reminder] handout regenerated: ${paperKey}.pdf (${buf.length}B)`);
    return buf;
  })().finally(() => handoutInFlight.delete(paperKey));
  handoutInFlight.set(paperKey, p);
  return p;
}

// ---------------------------------------------------------- 纸面题答案包（家长核对）
// 句子改写 + 阅读理解开放题孩子在纸上做，家长核对时需要答案：改写题给原句/开局词/
// 参考答案；开放题给得分点，并由 AI（走 oeq-grader 的 /api/v1/chat 中转 DeepSeek，
// 密钥单点存放在那边）补家长最想看的两样：原文中文翻译 + 逐题答题思路。
// 生成结果按内容哈希缓存进 epaper_ai —— 题干/得分点/原文改过自动失效，重新点一下
// 按钮即重生成。
function hashText(s) { return crypto.createHash("sha256").update(String(s)).digest("hex").slice(0, 32); }

const epaperAiInFlight = new Map(); // paperKey -> Promise

async function callOeqChat(messages, maxTokens) {
  const res = await fetch(`${OEQ_GRADER_URL}/api/v1/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages, max_tokens: maxTokens }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || !data.content) throw new Error(data.error || `oeq-grader chat HTTP ${res.status}`);
  return data;
}

function epaperAiGet(db, kind, ref, hash) {
  const row = db.prepare("SELECT zh, content_hash FROM epaper_ai WHERE kind = ? AND ref = ?").get(kind, ref);
  return row && row.content_hash === hash ? row.zh : "";
}

function epaperAiPut(db, kind, ref, hash, zh, model) {
  db.prepare(
    `INSERT INTO epaper_ai (kind, ref, content_hash, zh, model) VALUES (?, ?, ?, ?, ?)
     ON CONFLICT(kind, ref) DO UPDATE SET content_hash = excluded.content_hash, zh = excluded.zh,
                                          model = excluded.model, created_at = datetime('now')`
  ).run(kind, ref, hash, zh, model || "");
}

// 组答案包。generate=true 时把缺的 AI 部分（逐题思路 + 原文翻译）补齐，force
// 则全部重出 —— 思路一次调用出全卷（模型看得到全文，跨题指路更准），翻译单独一次。
async function epaperBuildAnswerKey(db, paperKey, { generate = false, force = false } = {}) {
  const meta = db.prepare("SELECT school, year FROM epaper_questions WHERE paper_key = ? LIMIT 1").get(paperKey);
  if (!meta) return { error: "paper not found", status: 404 };
  const qRows = db.prepare(
    `SELECT * FROM epaper_questions
      WHERE paper_key = ? AND section IN ('synthesis','comprehension_oeq')
      ORDER BY CASE section WHEN 'synthesis' THEN 0 ELSE 1 END, paper_seq`
  ).all(paperKey);
  if (!qRows.length) return { error: "这份卷子没有纸面题（句子改写/阅读开放题）", status: 404 };

  const jsonOr = (s, d) => { try { return JSON.parse(s); } catch { return d; } };
  const pointStmt = db.prepare("SELECT seq, point_kind, description, keywords FROM epaper_mark_points WHERE question_id = ? ORDER BY seq");

  const synthesis = qRows.filter((r) => r.section === "synthesis").map((r) => {
    const { original, opening } = epaperSynthesisParts(r);
    return {
      id: r.id, seq: r.paper_seq, marks: r.marks, original, opening,
      answers: (r.correct_answer || "").split("/").map((s) => s.trim()).filter(Boolean),
      explanation: r.explanation || "",
      verdict: r.manual_verdict || "", correctCount: r.correct_count, inMistakeBank: !!r.in_mistake_bank,
    };
  });

  const oeq = [];
  let passageText = "";
  for (const r of qRows.filter((x) => x.section === "comprehension_oeq")) {
    if (!passageText && r.passage) passageText = r.passage;
    const points = pointStmt.all(r.id).map((p) => ({
      seq: p.seq, kind: p.point_kind, description: p.description, keywords: jsonOr(p.keywords, []),
    }));
    const qHash = hashText(`${r.prompt}\n${points.map((p) => p.description).join("|")}`);
    oeq.push({
      seq: r.paper_seq, marks: r.marks, prompt: r.prompt, explanation: r.explanation || "",
      points, ref: r.source_ref, hash: qHash,
      analysis: epaperAiGet(db, "question", r.source_ref, qHash),
    });
  }
  const pHash = passageText ? hashText(passageText) : "";
  let passageZh = pHash ? epaperAiGet(db, "passage", paperKey, pHash) : "";

  const aiIssues = [];
  if (generate) {
    const needAnalysis = oeq.filter((q) => force || !q.analysis);
    if (needAnalysis.length) {
      const sys = "你是资深新加坡小学英语老师。给家长写每道阅读理解开放题的「答题思路」："
        + "从原文哪里找（引用行号或段落）、要什么证据或推理、答案该包含哪些关键点。"
        + "简体中文，每题两三句，站在『孩子还没做、家长还没细读原文』的角度。"
        + "严格每题输出一行，格式：Q<卷面题号>: <思路>。不要输出其它任何文字。";
      const listing = needAnalysis.map((q) =>
        `Q${q.seq} (${q.marks}分): ${q.prompt}\n得分点: ${q.points.map((p) => p.description).join("；") || "（无得分点，按参考答案）"}`
      ).join("\n");
      const user = `【原文】\n${passageText || "（原文未入库，仅凭题干和得分点写思路）"}\n\n【题目】\n${listing}`;
      try {
        const r = await callOeqChat([{ role: "system", content: sys }, { role: "user", content: user }], 3000);
        const got = new Map();
        for (const line of String(r.content).split("\n")) {
          const m = line.match(/^\s*Q?(\d{1,3})\s*[:：]\s*(.+)$/);
          if (m) got.set(parseInt(m[1], 10), m[2].trim());
        }
        for (const q of needAnalysis) {
          const text = got.get(q.seq);
          if (text) { epaperAiPut(db, "question", q.ref, q.hash, text, r.model); q.analysis = text; }
          else aiIssues.push(`第 ${q.seq} 题的思路模型没有按行返回，可再点一次重试`);
        }
      } catch (err) {
        aiIssues.push(`思路生成失败：${err.message}`);
      }
    }
    if (pHash && (force || !passageZh)) {
      const sys = "把英文阅读理解原文翻译成忠实、通顺的简体中文，给小学生家长核对答案用。"
        + "保留段落划分，每段以【第N段】开头；保留人名地名的原文；结尾不要加任何说明或总结。";
      try {
        const r = await callOeqChat([{ role: "system", content: sys }, { role: "user", content: passageText }], 4000);
        passageZh = String(r.content).trim();
        epaperAiPut(db, "passage", paperKey, pHash, passageZh, r.model);
      } catch (err) {
        aiIssues.push(`原文翻译生成失败：${err.message}`);
      }
    }
  }

  const marksTotal = synthesis.reduce((s, q) => s + q.marks, 0) + oeq.reduce((s, q) => s + q.marks, 0);
  return {
    paperKey, school: meta.school, year: meta.year, marksTotal,
    passage: passageText, passageZh,
    synthesis, oeq,
    aiReady: !!(pHash ? passageZh : true) && oeq.every((q) => q.analysis),
    aiIssues,
  };
}

// Returns the full HTML document (string) for a session's mistake report, or
// null if the session doesn't exist or isn't fully reviewed yet.
function epaperBuildReportHTML(db, sessionId) {
  const session = db.prepare("SELECT * FROM epaper_sessions WHERE id = ?").get(sessionId);
  if (!session || session.status !== "reviewed") return null;

  const meta = db.prepare(
    "SELECT school, year FROM epaper_questions WHERE paper_key = ? LIMIT 1"
  ).get(session.paper_key) || { school: "", year: null };

  const items = db.prepare(`
    SELECT i.id itemId, i.seq, i.answer, i.final_correct finalCorrect,
           i.syn_lang_error synLangError, i.syn_meaning_changed synMeaningChanged,
           q.id questionId, q.section, q.question_type questionType, q.paper_seq paperSeq,
           q.paper_key, q.context, q.passage, q.prompt, q.correct_answer correctAnswer,
           q.explanation, q.marks
      FROM epaper_session_items i JOIN epaper_questions q ON q.id = i.question_id
     WHERE i.session_id = ? ORDER BY q.paper_seq`).all(sessionId);

  // Section score summary, in first-seen (paper) order.
  const sectionOrder = [];
  const bySection = new Map();
  for (const it of items) {
    if (!bySection.has(it.section)) { bySection.set(it.section, { earned: 0, total: 0 }); sectionOrder.push(it.section); }
    const s = bySection.get(it.section);
    s.total += it.marks;
    if (it.questionType === "oeq") {
      const pts = db.prepare("SELECT auto_hit autoHit, final_hit finalHit FROM epaper_item_points WHERE item_id = ?").all(it.itemId);
      s.earned += pts.reduce((sum, p) => sum + (p.finalHit !== null ? p.finalHit : p.autoHit), 0);
    } else {
      s.earned += it.finalCorrect ? it.marks : 0;
    }
  }

  // One render block per wrong objective item / per oeq question with a miss,
  // plus the shared reading text (shown once) for sections that have one.
  const blocksBySection = new Map();
  const sharedTextBySection = new Map();
  const sectionText = epaperSectionTextLookup(db);
  for (const it of items) {
    if (EPAPER_SHARED_TEXT_SECTIONS.has(it.section) && !sharedTextBySection.has(it.section)) {
      const own = it.section === "comprehension_oeq" ? it.passage : it.context;
      // 在线做题只抽了同段的一部分题时，带原文的那道可能不在里面 —— 回卷子里找。
      const text = own || sectionText(it.paper_key, it.section,
                                     it.section === "comprehension_oeq" ? "passage" : "context");
      if (text) sharedTextBySection.set(it.section, text);
    }
    let block = null;
    if (it.questionType === "oeq") {
      const pts = db.prepare(`
        SELECT mp.seq, mp.point_kind pointKind, mp.description,
               ip.auto_hit autoHit, ip.final_hit finalHit
          FROM epaper_mark_points mp
          LEFT JOIN epaper_item_points ip ON ip.mark_point_id = mp.id AND ip.item_id = ?
         WHERE mp.question_id = ? ORDER BY mp.seq`).all(it.itemId, it.questionId);
      const missed = pts.filter((p) => (p.finalHit !== null ? p.finalHit : p.autoHit) !== 1);
      if (missed.length) block = { kind: "oeq", item: it, missed };
    } else if (it.finalCorrect === 0) {
      block = { kind: "objective", item: it };
    } else if (it.section === "synthesis" && it.synLangError) {
      // 结构对、只是扣了 1 分（拼写/标点/小语法）。这类也必须出现在错题报告里，
      // 否则总分会比题目明细多出来，家长对不上（2026-10-17）。
      block = { kind: "objective", item: it, partial: it.marks - 1 };
    }
    if (block) {
      if (!blocksBySection.has(it.section)) blocksBySection.set(it.section, []);
      blocksBySection.get(it.section).push(block);
    }
  }

  const scoreEarned = session.score_earned, marksTotal = session.marks_total;
  const pct = marksTotal ? Math.round((scoreEarned / marksTotal) * 1000) / 10 : 0;
  const TARGET_PCT = 90; // family's standing goal (AL1), same for every paper
  // 在线做题（mode='drill'）横跨卷子、按题型筛，纸面卷名说不了这次刷的是什么，
  // 所以标题优先用会话自己记的那行说明。
  const title = String(session.label || "").trim()
    || `${meta.school}${meta.year ? " " + meta.year : ""}`.trim() || "English Paper";
  const wrongCount = [...blocksBySection.values()].reduce((n, arr) => n + arr.length, 0);

  const summaryRows = sectionOrder.map((sec) => {
    const s = bySection.get(sec);
    const secPct = s.total ? Math.round((s.earned / s.total) * 100) : 0;
    return `<tr><td>${epaperEscapeHtml(EPAPER_SECTION_LABELS[sec] || sec)}</td>` +
      `<td class="num">${s.earned}/${s.total}</td><td class="num">${secPct}%</td></tr>`;
  }).join("\n");

  const sectionsHTML = sectionOrder
    .filter((sec) => blocksBySection.has(sec))
    .map((sec) => {
      const sharedText = sharedTextBySection.get(sec);
      const sharedTextHTML = sharedText
        ? `<details class="passage" open><summary>📖 Reading text for this section</summary>` +
          `<div class="passage-body">${epaperEscapeHtml(sharedText).replace(/\n/g, "<br>")}</div></details>`
        : "";
      const blocksHTML = blocksBySection.get(sec).map((b) => {
        const it = b.item;
        const marksLabel = `${it.marks} mark${it.marks === 1 ? "" : "s"}`;
        const contextHTML = (!EPAPER_SHARED_TEXT_SECTIONS.has(sec) && it.context)
          ? `<div class="q-context">${epaperEscapeHtml(it.context)}</div>` : "";
        if (b.kind === "objective") {
          const partial = b.partial != null;
          const { why, tip } = partial
            ? { why: "The rewrite has the right structure — the mark was lost on a slip (spelling, punctuation or a small grammar error).",
                tip: "Reread your own sentence once before moving on: check the spelling of every word and the commas." }
            : epaperItemTip(sec, it.answer, it.correctAnswer);
          const marksText = partial ? `${marksLabel} \u2014 scored ${b.partial}` : marksLabel;
          return `<div class="q">
            <div class="q-num">Question ${it.paperSeq} <span class="marks">(${marksText})</span></div>
            ${contextHTML}
            <div class="q-prompt">${epaperEscapeHtml(it.prompt)}</div>
            <div class="answer-row">
              <div class="your-answer"><span class="label">Your answer:</span> ${epaperEscapeHtml(it.answer) || "<em>(no answer)</em>"}</div>
              <div class="correct-answer"><span class="label">Correct answer:</span> ${epaperEscapeHtml(it.correctAnswer)}</div>
            </div>
            <div class="why">${epaperEscapeHtml(why)}</div>
            ${it.explanation ? `<div class="explain">${epaperEscapeHtml(it.explanation)}</div>` : ""}
            <div class="tip">💡 <strong>How to get better at this:</strong> ${epaperEscapeHtml(tip)}</div>
          </div>`;
        }
        // oeq
        const pointsHTML = b.missed.map((p) => {
          const { why, tip } = epaperPointTip(p.pointKind);
          return `<div class="point">
            <div class="point-model"><strong>What the answer needed:</strong> ${epaperEscapeHtml(p.description)}</div>
            <div class="why">${epaperEscapeHtml(why)}</div>
            <div class="tip">💡 ${epaperEscapeHtml(tip)}</div>
          </div>`;
        }).join("\n");
        return `<div class="q">
          <div class="q-num">Question ${it.paperSeq} <span class="marks">(${marksLabel})</span></div>
          <div class="q-prompt">${epaperEscapeHtml(it.prompt)}</div>
          <div class="your-answer"><span class="label">Your answer:</span> ${epaperEscapeHtml(it.answer) || "<em>(no answer)</em>"}</div>
          <div class="points">${pointsHTML}</div>
        </div>`;
      }).join("\n");
      return `<section>
        <h2>${epaperEscapeHtml(EPAPER_SECTION_LABELS[sec] || sec)}</h2>
        ${sharedTextHTML}
        ${blocksHTML}
      </section>`;
    }).join("\n");

  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>${epaperEscapeHtml(title)} — Mistake Report</title>
<style>
  :root { color-scheme: light; }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 24px 16px 60px; background: #f6f7fb; color: #1f2430;
         font: 16px/1.55 -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; }
  .wrap { max-width: 760px; margin: 0 auto; }
  header.top { background: #fff; border-radius: 16px; padding: 24px; box-shadow: 0 1px 3px rgba(0,0,0,.06); }
  header.top h1 { margin: 0 0 4px; font-size: 22px; }
  header.top .sub { color: #6b7280; font-size: 14px; margin-bottom: 18px; }
  .score-row { display: flex; align-items: baseline; gap: 10px; margin-bottom: 10px; }
  .score-row .big { font-size: 36px; font-weight: 700; color: #2563eb; }
  .score-row .pct { font-size: 18px; color: #6b7280; }
  .bar { position: relative; height: 14px; border-radius: 7px; background: #e5e7eb; overflow: hidden; margin-bottom: 6px; }
  .bar .fill { position: absolute; inset: 0; width: 0; background: linear-gradient(90deg,#60a5fa,#2563eb); border-radius: 7px; }
  .bar .target { position: absolute; top: -3px; bottom: -3px; width: 2px; background: #16a34a; }
  .bar-label { font-size: 12px; color: #6b7280; display: flex; justify-content: space-between; }
  table.summary { width: 100%; border-collapse: collapse; margin-top: 18px; font-size: 14px; }
  table.summary th, table.summary td { text-align: left; padding: 6px 8px; border-bottom: 1px solid #eef0f4; }
  table.summary td.num, table.summary th.num { text-align: right; }
  section { background: #fff; border-radius: 16px; padding: 20px 24px; margin-top: 16px; box-shadow: 0 1px 3px rgba(0,0,0,.06); }
  section h2 { margin: 0 0 12px; font-size: 17px; color: #1e293b; }
  details.passage { background: #f8fafc; border: 1px solid #e5e7eb; border-radius: 10px; padding: 10px 14px; margin-bottom: 16px; }
  details.passage summary { cursor: pointer; font-weight: 600; font-size: 13px; color: #475569; }
  .passage-body { margin-top: 8px; font-size: 14px; color: #334155; white-space: pre-wrap; }
  .q { padding: 14px 0; border-top: 1px solid #eef0f4; }
  section .q:first-of-type { border-top: none; padding-top: 0; }
  .q-num { font-weight: 700; font-size: 14px; color: #1e293b; margin-bottom: 6px; }
  .q-num .marks { font-weight: 400; color: #94a3b8; }
  .q-context { font-size: 14px; color: #64748b; margin-bottom: 6px; }
  .q-prompt { font-size: 15px; margin-bottom: 10px; }
  .answer-row { display: flex; flex-wrap: wrap; gap: 8px 24px; margin-bottom: 10px; font-size: 14px; }
  .your-answer { color: #b91c1c; } .your-answer .label, .correct-answer .label { color: #64748b; font-weight: 600; }
  .correct-answer { color: #15803d; }
  .why { font-size: 14px; color: #334155; margin-bottom: 6px; }
  .explain { font-size: 13px; color: #64748b; background: #f8fafc; border-radius: 8px; padding: 8px 10px; margin-bottom: 8px; }
  .tip { font-size: 14px; background: #fffbeb; border: 1px solid #fde68a; border-radius: 8px; padding: 8px 10px; }
  .points .point { border-top: 1px dashed #e5e7eb; padding-top: 8px; margin-top: 8px; }
  .points .point:first-child { border-top: none; padding-top: 0; margin-top: 0; }
  .point-model { font-size: 14px; margin-bottom: 4px; }
  footer { text-align: center; color: #9ca3af; font-size: 12px; margin-top: 28px; }
  /* 报告是 A4 的（新加坡用 A4）；不写的话 Chrome 无头渲染默认成 Letter。 */
  @page { size: A4; margin: 12mm; }
  .print-btn { position: fixed; right: 20px; bottom: 20px; display: inline-block; border: none;
               border-radius: 999px; background: #2563eb; color: #fff; font-size: 15px;
               font-weight: 600; padding: 12px 20px; cursor: pointer; text-decoration: none;
               text-align: center; box-shadow: 0 4px 14px rgba(37,99,235,.35); }
  /* 「下载错题报告」＝在浏览器里存成 PDF，所以打印时去掉页面底色和浮动按钮，
     只留卡片本身（2026-10-16）。 */
  @media print {
    body { background: #fff; padding: 0; }
    .print-btn { display: none; }
    header.top, section { box-shadow: none; border: 1px solid #e5e7eb; }
    /* 只让**单道题**不被拆到两页。整段（section）不能设 avoid —— 一段 7 道题
       塞不进一页，会被整体推到下一页，结果第一页只剩页眉一片空白（2026-10-17）。 */
    .q { break-inside: avoid; }
    details.passage { break-inside: avoid; }
  }
</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <h1>${epaperEscapeHtml(title)}</h1>
    <div class="sub">Mistake Report · ${wrongCount} question${wrongCount === 1 ? "" : "s"} to review</div>
    <div class="score-row"><span class="big">${scoreEarned}/${marksTotal}</span><span class="pct">${pct}%</span></div>
    <div class="bar"><div class="fill" style="width:${Math.min(100, pct)}%"></div><div class="target" style="left:${TARGET_PCT}%"></div></div>
    <div class="bar-label"><span>0%</span><span>Goal: ${TARGET_PCT}%</span></div>
    <table class="summary">
      <tr><th>Section</th><th class="num">Score</th><th class="num">%</th></tr>
      ${summaryRows}
    </table>
  </header>
  ${sectionsHTML}
  <footer>Great effort finishing the whole paper — every mistake reviewed here is one you're less likely to make next time. 🌟</footer>
</div>
<a class="print-btn dl" href="/api/epaper/sessions/${sessionId}/report.pdf">⬇️ 下载 PDF</a>
<button class="print-btn" style="bottom:76px" onclick="window.print()">🖨 打印</button>
</body>
</html>`;
}

// ---------------------------------------------------------------- http server
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");
  const pathname = url.pathname.replace(/\/+$/, "") || "/";
  const method = req.method;

  // Every JSON response — including every mutation — funnels through here, so
  // this is the one place the audit hook needs to live. /api/verify is excluded
  // by AUDIT_PATHS because its body carries a PIN (see recordAudit above).
  const shouldAudit = AUDIT_METHODS.has(method) && AUDIT_PATHS.test(pathname);

  const sendJSON = (status, obj) => {
    const body = JSON.stringify(obj);
    res.writeHead(status, { "Content-Type": "application/json", "Content-Length": Buffer.byteLength(body) });
    res.end(body);
    if (shouldAudit) recordAudit(req, method, pathname + url.search, status);
  };

  try {
    // --- admin panel --------------------------------------------------
    if (method === "GET" && (pathname === "/" || pathname === "/admin")) {
      const html = fs.readFileSync(ADMIN_HTML_PATH);
      res.writeHead(200, { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" });
      return res.end(html);
    }
    // 词汇测验：勾出来的 90 个词/短语做成选择题
    if (method === "GET" && pathname === "/quiz") {
      const html = fs.readFileSync(path.join(__dirname, "vocab-quiz.html"));
      res.writeHead(200, { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" });
      return res.end(html);
    }
    if (method === "GET" && pathname === "/favicon.ico") {
      return res.writeHead(204).end();
    }

    // --- Pokémon sprites (PNG images served from sprites/) ----------------
    if (method === "GET" && pathname.startsWith("/sprites/")) {
      const file = path.basename(pathname); // guard against ../ traversal
      const full = path.join(SPRITES_DIR, file);
      if (!full.startsWith(SPRITES_DIR) || !/^\d+\.png$/.test(file) || !fs.existsSync(full)) {
        return sendJSON(404, { error: "sprite not found" });
      }
      const data = fs.readFileSync(full);
      res.writeHead(200, { "Content-Type": "image/png", "Cache-Control": "public, max-age=86400" });
      return res.end(data);
    }

    // --- sound effects (WAV served from sounds/) ---------------------------
    if (method === "GET" && pathname.startsWith("/sounds/") && pathname.endsWith(".wav")) {
      const file = path.basename(pathname); // guard against ../ traversal
      const full = path.join(__dirname, "sounds", file);
      if (!full.startsWith(path.join(__dirname, "sounds")) || !fs.existsSync(full)) {
        return sendJSON(404, { error: "sound not found" });
      }
      const data = fs.readFileSync(full);
      res.writeHead(200, { "Content-Type": "audio/wav", "Cache-Control": "public, max-age=86400" });
      return res.end(data);
    }

    // --- health --------------------------------------------------------
    if (method === "GET" && pathname === "/api/health") {
      return sendJSON(200, { ok: true, today: today() });
    }

    // --- verify PIN (admin or kid) -------------------------------------
    if (method === "POST" && pathname === "/api/verify") {
      const body = await readBody(req);
      if (body.pin === ADMIN_PIN) return sendJSON(200, { ok: true, role: "admin" });
      if (body.pin === KID_PIN) return sendJSON(200, { ok: true, role: "kid" });
      return sendJSON(401, { error: "wrong pin" });
    }

    // --- app settings (parent-editable) --------------------------------
    // GET is OPEN: the kid's app needs the dictation set size to show "会挑 N 个"
    // on the idle screen before it starts a session. It exposes nothing sensitive
    // — just the two counts the app already ends up displaying.
    if (method === "GET" && pathname === "/api/settings") {
      const sizes = dictationSizes();
      return sendJSON(200, {
        dictation: sizes,
        // what the admin panel renders its inputs from, so labels/limits/types live
        // in one place (SETTING_DEFS) instead of being duplicated in the HTML
        fields: Object.entries(SETTING_DEFS).map(([key, m]) => ({
          key, label: m.label, type: m.type || "int", hint: m.hint || "",
          min: m.min, max: m.max,
          options: m.type === "level" ? levelChoices() : undefined,
          value: getSetting(key),
        })),
      });
    }
    if (method === "PATCH" && pathname === "/api/settings") {
      if (req.headers["x-admin-pin"] !== ADMIN_PIN) return sendJSON(401, { error: "admin pin required" });
      const body = await readBody(req);
      const updates = body.settings && typeof body.settings === "object" ? body.settings : body;
      const applied = {};
      for (const [key, value] of Object.entries(updates)) {
        if (!SETTING_DEFS[key]) return sendJSON(400, { error: `unknown setting: ${key}` });
        const r = setSetting(key, value);
        if (!r.ok) return sendJSON(400, { error: r.error });
        applied[key] = r.value;
      }
      if (!Object.keys(applied).length) return sendJSON(400, { error: "no settings given" });
      console.log(`[kid-reminder] settings updated: ${JSON.stringify(applied)}`);
      return sendJSON(200, { ok: true, applied, dictation: dictationSizes() });
    }

    // --- tasks list (open; parent-only hidden unless admin) -------------
    if (method === "GET" && pathname === "/api/tasks") {
      const reqDate = url.searchParams.get("date") || "";
      const type = url.searchParams.get("type") || ""; // "todo" | "countdown" | "" (all)
      const date = /^\d{4}-\d{2}-\d{2}$/.test(reqDate) ? reqDate : today();
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const tasks = listTasks(date, type).filter((t) => isAdmin || !t.parentOnly);
      const todo = tasks.filter((t) => !t.countdownEnabled);
      const allDone = todo.length > 0 && todo.every((t) => t.done);
      const stamped = !!db.prepare("SELECT 1 FROM stamps WHERE date = ?").get(date);
      return sendJSON(200, { today: today(), date, type, tasks, allDone, stamped });
    }

    // --- stamps: month list (open) ----------------------------------------
    if (method === "GET" && pathname === "/api/stamps") {
      const month = url.searchParams.get("month") || "";
      const rows = month
        ? db.prepare("SELECT date FROM stamps WHERE date LIKE ? ORDER BY date").all(month + "%")
        : db.prepare("SELECT date FROM stamps ORDER BY date").all();
      return sendJSON(200, { stamps: rows.map((r) => r.date) });
    }

    // --- stats: stamp balance + collection progress (open) ---------------
    if (method === "GET" && pathname === "/api/stats") {
      const earned = db.prepare("SELECT COUNT(*) n FROM stamps").get().n;
      const caught = db.prepare("SELECT dex FROM unlocks ORDER BY dex").all().map((r) => r.dex);
      const available = Math.max(0, earned - caught.length); // each unlock spends one stamp
      const caughtSet = new Set(caught);
      const availability = generationAvailability(caughtSet);
      const generations = GENERATIONS.map((g, i) => ({
        name: g.name,
        start: g.start,
        end: g.end,
        total: g.end - g.start + 1,
        caught: generationDexes(i).filter((dex) => caughtSet.has(dex)).length,
        unlocked: availability[i],
        complete: generationDexes(i).every((dex) => caughtSet.has(dex)),
      }));
      return sendJSON(200, {
        stamps: { earned, spent: caught.length, available },
        collection: {
          total: GENERATIONS.reduce((sum, g) => sum + (g.end - g.start + 1), 0),
          caught: caught.map(pokemonInfo),
          generations,
        },
      });
    }

    // --- spend a stamp to randomly unlock a Pokémon (kid or admin) --------
    if (method === "POST" && pathname === "/api/unlock") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const genIdx = Math.max(0, Math.min(GENERATIONS.length - 1, parseInt(url.searchParams.get("gen") || "0", 10) || 0));
      const caught = new Set(db.prepare("SELECT dex FROM unlocks").all().map((r) => r.dex));
      const availability = generationAvailability(caught);
      if (!availability[genIdx]) return sendJSON(400, { error: "finish the previous generation first!" });
      const pool = generationDexes(genIdx).filter((dex) => !caught.has(dex));
      if (pool.length === 0) return sendJSON(400, { error: "this generation is complete!" });
      const earned = db.prepare("SELECT COUNT(*) n FROM stamps").get().n;
      const available = earned - caught.size;
      if (available <= 0) return sendJSON(400, { error: "no stamps to spend — earn one by finishing all tasks!" });
      // random among the uncaught dexes of this generation
      const dex = pool[Math.floor(Math.random() * pool.length)];
      db.prepare("INSERT INTO unlocks (dex) VALUES (?)").run(dex);
      const genComplete = generationDexes(genIdx).every((d) => caught.has(d) || d === dex);
      const nextGen = genComplete && genIdx + 1 < GENERATIONS.length
        ? { name: GENERATIONS[genIdx + 1].name, available: true }
        : null;
      return sendJSON(201, {
        ok: true,
        pokemon: pokemonInfo(dex),
        generation: GENERATIONS[genIdx].name,
        generationComplete: genComplete,
        nextGeneration: nextGen,
        available: available - 1,
        caught: caught.size + 1,
        total: GENERATIONS.reduce((sum, g) => sum + (g.end - g.start + 1), 0),
      });
    }

    // --- award a stamp (admin only; server verifies all-done) -------------
    if (method === "POST" && pathname === "/api/stamps") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const body = await readBody(req);
      const date = /^\d{4}-\d{2}-\d{2}$/.test(body.date || "") ? body.date : null;
      if (!date) return sendJSON(400, { error: "date (YYYY-MM-DD) is required" });
      const existing = db.prepare("SELECT 1 FROM stamps WHERE date = ?").get(date);
      if (existing) return sendJSON(409, { error: "already stamped" });
      const todo = listTasks(date, "todo").filter((t) => !t.parentOnly);
      const allDone = todo.length > 0 && todo.every((t) => t.done);
      if (!allDone && !body.force) return sendJSON(400, { error: "not all tasks are done on that day" });
      db.prepare("INSERT INTO stamps (date, note) VALUES (?, ?)").run(date, String(body.note || "All tasks done!").slice(0, 200));
      return sendJSON(201, { ok: true, date, allDone });
    }

    // --- revoke a stamp (admin only) --------------------------------------
    const stampMatch = pathname.match(/^\/api\/stamps\/(\d{4}-\d{2}-\d{2})$/);
    if (stampMatch && method === "DELETE") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const info = db.prepare("DELETE FROM stamps WHERE date = ?").run(stampMatch[1]);
      if (!info.changes) return sendJSON(404, { error: "no stamp on that day" });
      return sendJSON(200, { ok: true });
    }

    // --- create task (admin or kid) ------------------------------------
    if (method === "POST" && pathname === "/api/tasks") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const body = await readBody(req);
      const title = (body.title || "").trim();
      if (!title) return sendJSON(400, { error: "title is required" });
      const repeat = ["daily", "weekly", "biweekly", "monthly", "once"].includes(body.repeat)
        ? body.repeat
        : (typeof body.recurring === "boolean" ? (body.recurring ? "daily" : "once") : "once"); // default: once
      const targetDate = /^\d{4}-\d{2}-\d{2}$/.test(body.targetDate || "") ? body.targetDate : null;
      const countdownEnabled = body.countdownEnabled ? 1 : 0;
      const countdownStart = Math.max(1, Math.min(30, Math.round(Number(body.countdownStart) || 7)));
      const parentOnly = !!body.parentOnly;
      if (parentOnly && !isAdmin) return sendJSON(403, { error: "only the parent can create parent-only tasks" });
      const createdBy = isAdmin ? "admin" : "kid";
      const info = db
        .prepare("INSERT INTO tasks (title, emoji, repeat, target_date, countdown_enabled, countdown_start, created_by, parent_only) VALUES (?, ?, ?, ?, ?, ?, ?, ?)")
        .run(title, String(body.emoji || "").slice(0, 8), repeat, targetDate, countdownEnabled, countdownStart, createdBy, parentOnly ? 1 : 0);
      return sendJSON(201, { id: Number(info.lastInsertRowid), createdBy });
    }

    // --- task by id -----------------------------------------------------
    const taskMatch = pathname.match(/^\/api\/tasks\/(\d+)(\/toggle)?$/);
    if (taskMatch) {
      const id = Number(taskMatch[1]);
      const isToggle = !!taskMatch[2];

      // toggle done (kid's app, open; parent-only locked for kid)
      if (method === "POST" && isToggle) {
        const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
        const isKid = req.headers["x-kid-pin"] === KID_PIN;
        if (isKid && !isAdmin) {
          const t = db.prepare("SELECT parent_only FROM tasks WHERE id = ?").get(id);
          if (t && t.parent_only) return sendJSON(403, { error: "parent-only tasks are locked for the kid" });
        }
        const body = await readBody(req);
        const result = toggleTask(id, body.minutes);
        return sendJSON(result.status, result.json);
      }

      // edit (admin any; kid only their own tasks)
      if (method === "PATCH") {
        const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
        const isKid = req.headers["x-kid-pin"] === KID_PIN;
        if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
        const task = db.prepare("SELECT created_by, parent_only FROM tasks WHERE id = ?").get(id);
        if (!task) return sendJSON(404, { error: "task not found" });
        if (isKid) {
          if (task.parent_only) return sendJSON(403, { error: "parent-only tasks are locked for the kid" });
          if (task.created_by !== "kid") return sendJSON(403, { error: "kids can only edit their own tasks" });
        }
        const body = await readBody(req);
        if (body.parentOnly !== undefined && !isAdmin) return sendJSON(403, { error: "only the parent can change parent-only" });
        const sets = [];
        const vals = [];
        if (body.title !== undefined) { sets.push("title = ?"); vals.push(String(body.title).trim()); }
        if (body.emoji !== undefined) { sets.push("emoji = ?"); vals.push(String(body.emoji).slice(0, 8)); }
        if (body.repeat !== undefined) { sets.push("repeat = ?"); vals.push(["daily","weekly","biweekly","monthly","once"].includes(body.repeat) ? body.repeat : "once"); }
        else if (body.recurring !== undefined) { sets.push("repeat = ?"); vals.push(body.recurring ? "daily" : "once"); }
        if (body.active !== undefined) { sets.push("active = ?"); vals.push(body.active ? 1 : 0); }
        if (body.targetDate !== undefined) { sets.push("target_date = ?"); vals.push(/^\d{4}-\d{2}-\d{2}$/.test(body.targetDate || "") ? body.targetDate : null); }
        if (body.countdownEnabled !== undefined) { sets.push("countdown_enabled = ?"); vals.push(body.countdownEnabled ? 1 : 0); }
        if (body.countdownStart !== undefined) { sets.push("countdown_start = ?"); vals.push(Math.max(1, Math.min(30, Math.round(Number(body.countdownStart) || 7)))); }
        if (body.parentOnly !== undefined) { sets.push("parent_only = ?"); vals.push(body.parentOnly ? 1 : 0); }
        if (!sets.length) return sendJSON(400, { error: "nothing to update" });
        vals.push(id);
        const info = db.prepare(`UPDATE tasks SET ${sets.join(", ")} WHERE id = ?`).run(...vals);
        if (!info.changes) return sendJSON(404, { error: "task not found" });
        return sendJSON(200, { ok: true });
      }

      // delete (admin any; kid only their own tasks)
      if (method === "DELETE") {
        const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
        const isKid = req.headers["x-kid-pin"] === KID_PIN;
        if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
        const task = db.prepare("SELECT created_by, parent_only FROM tasks WHERE id = ?").get(id);
        if (!task) return sendJSON(404, { error: "task not found" });
        if (!isAdmin && (task.parent_only || task.created_by !== "kid")) return sendJSON(403, { error: "kids can only delete their own tasks" });
        db.prepare("DELETE FROM tasks WHERE id = ?").run(id);
        return sendJSON(200, { ok: true });
      }
    }

    // --- vocab words (dictation word bank) — admin only ------------------
    if (method === "GET" && pathname === "/api/vocab") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const search = (url.searchParams.get("search") || "").trim();
      const level = url.searchParams.get("level") || "";
      const category = url.searchParams.get("category") || "";
      const language = url.searchParams.get("language") || "";
      const limit = Math.max(1, Math.min(200, parseInt(url.searchParams.get("limit") || "50", 10) || 50));
      const offset = Math.max(0, parseInt(url.searchParams.get("offset") || "0", 10) || 0);

      const where = [];
      const params = [];
      if (search) {
        where.push("(character LIKE ? OR word LIKE ? OR pinyin LIKE ? OR sentence LIKE ? OR topic LIKE ?)");
        const like = `%${search}%`;
        params.push(like, like, like, like, like);
      }
      if (level) { where.push("level = ?"); params.push(level); }
      if (category) { where.push("category = ?"); params.push(category); }
      if (language) { where.push("language = ?"); params.push(language); }
      const whereSql = where.length ? `WHERE ${where.join(" AND ")}` : "";

      const total = db.prepare(`SELECT COUNT(*) n FROM vocab_words ${whereSql}`).get(...params).n;
      // How many of the filtered words the kid has never got right. correct_count
      // is +1 right / -1 wrong floored at 0, so 0 means "never answered correctly"
      // — the parent's only view of dictation progress, since a dictation session
      // itself only records which words came up, not how they're trending.
      const zeroCount = db.prepare(
        `SELECT COUNT(*) n FROM vocab_words ${where.length ? whereSql + " AND" : "WHERE"} correct_count = 0`
      ).get(...params).n;
      const words = db
        .prepare(`SELECT * FROM vocab_words ${whereSql} ORDER BY level, lesson_index, id LIMIT ? OFFSET ?`)
        .all(...params, limit, offset);
      return sendJSON(200, { total, zeroCount, limit, offset, words });
    }

    if (method === "POST" && pathname === "/api/vocab") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const body = await readBody(req);
      const language = body.language === "en" ? "en" : "zh";
      const word = String(body.word || "").trim();
      const sentence = String(body.sentence || "").trim();
      const level = String(body.level || "").trim();
      const correctCount = Number.isFinite(Number(body.correctCount)) ? Math.round(Number(body.correctCount)) : 0;

      if (language === "en") {
        // English dictation words have no character/pinyin/lesson concept — `topic` is
        // the free-text grouping tag instead (e.g. "Silent Letters"), and lesson_index/
        // lesson/category/character/pinyin are all stored blank/zero (NOT NULL columns
        // shared with the zh rows, so they need *some* value, just an unused one).
        const topic = String(body.topic || "").trim();
        if (!word || !sentence || !level) {
          return sendJSON(400, { error: "word, sentence, level are required" });
        }
        try {
          const info = db
            .prepare(
              `INSERT INTO vocab_words (language, level, lesson_index, lesson, category, character, word, pinyin, sentence, topic, correct_count, source)
               VALUES ('en', ?, 0, '', '', '', ?, '', ?, ?, ?, 'manual')`
            )
            .run(level, word, sentence, topic, correctCount);
          return sendJSON(201, { id: Number(info.lastInsertRowid) });
        } catch (err) {
          if (String(err.message).includes("UNIQUE")) return sendJSON(409, { error: "this word already exists for that level" });
          throw err;
        }
      }

      const character = String(body.character || "").trim();
      const pinyin = String(body.pinyin || "").trim();
      const lessonIndex = parseInt(body.lessonIndex, 10);
      const lesson = String(body.lesson || "").trim();
      const category = ["read", "write"].includes(body.category) ? body.category : "write";
      if (!character || !word || !pinyin || !sentence || !level || !lesson || !Number.isInteger(lessonIndex)) {
        return sendJSON(400, { error: "character, word, pinyin, sentence, level, lessonIndex, lesson are required" });
      }
      try {
        const info = db
          .prepare(
            `INSERT INTO vocab_words (language, level, lesson_index, lesson, category, character, word, pinyin, sentence, correct_count, source)
             VALUES ('zh', ?, ?, ?, ?, ?, ?, ?, ?, ?, 'manual')`
          )
          .run(level, lessonIndex, lesson, category, character, word, pinyin, sentence, correctCount);
        return sendJSON(201, { id: Number(info.lastInsertRowid) });
      } catch (err) {
        if (String(err.message).includes("UNIQUE")) return sendJSON(409, { error: "this character+word already exists for that level/lesson/category" });
        throw err;
      }
    }

    const vocabMatch = pathname.match(/^\/api\/vocab\/(\d+)$/);
    if (vocabMatch) {
      const id = Number(vocabMatch[1]);
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });

      if (method === "PATCH") {
        const existing = db.prepare("SELECT language FROM vocab_words WHERE id = ?").get(id);
        if (!existing) return sendJSON(404, { error: "word not found" });
        const body = await readBody(req);
        const sets = [];
        const vals = [];
        const strField = (key, col) => { if (body[key] !== undefined) { sets.push(`${col} = ?`); vals.push(String(body[key]).trim()); } };
        strField("character", "character");
        strField("word", "word");
        strField("pinyin", "pinyin");
        strField("sentence", "sentence");
        strField("level", "level");
        strField("lesson", "lesson");
        strField("topic", "topic");
        if (body.lessonIndex !== undefined) { sets.push("lesson_index = ?"); vals.push(parseInt(body.lessonIndex, 10) || 0); }
        if (body.category !== undefined) {
          // zh keeps the fixed 识读/识写 enum; en has no such enum, any tag is fine.
          if (existing.language === "zh") {
            if (["read", "write"].includes(body.category)) { sets.push("category = ?"); vals.push(body.category); }
          } else {
            sets.push("category = ?"); vals.push(String(body.category).trim());
          }
        }
        if (body.correctCount !== undefined) { sets.push("correct_count = ?"); vals.push(Math.round(Number(body.correctCount)) || 0); }
        if (!sets.length) return sendJSON(400, { error: "nothing to update" });
        vals.push(id);
        try {
          const info = db.prepare(`UPDATE vocab_words SET ${sets.join(", ")} WHERE id = ?`).run(...vals);
          if (!info.changes) return sendJSON(404, { error: "word not found" });
          // text changed -> stale cached audio, regenerate lazily next time it's needed
          if (body.word !== undefined || body.sentence !== undefined) deleteDictationAudio(id);
          return sendJSON(200, { ok: true });
        } catch (err) {
          if (String(err.message).includes("UNIQUE")) return sendJSON(409, { error: "this word already exists for that level/lesson/category" });
          throw err;
        }
      }

      if (method === "DELETE") {
        // a word referenced by past dictation_items (even an old graded session) used to
        // fail here with a raw "FOREIGN KEY constraint failed" 500 — deleting a word the
        // parent explicitly asked to remove is more useful than blocking on stale history
        // that references it, so clear those references first.
        db.prepare("DELETE FROM dictation_items WHERE word_id = ?").run(id);
        const info = db.prepare("DELETE FROM vocab_words WHERE id = ?").run(id);
        if (!info.changes) return sendJSON(404, { error: "word not found" });
        deleteDictationAudio(id);
        return sendJSON(200, { ok: true });
      }
    }

    // --- Word Wise: 孩子每天积累不认识的单词 + 例句 ---
    // Mac app is the kid's entry point; the web tab is the parent's browsing
    // view. Both roles get full CRUD on purpose — a kid who fat-fingers a
    // correction should be able to fix or delete their own entry without
    // waiting for the parent, the same stance tasks take with kid-created ones.
    if (pathname === "/api/wordwise" && (method === "GET" || method === "POST")) {
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isKid && !isAdmin) return sendJSON(401, { error: "kid or admin pin required" });

      if (method === "GET") {
        const search = (url.searchParams.get("search") || "").trim().toLowerCase();
        const where = search ? "WHERE lower(word) LIKE ? OR lower(sentence) LIKE ?" : "";
        const params = search ? [`%${search}%`, `%${search}%`] : [];
        const words = db
          .prepare(`SELECT * FROM word_wise ${where} ORDER BY date(created_at) DESC, id DESC`)
          .all(...params);
        return sendJSON(200, { total: words.length, words });
      }

      const body = await readBody(req);
      const word = String(body.word || "").trim();
      const sentence = String(body.sentence || "").trim();
      if (!word || !sentence) return sendJSON(400, { error: "word and sentence are required" });
      try {
        const info = db
          .prepare("INSERT INTO word_wise (word, sentence, created_by) VALUES (?, ?, ?)")
          .run(word, sentence, isAdmin ? "admin" : "kid");
        const row = db.prepare("SELECT * FROM word_wise WHERE id = ?").get(Number(info.lastInsertRowid));
        return sendJSON(201, row);
      } catch (err) {
        if (String(err.message).includes("UNIQUE")) return sendJSON(409, { error: `"${word}" is already in Word Wise` });
        throw err;
      }
    }

    const wordWiseMatch = pathname.match(/^\/api\/wordwise\/(\d+)$/);
    if (wordWiseMatch) {
      const id = Number(wordWiseMatch[1]);
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isKid && !isAdmin) return sendJSON(401, { error: "kid or admin pin required" });

      if (method === "PATCH") {
        const existing = db.prepare("SELECT id FROM word_wise WHERE id = ?").get(id);
        if (!existing) return sendJSON(404, { error: "entry not found" });
        const body = await readBody(req);
        const sets = [];
        const vals = [];
        if (body.word !== undefined) {
          const word = String(body.word).trim();
          if (!word) return sendJSON(400, { error: "word cannot be empty" });
          sets.push("word = ?");
          vals.push(word);
        }
        if (body.sentence !== undefined) {
          const sentence = String(body.sentence).trim();
          if (!sentence) return sendJSON(400, { error: "sentence cannot be empty" });
          sets.push("sentence = ?");
          vals.push(sentence);
        }
        if (!sets.length) return sendJSON(400, { error: "nothing to update" });
        vals.push(id);
        try {
          const info = db.prepare(`UPDATE word_wise SET ${sets.join(", ")} WHERE id = ?`).run(...vals);
          if (!info.changes) return sendJSON(404, { error: "entry not found" });
          return sendJSON(200, { ok: true });
        } catch (err) {
          if (String(err.message).includes("UNIQUE")) return sendJSON(409, { error: "another entry already has that word" });
          throw err;
        }
      }

      if (method === "DELETE") {
        const info = db.prepare("DELETE FROM word_wise WHERE id = ?").run(id);
        if (!info.changes) return sendJSON(404, { error: "entry not found" });
        return sendJSON(200, { ok: true });
      }
    }

    // --- dictation audio: lazily synthesized + cached, served as static files ---
    if (method === "GET" && pathname.startsWith("/dictation-audio/")) {
      const file = path.basename(pathname);
      const m = file.match(/^(\d+)\.wav$/);
      if (!m) return sendJSON(404, { error: "not found" });
      const wordId = Number(m[1]);
      const word = db.prepare("SELECT word, sentence, language FROM vocab_words WHERE id = ?").get(wordId);
      if (!word) return sendJSON(404, { error: "word not found" });
      let filePath;
      try {
        filePath = await ensureDictationAudio(wordId, word.word, word.sentence, word.language);
      } catch (err) {
        console.error(`[kid-reminder] TTS failed for word ${wordId}: ${err.message}`);
        return sendJSON(502, { error: "TTS service unavailable, try again shortly" });
      }
      const data = fs.readFileSync(filePath);
      res.writeHead(200, { "Content-Type": "audio/wav", "Cache-Control": "public, max-age=31536000" });
      return res.end(data);
    }

    // --- dictation sessions: generate a listening-test set (open; kid app calls this) ---
    if (method === "POST" && pathname === "/api/dictation/sessions") {
      const body = await readBody(req);
      const language = body.language === "en" ? "en" : "zh";

      // Resume an existing in_progress session instead of always starting a new one —
      // the app's dictation view is torn down and rebuilt whenever the kid switches
      // sidebar tabs (or if it gets stuck and they navigate away to recover), which used
      // to silently abandon the in-flight session and spawn a fresh one every time,
      // permanently losing progress. Replaying already-heard words from the top is a
      // minor annoyance; losing the set entirely is not. Scoped to `language` too — a
      // resume must not hand an English session's words back to the Chinese screen (or
      // vice versa) just because it happened to be the most recent in_progress row.
      const existing = db.prepare("SELECT id FROM dictation_sessions WHERE status = 'in_progress' AND language = ? ORDER BY created_at DESC LIMIT 1").get(language);
      if (existing) {
        const items = db.prepare("SELECT seq, word_id AS wordId FROM dictation_items WHERE session_id = ? ORDER BY seq").all(existing.id);
        if (items.length) {
          precacheDictationAudio(items.map((i) => i.wordId));
          return sendJSON(200, { sessionId: existing.id, items, setSize: items.length });
        }
      }

      // Word selection: weakest first (lowest correct_count), lower grade level breaks
      // ties, and RANDOM() as the final tiebreaker so words tied on both don't always
      // come out in the same order. SQLite evaluates ORDER BY expressions once per row
      // before sorting, so RANDOM() here really is one fixed value per row for this
      // query, not re-rolled per comparison. The set size is a parent-editable setting
      // (app_settings, 网页端「听写设置」) rather than a constant, so changing it needs
      // no code change; defaults are 40 Chinese / 20 English.
      const setSize = getSetting(language === "en" ? "dictation.en.size" : "dictation.zh.size");
      // 优先年级 (Chinese only): a family-set level whose words are drawn first —
      // end-of-year revision wants the current year's words, not whatever the
      // oldest unanswered level happens to be. Within the priority level the
      // usual weakest-first rule still applies, and everything else only fills
      // in once that level is exhausted. Empty = the original behaviour.
      const priorityLevel = language === "en" ? "" : getSetting("dictation.zh.priorityLevel");
      // 期末临时规则（Chinese only, both default OFF — 考完关掉即恢复原样）:
      //   writeOnly 只抽识写字 (category='write')，跳过认读字
      //   charCap   同一个字已有 N 个词答对过 —— 这个字剩下的词不删除，只是
      //             在「相同正确数」里排到最后，所以池子永远不会抽空，已经学会
      //             的字也只是暂时让位给更该练的词。
      const writeOnly = language !== "en" && getSetting("dictation.zh.writeOnly");
      const charCap = language === "en" ? 0 : getSetting("dictation.zh.charCap");
      const where = ["language = ?"];
      const params = [language];
      if (writeOnly) where.push("category = 'write'");
      // 正确数最低的永远排最前；降权只发生在正确数相同的时候。
      const orderParts = [];
      if (priorityLevel) { orderParts.push("CASE WHEN level = ? THEN 0 ELSE 1 END"); params.push(priorityLevel); }
      orderParts.push("correct_count ASC");
      if (charCap > 0) {
        orderParts.push(
          `CASE WHEN (SELECT COUNT(*) FROM vocab_words w
                        WHERE w.language = vocab_words.language
                          AND w.character = vocab_words.character
                          AND w.correct_count > 0) >= ? THEN 1 ELSE 0 END`
        );
        params.push(charCap);
      }
      orderParts.push("level ASC", "RANDOM() ASC");
      params.push(setSize);
      const wordIds = db
        .prepare(`SELECT id FROM vocab_words WHERE ${where.join(" AND ")} ORDER BY ${orderParts.join(", ")} LIMIT ?`)
        .all(...params)
        .map((r) => r.id);
      if (wordIds.length === 0) {
        return sendJSON(400, { error: language === "en" ? "英语听写词库还是空的，请先在网页端添加单词" : "vocab bank is empty" });
      }

      // shuffle the overall dictation order
      for (let i = wordIds.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [wordIds[i], wordIds[j]] = [wordIds[j], wordIds[i]]; }

      const info = db.prepare("INSERT INTO dictation_sessions (language) VALUES (?)").run(language);
      const sessionId = Number(info.lastInsertRowid);
      const insertItem = db.prepare("INSERT INTO dictation_items (session_id, word_id, seq) VALUES (?, ?, ?)");
      const items = wordIds.map((wordId, i) => {
        insertItem.run(sessionId, wordId, i + 1);
        return { seq: i + 1, wordId };
      });
      precacheDictationAudio(wordIds);
      return sendJSON(201, { sessionId, items, setSize });
    }

    // --- mark a session finished by the kid; now awaiting parent grading (open) ---
    const completeMatch = pathname.match(/^\/api\/dictation\/sessions\/(\d+)\/complete$/);
    if (completeMatch && method === "POST") {
      const id = Number(completeMatch[1]);
      const session = db.prepare("SELECT status FROM dictation_sessions WHERE id = ?").get(id);
      if (!session) return sendJSON(404, { error: "session not found" });
      db.prepare("UPDATE dictation_sessions SET status = 'pending_grading', completed_at = datetime('now') WHERE id = ?").run(id);
      // Grading is text-only (admin.html shows word/answer pairs, no audio replay), so
      // the cached TTS clips for this set have no further use once the kid is done
      // hearing them — clear them now rather than letting the cache grow unbounded.
      // The same word_id gets re-synthesized next time it's picked (likely soon, since
      // selection is weakest-first), which is the accepted tradeoff for not keeping a
      // long-lived cache that also goes stale in the client whenever a word is edited.
      const wordIds = db.prepare("SELECT word_id FROM dictation_items WHERE session_id = ?").all(id).map((r) => r.word_id);
      for (const wordId of wordIds) deleteDictationAudio(wordId);
      return sendJSON(200, { ok: true });
    }

    // --- list sessions: all history by default, or filter by ?status= (admin, or the
    // kid app viewing its own graded results — see DictationHistoryView) ---
    if (method === "GET" && pathname === "/api/dictation/sessions") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const status = url.searchParams.get("status") || "";
      const language = url.searchParams.get("language") || "";
      const where = [];
      const args = [];
      if (status) { where.push("s.status = ?"); args.push(status); }
      if (language) { where.push("s.language = ?"); args.push(language); }
      const whereSql = where.length ? `WHERE ${where.join(" AND ")}` : "";
      const rows = db
        .prepare(
          `SELECT s.id, s.status, s.language, s.created_at, s.completed_at, s.graded_at,
                  COUNT(i.id) itemCount,
                  SUM(CASE WHEN i.result = 'correct' THEN 1 ELSE 0 END) correctCount,
                  SUM(CASE WHEN i.result = 'incorrect' THEN 1 ELSE 0 END) incorrectCount
           FROM dictation_sessions s LEFT JOIN dictation_items i ON i.session_id = s.id
           ${whereSql} GROUP BY s.id ORDER BY s.created_at DESC`
        )
        .all(...args);
      return sendJSON(200, { sessions: rows });
    }

    // --- session detail: ordered items joined to their word (admin grading, or the kid
    // app viewing its own graded results — see DictationHistoryView) ---
    const sessDetailMatch = pathname.match(/^\/api\/dictation\/sessions\/(\d+)$/);
    if (sessDetailMatch && method === "GET") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const id = Number(sessDetailMatch[1]);
      const session = db.prepare("SELECT * FROM dictation_sessions WHERE id = ?").get(id);
      if (!session) return sendJSON(404, { error: "session not found" });
      const items = db
        .prepare(
          `SELECT i.id, i.seq, i.result, w.id word_id, w.character, w.word, w.pinyin, w.sentence, w.level, w.lesson
           FROM dictation_items i JOIN vocab_words w ON w.id = i.word_id
           WHERE i.session_id = ? ORDER BY i.seq`
        )
        .all(id);
      return sendJSON(200, { session, items });
    }

    // --- delete a session (any status — e.g. an abandoned "in_progress" one the kid
    // never finished, or just old history the parent wants to tidy up) (admin only) ---
    if (sessDetailMatch && method === "DELETE") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const id = Number(sessDetailMatch[1]);
      // ON DELETE CASCADE in the schema isn't automatic — node:sqlite's
      // DatabaseSync actually enforces foreign_keys by default (confirmed:
      // `PRAGMA foreign_keys` reports 1, contrary to what an earlier version of
      // this comment claimed), which makes deleting children first mandatory,
      // not just tidy: deleting dictation_sessions first would throw.
      db.prepare("DELETE FROM dictation_items WHERE session_id = ?").run(id);
      const info = db.prepare("DELETE FROM dictation_sessions WHERE id = ?").run(id);
      if (!info.changes) return sendJSON(404, { error: "session not found" });
      return sendJSON(200, { ok: true });
    }

    // --- submit grading: per-item correct/incorrect, updates correct_count (admin only) ---
    const gradeMatch = pathname.match(/^\/api\/dictation\/sessions\/(\d+)\/grade$/);
    if (gradeMatch && method === "POST") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const id = Number(gradeMatch[1]);
      const session = db.prepare("SELECT id FROM dictation_sessions WHERE id = ?").get(id);
      if (!session) return sendJSON(404, { error: "session not found" });
      const body = await readBody(req);
      const results = Array.isArray(body.results) ? body.results : [];
      if (!results.length) return sendJSON(400, { error: "results array is required" });

      const getItem = db.prepare("SELECT id, word_id FROM dictation_items WHERE id = ? AND session_id = ?");
      const setResult = db.prepare("UPDATE dictation_items SET result = ? WHERE id = ?");
      const bumpCorrect = db.prepare("UPDATE vocab_words SET correct_count = MAX(0, correct_count + 1) WHERE id = ?");
      const bumpWrong = db.prepare("UPDATE vocab_words SET correct_count = MAX(0, correct_count - 1) WHERE id = ?");

      db.exec("BEGIN");
      try {
        for (const r of results) {
          if (!["correct", "incorrect"].includes(r.result)) continue;
          const item = getItem.get(r.itemId, id);
          if (!item) continue;
          setResult.run(r.result, item.id);
          (r.result === "correct" ? bumpCorrect : bumpWrong).run(item.word_id);
        }
        db.prepare("UPDATE dictation_sessions SET status = 'graded', graded_at = datetime('now') WHERE id = ?").run(id);
        db.exec("COMMIT");
      } catch (err) {
        db.exec("ROLLBACK");
        throw err;
      }
      return sendJSON(200, { ok: true });
    }

    // --- 自定义听写表: freeform lists the parent or kid types in themselves (not drawn
    // from vocab_words). No grading, no session state — the app just fetches the list
    // and plays through it, any number of times. Full CRUD is open to both admin and
    // kid pins (unlike vocab/English banks) — this is explicitly self-managed content. ---
    if (method === "GET" && pathname === "/api/dictation-lists") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const lists = db
        .prepare(
          `SELECT l.id, l.name, l.created_by, l.created_at, COUNT(i.id) itemCount
           FROM dictation_lists l LEFT JOIN dictation_list_items i ON i.list_id = l.id
           GROUP BY l.id ORDER BY l.created_at DESC`
        )
        .all();
      return sendJSON(200, { lists });
    }

    if (method === "POST" && pathname === "/api/dictation-lists") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const body = await readBody(req);
      const name = String(body.name || "").trim();
      if (!name) return sendJSON(400, { error: "name is required" });
      const info = db
        .prepare("INSERT INTO dictation_lists (name, created_by) VALUES (?, ?)")
        .run(name, isAdmin ? "admin" : "kid");
      return sendJSON(201, { id: Number(info.lastInsertRowid) });
    }

    const listMatch = pathname.match(/^\/api\/dictation-lists\/(\d+)$/);
    if (listMatch) {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const id = Number(listMatch[1]);

      if (method === "GET") {
        const list = db.prepare("SELECT id, name, created_by, created_at FROM dictation_lists WHERE id = ?").get(id);
        if (!list) return sendJSON(404, { error: "list not found" });
        const items = db.prepare("SELECT id, seq, text FROM dictation_list_items WHERE list_id = ? ORDER BY seq").all(id);
        precacheCustomDictationAudio(items);
        return sendJSON(200, { list, items });
      }

      if (method === "PATCH") {
        const body = await readBody(req);
        const name = String(body.name || "").trim();
        if (!name) return sendJSON(400, { error: "name is required" });
        const info = db.prepare("UPDATE dictation_lists SET name = ? WHERE id = ?").run(name, id);
        if (!info.changes) return sendJSON(404, { error: "list not found" });
        return sendJSON(200, { ok: true });
      }

      if (method === "DELETE") {
        const itemIds = db.prepare("SELECT id FROM dictation_list_items WHERE list_id = ?").all(id).map((r) => r.id);
        db.prepare("DELETE FROM dictation_list_items WHERE list_id = ?").run(id);
        const info = db.prepare("DELETE FROM dictation_lists WHERE id = ?").run(id);
        if (!info.changes) return sendJSON(404, { error: "list not found" });
        for (const itemId of itemIds) deleteCustomDictationAudio(itemId);
        return sendJSON(200, { ok: true });
      }
    }

    const listItemsMatch = pathname.match(/^\/api\/dictation-lists\/(\d+)\/items$/);
    if (listItemsMatch && method === "POST") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const listId = Number(listItemsMatch[1]);
      const list = db.prepare("SELECT id FROM dictation_lists WHERE id = ?").get(listId);
      if (!list) return sendJSON(404, { error: "list not found" });
      const body = await readBody(req);
      const text = String(body.text || "").trim();
      if (!text) return sendJSON(400, { error: "text is required" });
      const nextSeq = (db.prepare("SELECT COALESCE(MAX(seq), 0) n FROM dictation_list_items WHERE list_id = ?").get(listId)).n + 1;
      const info = db
        .prepare("INSERT INTO dictation_list_items (list_id, seq, text) VALUES (?, ?, ?)")
        .run(listId, nextSeq, text);
      return sendJSON(201, { id: Number(info.lastInsertRowid) });
    }

    const listItemMatch = pathname.match(/^\/api\/dictation-lists\/(\d+)\/items\/(\d+)$/);
    if (listItemMatch) {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const listId = Number(listItemMatch[1]);
      const itemId = Number(listItemMatch[2]);

      if (method === "PATCH") {
        const body = await readBody(req);
        if (body.text === undefined) return sendJSON(400, { error: "nothing to update" });
        const text = String(body.text).trim();
        if (!text) return sendJSON(400, { error: "text is required" });
        const info = db.prepare("UPDATE dictation_list_items SET text = ? WHERE id = ? AND list_id = ?").run(text, itemId, listId);
        if (!info.changes) return sendJSON(404, { error: "item not found" });
        deleteCustomDictationAudio(itemId); // text changed -> stale cache, regenerate lazily
        return sendJSON(200, { ok: true });
      }

      if (method === "DELETE") {
        const info = db.prepare("DELETE FROM dictation_list_items WHERE id = ? AND list_id = ?").run(itemId, listId);
        if (!info.changes) return sendJSON(404, { error: "item not found" });
        deleteCustomDictationAudio(itemId);
        return sendJSON(200, { ok: true });
      }
    }

    // --- custom-list audio: same lazy-generate-and-cache pattern as /dictation-audio/ ---
    if (method === "GET" && pathname.startsWith("/custom-dictation-audio/")) {
      const file = path.basename(pathname);
      const m = file.match(/^(\d+)\.wav$/);
      if (!m) return sendJSON(404, { error: "not found" });
      const itemId = Number(m[1]);
      const item = db.prepare("SELECT text FROM dictation_list_items WHERE id = ?").get(itemId);
      if (!item) return sendJSON(404, { error: "item not found" });
      let filePath;
      try {
        filePath = await ensureCustomDictationAudio(itemId, item.text);
      } catch (err) {
        console.error(`[kid-reminder] custom dictation TTS failed for item ${itemId}: ${err.message}`);
        return sendJSON(502, { error: "TTS service unavailable, try again shortly" });
      }
      const data = fs.readFileSync(filePath);
      res.writeHead(200, { "Content-Type": "audio/wav", "Cache-Control": "public, max-age=31536000" });
      return res.end(data);
    }

    // --- English wrong-answer practice: question bank CRUD -----------------
    if (method === "GET" && pathname === "/api/english/questions") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const search = (url.searchParams.get("search") || "").trim();
      const type = url.searchParams.get("type") || "";
      const topic = url.searchParams.get("topic") || "";
      const limit = Math.max(1, Math.min(200, parseInt(url.searchParams.get("limit") || "50", 10) || 50));
      const offset = Math.max(0, parseInt(url.searchParams.get("offset") || "0", 10) || 0);

      const where = [];
      const params = [];
      if (search) {
        where.push("(prompt LIKE ? OR correct_answer LIKE ? OR explanation LIKE ? OR topic LIKE ?)");
        const like = `%${search}%`;
        params.push(like, like, like, like);
      }
      if (type) { where.push("type = ?"); params.push(type); }
      if (topic) { where.push("topic = ?"); params.push(topic); }
      const whereSql = where.length ? `WHERE ${where.join(" AND ")}` : "";

      const total = db.prepare(`SELECT COUNT(*) n FROM english_questions ${whereSql}`).get(...params).n;
      // Same idea as /api/vocab's zeroCount: correct_count is +1 right / -1 wrong
      // floored at 0, so 0 means the kid has never answered this one correctly —
      // the parent's only progress signal here, since the practice list itself
      // shows questions, not how they're trending. Scoped to the CURRENT filters
      // so picking a type narrows the number too.
      const zeroCount = db.prepare(
        `SELECT COUNT(*) n FROM english_questions ${where.length ? whereSql + " AND" : "WHERE"} correct_count = 0`
      ).get(...params).n;
      const rows = db
        .prepare(`SELECT * FROM english_questions ${whereSql} ORDER BY id DESC LIMIT ? OFFSET ?`)
        .all(...params, limit, offset);
      const questions = rows.map((r) => ({ ...r, options: r.options ? JSON.parse(r.options) : null }));
      return sendJSON(200, { total, zeroCount, limit, offset, questions });
    }

    // create (admin or kid — the macOS app's "add a mistake" form uses this too)
    if (method === "POST" && pathname === "/api/english/questions") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const body = await readBody(req);
      const type = ["fill_blank", "mcq", "sentence_transform"].includes(body.type) ? body.type : null;
      const prompt = String(body.prompt || "").trim();
      let correctAnswer = String(body.correctAnswer || "").trim();
      if (!type || !prompt || !correctAnswer) {
        return sendJSON(400, { error: "type, prompt, correctAnswer are required" });
      }
      let options = null;
      if (type === "mcq") {
        if (!Array.isArray(body.options) || body.options.length < 2) {
          return sendJSON(400, { error: "mcq questions need an options array (2+ choices)" });
        }
        options = JSON.stringify(body.options.map((o) => String(o).trim()));
        // Refuse a key that matches no option (see coerceMcqAnswer): the parent
        // often types the letter, which used to be stored verbatim.
        const coerced = coerceMcqAnswer(JSON.parse(options), correctAnswer);
        if (coerced === null) {
          return sendJSON(400, { error: `correctAnswer ${JSON.stringify(correctAnswer)} is not one of the options — use the option text (or its letter)` });
        }
        correctAnswer = coerced;
      }
      const topic = String(body.topic || "").trim();
      const explanation = String(body.explanation || "").trim();
      const needsAudio = type === "fill_blank" && !!body.needsAudio;
      const info = db
        .prepare(
          `INSERT INTO english_questions (type, topic, prompt, options, correct_answer, explanation, needs_audio, source)
           VALUES (?, ?, ?, ?, ?, ?, ?, 'manual')`
        )
        .run(type, topic, prompt, options, correctAnswer, explanation, needsAudio ? 1 : 0);
      return sendJSON(201, { id: Number(info.lastInsertRowid) });
    }

    const engQMatch = pathname.match(/^\/api\/english\/questions\/(\d+)$/);
    if (engQMatch) {
      const id = Number(engQMatch[1]);
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });

      if (method === "PATCH") {
        const body = await readBody(req);
        const sets = [];
        const vals = [];
        // An MCQ's key must stay an option text (see coerceMcqAnswer). Options and
        // the answer can be edited separately, so validate the values the row will
        // END UP with, not just the fields this request happens to carry.
        const cur = db.prepare("SELECT type, options, correct_answer FROM english_questions WHERE id = ?").get(id);
        if (!cur) return sendJSON(404, { error: "question not found" });
        const effType = (body.type !== undefined && ["fill_blank", "mcq", "sentence_transform"].includes(body.type))
          ? body.type : cur.type;
        const effOptions = body.options !== undefined
          ? (Array.isArray(body.options) ? JSON.stringify(body.options.map((o) => String(o).trim())) : null)
          : cur.options;
        let coercedAnswer = null;
        if (effType === "mcq") {
          let parsed = null;
          try { parsed = JSON.parse(effOptions || "null"); } catch { parsed = null; }
          coercedAnswer = coerceMcqAnswer(parsed, body.correctAnswer !== undefined ? body.correctAnswer : cur.correct_answer);
          if (coercedAnswer === null) {
            return sendJSON(400, { error: "correctAnswer is not one of the options — use the option text (or its letter)" });
          }
        }
        if (body.type !== undefined && ["fill_blank", "mcq", "sentence_transform"].includes(body.type)) {
          sets.push("type = ?"); vals.push(body.type);
        }
        const strField = (key, col) => { if (body[key] !== undefined) { sets.push(`${col} = ?`); vals.push(String(body[key]).trim()); } };
        strField("topic", "topic");
        strField("prompt", "prompt");
        if (body.correctAnswer !== undefined) {
          sets.push("correct_answer = ?");
          vals.push(effType === "mcq" ? coercedAnswer : String(body.correctAnswer).trim());
        }
        strField("explanation", "explanation");
        if (body.options !== undefined) { sets.push("options = ?"); vals.push(Array.isArray(body.options) ? JSON.stringify(body.options.map((o) => String(o).trim())) : null); }
        if (body.needsAudio !== undefined) { sets.push("needs_audio = ?"); vals.push(body.needsAudio ? 1 : 0); }
        if (body.correctCount !== undefined) { sets.push("correct_count = ?"); vals.push(Math.round(Number(body.correctCount)) || 0); }
        if (!sets.length) return sendJSON(400, { error: "nothing to update" });
        vals.push(id);
        const info = db.prepare(`UPDATE english_questions SET ${sets.join(", ")} WHERE id = ?`).run(...vals);
        if (!info.changes) return sendJSON(404, { error: "question not found" });
        // text changed -> stale cached audio, regenerate lazily next time it's needed
        if (body.prompt !== undefined || body.correctAnswer !== undefined) deleteEnglishAudio(id);
        return sendJSON(200, { ok: true });
      }

      if (method === "DELETE") {
        // same reasoning as the vocab_words delete: don't let old quiz history block
        // deleting a question the parent explicitly asked to remove.
        db.prepare("DELETE FROM english_quiz_items WHERE question_id = ?").run(id);
        const info = db.prepare("DELETE FROM english_questions WHERE id = ?").run(id);
        if (!info.changes) return sendJSON(404, { error: "question not found" });
        deleteEnglishAudio(id);
        return sendJSON(200, { ok: true });
      }
    }

    // --- English audio: lazily synthesized + cached "sentence with blank filled in" ---
    if (method === "GET" && pathname.startsWith("/english-audio/")) {
      const file = path.basename(pathname);
      const m = file.match(/^(\d+)\.wav$/);
      if (!m) return sendJSON(404, { error: "not found" });
      const questionId = Number(m[1]);
      const q = db.prepare("SELECT prompt, correct_answer FROM english_questions WHERE id = ?").get(questionId);
      if (!q) return sendJSON(404, { error: "question not found" });
      let filePath;
      try {
        filePath = await ensureEnglishAudio(questionId, q.prompt, q.correct_answer);
      } catch (err) {
        console.error(`[kid-reminder] English TTS failed for question ${questionId}: ${err.message}`);
        return sendJSON(502, { error: "TTS service unavailable, try again shortly" });
      }
      const data = fs.readFileSync(filePath);
      res.writeHead(200, { "Content-Type": "audio/wav", "Cache-Control": "public, max-age=31536000" });
      return res.end(data);
    }

    // --- English practice sessions: weakest-first, self-graded (open; kid app calls these) ---
    if (method === "POST" && pathname === "/api/english/sessions") {
      const pool = db.prepare(`SELECT id FROM english_questions ORDER BY correct_count ASC LIMIT 60`).all();
      if (pool.length === 0) return sendJSON(400, { error: "question bank is empty" });
      const ids = pool.map((r) => r.id);
      for (let i = ids.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [ids[i], ids[j]] = [ids[j], ids[i]]; }
      const chosen = ids.slice(0, Math.min(10, ids.length));

      const info = db.prepare("INSERT INTO english_quiz_sessions DEFAULT VALUES").run();
      const sessionId = Number(info.lastInsertRowid);
      const insertItem = db.prepare("INSERT INTO english_quiz_items (session_id, question_id, seq) VALUES (?, ?, ?)");
      const getQ = db.prepare("SELECT id, type, topic, prompt, options, needs_audio FROM english_questions WHERE id = ?");
      const items = chosen.map((qid, i) => {
        const info2 = insertItem.run(sessionId, qid, i + 1);
        const q = getQ.get(qid);
        return {
          itemId: Number(info2.lastInsertRowid),
          seq: i + 1,
          questionId: q.id,
          type: q.type,
          topic: q.topic,
          prompt: q.prompt,
          options: q.options ? JSON.parse(q.options) : null,
          needsAudio: !!q.needs_audio,
        };
      });
      return sendJSON(201, { sessionId, items });
    }

    const engSubmitMatch = pathname.match(/^\/api\/english\/sessions\/(\d+)\/items\/(\d+)\/submit$/);
    if (engSubmitMatch && method === "POST") {
      const sessionId = Number(engSubmitMatch[1]);
      const itemId = Number(engSubmitMatch[2]);
      const item = db
        .prepare(
          `SELECT i.id, i.result, i.question_id, q.correct_answer, q.explanation, q.options
           FROM english_quiz_items i JOIN english_questions q ON q.id = i.question_id
           WHERE i.id = ? AND i.session_id = ?`
        )
        .get(itemId, sessionId);
      if (!item) return sendJSON(404, { error: "item not found" });
      const body = await readBody(req);
      const answer = String(body.answer || "");
      if (item.result === null) {
        const alts = item.correct_answer.split("/").map((a) => normalizeEnglishAnswer(a));
        let isCorrect = alts.includes(normalizeEnglishAnswer(answer));
        if (!isCorrect && item.options) {
          // Last-ditch guard for an MCQ whose key is a bare option letter (nine
          // such rows existed until 2026-10-13). Grading compares the option TEXT
          // the kid tapped, so a letter key can never match anything — mapping it
          // through the options can only turn a wrong into a right, never the
          // reverse, because it is the same answer the tap already represented.
          let parsed = null;
          try { parsed = JSON.parse(item.options); } catch { parsed = null; }
          const coerced = coerceMcqAnswer(parsed, item.correct_answer);
          if (coerced) {
            isCorrect = coerced.split("/").map((a) => normalizeEnglishAnswer(a)).includes(normalizeEnglishAnswer(answer));
          }
        }
        const result = isCorrect ? "correct" : "incorrect";
        db.prepare("UPDATE english_quiz_items SET answer = ?, result = ? WHERE id = ?").run(answer, result, itemId);
        db.prepare(
          `UPDATE english_questions SET correct_count = MAX(0, correct_count + ?) WHERE id = ?`
        ).run(isCorrect ? 1 : -1, item.question_id);
        item.result = result; // reflect below
      }
      return sendJSON(200, {
        correct: item.result === "correct",
        correctAnswer: item.correct_answer,
        explanation: item.explanation,
      });
    }

    // self-override: for sentence-transform items where auto-grading may be too strict —
    // the kid/parent can flip the verdict once after seeing the correct answer.
    const engOverrideMatch = pathname.match(/^\/api\/english\/sessions\/(\d+)\/items\/(\d+)\/override$/);
    if (engOverrideMatch && method === "POST") {
      const sessionId = Number(engOverrideMatch[1]);
      const itemId = Number(engOverrideMatch[2]);
      const item = db
        .prepare("SELECT id, result, overridden, question_id FROM english_quiz_items WHERE id = ? AND session_id = ?")
        .get(itemId, sessionId);
      if (!item) return sendJSON(404, { error: "item not found" });
      if (item.result === null) return sendJSON(400, { error: "item hasn't been answered yet" });
      if (item.overridden) return sendJSON(409, { error: "already overridden once" });
      const body = await readBody(req);
      const newResult = body.correct ? "correct" : "incorrect";
      if (newResult !== item.result) {
        // reverse the original delta, then apply the new one (net ±2)
        const delta = newResult === "correct" ? 2 : -2;
        db.prepare("UPDATE english_questions SET correct_count = MAX(0, correct_count + ?) WHERE id = ?").run(delta, item.question_id);
      }
      db.prepare("UPDATE english_quiz_items SET result = ?, overridden = 1 WHERE id = ?").run(newResult, itemId);
      return sendJSON(200, { ok: true });
    }

    const engCompleteMatch = pathname.match(/^\/api\/english\/sessions\/(\d+)\/complete$/);
    if (engCompleteMatch && method === "POST") {
      const id = Number(engCompleteMatch[1]);
      const info = db.prepare("UPDATE english_quiz_sessions SET status = 'completed', completed_at = datetime('now') WHERE id = ?").run(id);
      if (!info.changes) return sendJSON(404, { error: "session not found" });
      return sendJSON(200, { ok: true });
    }

    // --- list practice-set history: all by default, or filter by ?status= (admin only) ---
    if (method === "GET" && pathname === "/api/english/sessions") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const status = url.searchParams.get("status") || "";
      const where = status ? "WHERE status = ?" : "";
      const rows = db
        .prepare(
          `SELECT s.id, s.status, s.created_at, s.completed_at,
                  COUNT(i.id) itemCount,
                  SUM(CASE WHEN i.result = 'correct' THEN 1 ELSE 0 END) correctCount,
                  SUM(CASE WHEN i.result = 'incorrect' THEN 1 ELSE 0 END) incorrectCount
           FROM english_quiz_sessions s LEFT JOIN english_quiz_items i ON i.session_id = s.id
           ${where} GROUP BY s.id ORDER BY s.created_at DESC`
        )
        .all(...(status ? [status] : []));
      return sendJSON(200, { sessions: rows });
    }

    // --- practice-set detail: ordered items joined to their question (admin only) ---
    const engSessDetailMatch = pathname.match(/^\/api\/english\/sessions\/(\d+)$/);
    if (engSessDetailMatch && method === "GET") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const id = Number(engSessDetailMatch[1]);
      const session = db.prepare("SELECT * FROM english_quiz_sessions WHERE id = ?").get(id);
      if (!session) return sendJSON(404, { error: "session not found" });
      const items = db
        .prepare(
          `SELECT i.id, i.seq, i.answer, i.result, i.overridden,
                  q.id question_id, q.type, q.topic, q.prompt, q.options, q.correct_answer, q.explanation
           FROM english_quiz_items i JOIN english_questions q ON q.id = i.question_id
           WHERE i.session_id = ? ORDER BY i.seq`
        )
        .all(id)
        .map((r) => ({ ...r, options: r.options ? JSON.parse(r.options) : null }));
      return sendJSON(200, { session, items });
    }

    // --- delete a practice-set record (any status — abandoned in_progress ones the kid
    // never finished, or just old history the parent wants to tidy up) (admin only) ---
    if (engSessDetailMatch && method === "DELETE") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const id = Number(engSessDetailMatch[1]);
      db.prepare("DELETE FROM english_quiz_items WHERE session_id = ?").run(id);
      const info = db.prepare("DELETE FROM english_quiz_sessions WHERE id = ?").run(id);
      if (!info.changes) return sendJSON(404, { error: "session not found" });
      return sendJSON(200, { ok: true });
    }

    // ============================ 科学 (PSLE Science open-ended) ==============
    // Grading is per MARK POINT, not per question, and every answer is confirmed
    // by a parent — the keyword verdict only pre-fills the review.

    // --- question images (open; same three-layer traversal guard as /sprites/) ---
    if (method === "GET" && pathname.startsWith("/science-images/")) {
      const file = path.basename(pathname);
      const full = path.join(SCIENCE_IMAGES_DIR, file);
      if (!full.startsWith(SCIENCE_IMAGES_DIR) || !/^[\w.-]+\.png$/.test(file) || !fs.existsSync(full)) {
        return sendJSON(404, { error: "image not found" });
      }
      const data = fs.readFileSync(full);
      res.writeHead(200, { "Content-Type": "image/png", "Cache-Control": "public, max-age=86400" });
      return res.end(data);
    }

    // --- browse the bank (admin only) ---------------------------------------
    // ?mistakeBank=1 narrows to the 错题本 for the admin's mistake-bank
    // management view (list + a per-question "移出错题本" action via PATCH below).
    if (method === "GET" && pathname === "/api/science/questions") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const paperKey = url.searchParams.get("paperKey") || "";
      const mistakeOnly = url.searchParams.get("mistakeBank") === "1";
      const theme = url.searchParams.get("theme") || "";
      // A full-paper preview returns all of that paper's non-drawing questions in
      // exam order; otherwise paginate like before (legacy browse).
      const limit = Math.min(200, Math.max(1, parseInt(url.searchParams.get("limit") || (paperKey ? "100" : "50"), 10)));
      const offset = Math.max(0, parseInt(url.searchParams.get("offset") || "0", 10) || 0);
      const clauses = [], args = [];
      if (paperKey) { clauses.push("paper_key = ?"); args.push(paperKey); }
      if (theme) { clauses.push("theme = ?"); args.push(theme); }
      if (mistakeOnly) clauses.push("in_mistake_bank = 1");
      const where = clauses.length ? `WHERE ${clauses.join(" AND ")}` : "";
      const total = db.prepare(`SELECT COUNT(*) n FROM science_questions ${where}`).get(...args).n;
      const order = paperKey ? "ORDER BY paper_seq ASC" : "ORDER BY question_no, part";
      const rows = db.prepare(
        `SELECT * FROM science_questions ${where} ${order} LIMIT ? OFFSET ?`
      ).all(...args, limit, offset);
      const questions = rows.map((q) => {
        let points = null;
        if (q.answer_mode !== "drawing") {
          points = db.prepare(`
            SELECT id AS markPointId, seq, point_kind AS pointKind, description,
                   keywords, any_of AS anyOf, need_n AS needN
              FROM science_mark_points WHERE question_id = ? ORDER BY seq`).all(q.id);
        }
        return { ...q, points };
      });
      return sendJSON(200, { total, limit, offset, questions });
    }

    // --- clear (or set) a question's 错题本 membership (admin only) -----------
    // Membership is sticky by design — a review only ever sets it to 1 (see the
    // /review handler below); this is the one path that clears it, so a question
    // never leaves 错题本 except by a parent's explicit decision.
    const sciQuestionMatch = pathname.match(/^\/api\/science\/questions\/(\d+)$/);
    if (sciQuestionMatch && method === "PATCH") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const body = await readBody(req);
      if (typeof body.inMistakeBank !== "boolean") {
        return sendJSON(400, { error: "inMistakeBank (boolean) is required" });
      }
      const info = db.prepare("UPDATE science_questions SET in_mistake_bank = ? WHERE id = ?")
        .run(body.inMistakeBank ? 1 : 0, Number(sciQuestionMatch[1]));
      if (!info.changes) return sendJSON(404, { error: "question not found" });
      return sendJSON(200, { ok: true });
    }

    // --- list papers for the browse screen (open; the kid app calls this) -----
    if (method === "GET" && pathname === "/api/science/papers") {
      // Only non-drawing parts are counted — those are the ones the kid can
      // actually earn marks on on a screen.
      const papers = db.prepare(`
        SELECT paper_key AS paperKey, school, year,
               COUNT(*) AS questionCount, SUM(marks) AS marksTotal
          FROM science_questions
         WHERE answer_mode != 'drawing' AND paper_key != ''
         GROUP BY paper_key ORDER BY year DESC, school ASC`).all();
      const mistakeCount = db.prepare(
        "SELECT COUNT(*) n FROM science_questions WHERE in_mistake_bank = 1 AND answer_mode != 'drawing'"
      ).get().n;
      return sendJSON(200, { papers, mistakeCount });
    }

    // --- start a practice set (open; the kid app calls this) ------------------
    // Three modes:
    //   ?paper=<paper_key>  一张完整卷子，按卷子本身的题号顺序
    //   ?mode=mistakes      错题本，随机顺序
    //   (neither)           legacy weakest-first pool — kept for admin/testing,
    //                       the app UI no longer offers this path
    //
    // Resumes an existing in_progress session that matches the requested source
    // first (paper mode: same paper_key; mistakes mode: any in-progress mistakes
    // session) instead of always creating a new one — same fix as epaper's
    // 2026-09-10 resume change, for the identical create-always/strand-forever
    // failure mode (a kid who force-quits mid-session leaves it stuck
    // in_progress and ungradeable, and every subsequent attempt piles another
    // orphaned session on top). The legacy `weakest` pool is deliberately NOT
    // resumed: it has no stable identity (a random snapshot of "currently
    // weakest" questions, re-drawn every time, not offered in the app UI
    // anymore) so there is nothing meaningful to reattach to.
    if (method === "POST" && pathname === "/api/science/sessions") {
      const paperKey = url.searchParams.get("paper") || "";
      const mistakesMode = url.searchParams.get("mode") === "mistakes";

      let existing;
      if (paperKey) {
        existing = db.prepare(
          "SELECT id FROM science_sessions WHERE status = 'in_progress' AND mode = 'paper' AND paper_key = ? ORDER BY created_at DESC LIMIT 1"
        ).get(paperKey);
      } else if (mistakesMode) {
        existing = db.prepare(
          "SELECT id FROM science_sessions WHERE status = 'in_progress' AND mode = 'mistakes' ORDER BY created_at DESC LIMIT 1"
        ).get();
      }
      if (existing) {
        const rows = db.prepare(`
          SELECT i.id itemId, i.seq, i.question_id questionId, q.theme, q.topic,
                 q.question_type questionType, q.answer_mode answerMode, q.marks,
                 q.context, q.prompt, q.image, i.auto_score autoScore,
                 (SELECT SUM(COALESCE(ip.ai_hit, ip.auto_hit)) FROM science_item_points ip
                   WHERE ip.item_id = i.id) aiScore
            FROM science_session_items i JOIN science_questions q ON q.id = i.question_id
           WHERE i.session_id = ? ORDER BY i.seq`).all(existing.id);
        const existingSession = db.prepare("SELECT mode FROM science_sessions WHERE id = ?").get(existing.id);
        const items = rows.map((it) => ({
          itemId: it.itemId, seq: it.seq, questionId: it.questionId, theme: it.theme,
          topic: it.topic, questionType: it.questionType, answerMode: it.answerMode,
          marks: it.marks, context: it.context, prompt: it.prompt, image: it.image,
          // "answered" = auto_score has been written, which /submit does exactly
          // once, at first submit (its own idempotency check below reads the
          // same column). No mcq/oeq split to account for here, unlike epaper —
          // science has exactly one grading tier.
          answered: it.autoScore !== null,
          // Threaded through (not just used for `answered` above) so the
          // client can rebuild its running score total on resume — see the
          // ScienceRunnerView fix this pairs with. NULL until /submit writes
          // it, matching the fresh-create path where the key is simply absent
          // (an optional Swift field decodes a missing key as nil).
          autoScore: it.autoScore,
          // AI 复核后的有效分（COALESCE(ai_hit, auto_hit) 逐点求和）；
          // 复核未完成时为 null，客户端回退 autoScore。Swift 侧是可选字段，
          // 旧版 App 忽略这个键不会坏。
          aiScore: it.aiScore,
        }));
        return sendJSON(200, { sessionId: existing.id, mode: existingSession.mode, items });
      }

      let qids, mode, school = "", year = null;

      if (paperKey) {
        const rows = db.prepare(`
          SELECT id, school, year FROM science_questions
           WHERE paper_key = ? AND answer_mode != 'drawing'
           ORDER BY paper_seq ASC`).all(paperKey);
        if (!rows.length) return sendJSON(404, { error: "paper not found" });
        qids = rows.map((r) => r.id);
        mode = "paper";
        school = rows[0].school; year = rows[0].year;
      } else if (mistakesMode) {
        // Pick the 15 weakest rather than dumping the whole bank into one
        // session — same reasoning and same day as the epaper equivalent of
        // this change (2026-09-09): a bank that's grown past 30+ questions is
        // too long to finish in one sitting. science_questions has no
        // correct_count column (unlike epaper/vocab_words — see the comment on
        // score_total above), so "weakest" reuses the same score-ratio
        // expression the legacy pool below already uses: unattempted counts as
        // weakest (CASE WHEN attempts = 0), otherwise average marks earned per
        // attempt, ascending. RANDOM() breaks ties before the LIMIT.
        const rows = db.prepare(`
          SELECT id FROM science_questions
           WHERE in_mistake_bank = 1 AND answer_mode != 'drawing'
           ORDER BY (CASE WHEN attempts = 0 THEN 0
                          ELSE CAST(score_total AS REAL) / (attempts * marks) END) ASC,
                    RANDOM() ASC
           LIMIT 15`).all();
        if (!rows.length) return sendJSON(400, { error: "错题本是空的，继续保持！" });
        qids = rows.map((r) => r.id);
        for (let i = qids.length - 1; i > 0; i--) {         // Fisher-Yates — 随机顺序
          const j = Math.floor(Math.random() * (i + 1));
          [qids[i], qids[j]] = [qids[j], qids[i]];
        }
        mode = "mistakes";
      } else {
        // Legacy weakest-first pool, unchanged from the original implementation.
        const size = Math.min(10, Math.max(1, parseInt(url.searchParams.get("size") || "5", 10) || 5));
        const pool = db.prepare(`
          SELECT id FROM science_questions
           WHERE answer_mode != 'drawing'
           ORDER BY (CASE WHEN attempts = 0 THEN 0
                          ELSE CAST(score_total AS REAL) / (attempts * marks) END) ASC,
                    RANDOM() ASC
           LIMIT ?`).all(size * 3).map((r) => r.id);
        if (!pool.length) return sendJSON(400, { error: "science question bank is empty" });
        for (let i = pool.length - 1; i > 0; i--) {
          const j = Math.floor(Math.random() * (i + 1));
          [pool[i], pool[j]] = [pool[j], pool[i]];
        }
        qids = pool.slice(0, size);
        mode = "weakest";
      }

      const sessionId = db.prepare(
        "INSERT INTO science_sessions (status, mode, paper_key, school, year) VALUES ('in_progress', ?, ?, ?, ?)"
      ).run(mode, paperKey, school, year).lastInsertRowid;
      const items = [];
      qids.forEach((qid, idx) => {
        const itemId = db.prepare(
          "INSERT INTO science_session_items (session_id, question_id, seq) VALUES (?, ?, ?)"
        ).run(sessionId, qid, idx + 1).lastInsertRowid;
        const q = db.prepare("SELECT * FROM science_questions WHERE id = ?").get(qid);
        items.push({
          itemId: Number(itemId), seq: idx + 1, questionId: qid,
          theme: q.theme, topic: q.topic, questionType: q.question_type,
          answerMode: q.answer_mode, marks: q.marks,
          context: q.context, prompt: q.prompt, image: q.image,
          answered: false,
        });
      });
      // model_answer and mark points are deliberately withheld until submit.
      return sendJSON(201, { sessionId: Number(sessionId), mode, items });
    }

    // --- submit one answer (open) --------------------------------------------
    const sciSubmit = pathname.match(/^\/api\/science\/sessions\/(\d+)\/items\/(\d+)\/submit$/);
    if (sciSubmit && method === "POST") {
      const sessionId = Number(sciSubmit[1]), itemId = Number(sciSubmit[2]);
      const item = db.prepare(
        "SELECT * FROM science_session_items WHERE id = ? AND session_id = ?"
      ).get(itemId, sessionId);
      if (!item) return sendJSON(404, { error: "item not found" });
      const body = await readBody(req);
      const answer = String(body.answer || "");
      const q = db.prepare("SELECT * FROM science_questions WHERE id = ?").get(item.question_id);
      const points = db.prepare(
        "SELECT * FROM science_mark_points WHERE question_id = ? ORDER BY seq"
      ).all(item.question_id);

      // Idempotent, like the English submit: re-posting returns the stored
      // verdict instead of re-scoring.
      if (item.auto_score === null) {
        let auto = 0;
        for (const p of points) {
          const hit = scienceAutoHit(p, answer) ? 1 : 0;
          auto += hit;
          db.prepare(
            "INSERT INTO science_item_points (item_id, mark_point_id, auto_hit) VALUES (?, ?, ?)"
          ).run(itemId, p.id, hit);
        }
        db.prepare("UPDATE science_session_items SET answer = ?, auto_score = ? WHERE id = ?")
          .run(answer, auto, itemId);
        item.auto_score = auto;
      }

      // AI 复核（Qwen-Studio 对照判分标准）：不吊在本请求上，完成后覆盖 ai_hit。
      scienceRunAiSuggest(item, q, answer, points);

      const hits = db.prepare("SELECT mark_point_id, auto_hit, ai_hit, ai_reason FROM science_item_points WHERE item_id = ?").all(itemId);
      const hitBy = new Map(hits.map((h) => [h.mark_point_id, h.auto_hit]));
      const aiBy = new Map(hits.map((h) => [h.mark_point_id, h]));
      return sendJSON(200, {
        autoScore: item.auto_score,
        marks: q.marks,
        modelAnswer: q.model_answer,
        doNotAccept: scienceParse(q.do_not_accept, []),
        provisional: true,   // a parent still has to confirm this
        aiPending: true,     // 复核进行中，App 稍后重取可拿到 aiHit
        points: points.map((p) => ({
          markPointId: p.id, seq: p.seq, pointKind: p.point_kind,
          description: p.description, autoHit: (hitBy.get(p.id) || 0) === 1,
          aiHit: (aiBy.get(p.id) || {}).ai_hit ?? null,
          aiReason: (aiBy.get(p.id) || {}).ai_reason || "",
        })),
      });
    }

    // --- finish a set -> parent's review queue (open) -------------------------
    const sciComplete = pathname.match(/^\/api\/science\/sessions\/(\d+)\/complete$/);
    if (sciComplete && method === "POST") {
      const info = db.prepare(
        "UPDATE science_sessions SET status = 'pending_review', completed_at = datetime('now') WHERE id = ?"
      ).run(Number(sciComplete[1]));
      if (!info.changes) return sendJSON(404, { error: "session not found" });
      return sendJSON(200, { ok: true });
    }

    // --- session list (admin: the review queue) ------------------------------
    if (method === "GET" && pathname === "/api/science/sessions") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const status = url.searchParams.get("status");
      const where = status ? "WHERE s.status = ?" : "";
      const args = status ? [status] : [];
      const rows = db.prepare(`
        SELECT s.*,
               (SELECT COUNT(*) FROM science_session_items i WHERE i.session_id = s.id) itemCount,
               (SELECT COALESCE(SUM(q.marks), 0) FROM science_session_items i
                  JOIN science_questions q ON q.id = i.question_id WHERE i.session_id = s.id) marksTotal,
               (SELECT COALESCE(SUM(i.auto_score), 0) FROM science_session_items i WHERE i.session_id = s.id) autoTotal,
               (SELECT COALESCE(SUM(i.final_score), 0) FROM science_session_items i WHERE i.session_id = s.id) finalTotal
          FROM science_sessions s ${where} ORDER BY s.created_at DESC`).all(...args);
      return sendJSON(200, { sessions: rows });
    }

    // --- one session in full, for reviewing or reading back (admin) ----------
    const sciSessDetail = pathname.match(/^\/api\/science\/sessions\/(\d+)$/);
    if (sciSessDetail && method === "GET") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const id = Number(sciSessDetail[1]);
      const session = db.prepare("SELECT * FROM science_sessions WHERE id = ?").get(id);
      if (!session) return sendJSON(404, { error: "session not found" });
      const items = db.prepare(`
        SELECT i.*, q.prompt, q.context, q.image, q.marks, q.model_answer, q.theme, q.topic,
               q.question_type, q.do_not_accept, q.source_ref
          FROM science_session_items i JOIN science_questions q ON q.id = i.question_id
         WHERE i.session_id = ? ORDER BY i.seq`).all(id);
      const detailed = items.map((it) => {
        const pts = db.prepare(`
          SELECT mp.id markPointId, mp.seq, mp.point_kind pointKind, mp.description,
                 mp.keywords, mp.any_of, mp.need_n,
                 ip.auto_hit autoHit, ip.final_hit finalHit, ip.ai_hit aiHit, ip.ai_reason aiReason
            FROM science_mark_points mp
            LEFT JOIN science_item_points ip
                   ON ip.mark_point_id = mp.id AND ip.item_id = ?
           WHERE mp.question_id = ? ORDER BY mp.seq`).all(it.id, it.question_id)
          .map((p) => {
            // Does the question's OWN model answer satisfy this mark point's keywords?
            // If not, the keywords are stricter than the reference answer the parent
            // is shown, so a child who phrases it like the model answer would be
            // marked wrong. Surfaced to the parent during review as a "double-check
            // this one" hint rather than auto-flipping anything — the underlying
            // cause is sometimes a terse model answer and sometimes a keyword that
            // needs loosening, and only a human can tell which (2026-09-20 audit:
            // 45 of 869 mark points failed this test).
            const modelAnswerMiss = !scienceAutoHit(
              { keywords: p.keywords, any_of: p.any_of, need_n: p.need_n },
              it.model_answer
            );
            return {
              markPointId: p.markPointId, seq: p.seq, pointKind: p.pointKind,
              description: p.description, autoHit: p.autoHit, finalHit: p.finalHit,
              aiHit: p.aiHit, aiReason: p.aiReason,
              modelAnswerMiss,
            };
          });
        return { ...it, do_not_accept: scienceParse(it.do_not_accept, []), points: pts };
      });
      return sendJSON(200, { session, items: detailed });
    }

    // --- parent review: confirm or correct the per-point verdict (admin) -----
    const sciReview = pathname.match(/^\/api\/science\/sessions\/(\d+)\/review$/);
    if (sciReview && method === "POST") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const sessionId = Number(sciReview[1]);
      const session = db.prepare("SELECT * FROM science_sessions WHERE id = ?").get(sessionId);
      if (!session) return sendJSON(404, { error: "session not found" });
      const body = await readBody(req);
      if (!Array.isArray(body.items)) return sendJSON(400, { error: "items array required" });

      // A re-review must not double-count: undo this session's previous
      // contribution to the question stats before applying the new one.
      const already = session.status === "reviewed";
      for (const entry of body.items) {
        const itemId = Number(entry.itemId);
        const item = db.prepare(
          "SELECT * FROM science_session_items WHERE id = ? AND session_id = ?"
        ).get(itemId, sessionId);
        if (!item) continue;
        const q = db.prepare("SELECT marks FROM science_questions WHERE id = ?").get(item.question_id);
        let final = 0;
        for (const p of entry.points || []) {
          const hit = p.hit ? 1 : 0;
          final += hit;
          db.prepare("UPDATE science_item_points SET final_hit = ? WHERE item_id = ? AND mark_point_id = ?")
            .run(hit, itemId, Number(p.markPointId));
        }
        const prev = already && item.final_score !== null ? item.final_score : 0;
        const prevAttempt = already ? 1 : 0;
        db.prepare("UPDATE science_session_items SET final_score = ? WHERE id = ?").run(final, itemId);
        db.prepare("UPDATE science_questions SET attempts = attempts + ?, score_total = score_total + ? WHERE id = ?")
          .run(1 - prevAttempt, final - prev, item.question_id);
        // Sticky add-only: a miss puts it in 错题本; a full score here does NOT
        // take it back out — only the parent's explicit PATCH does that.
        if (q && final < q.marks) {
          db.prepare("UPDATE science_questions SET in_mistake_bank = 1 WHERE id = ?").run(item.question_id);
        }
      }
      db.prepare("UPDATE science_sessions SET status = 'reviewed', reviewed_at = datetime('now') WHERE id = ?")
        .run(sessionId);
      return sendJSON(200, { ok: true });
    }

    // --- delete a set (admin) -----------------------------------------------
    // For abandoned in_progress sets the kid never finished, and for tidying up.
    // Deleting also removes its per-point rows, so the failure-mode stats stop
    // counting it. Question attempts/score_total are NOT rewound — those record
    // that the question was attempted, which stays true.
    if (sciSessDetail && method === "DELETE") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const id = Number(sciSessDetail[1]);
      const items = db.prepare("SELECT id FROM science_session_items WHERE session_id = ?").all(id);
      for (const it of items) {
        db.prepare("DELETE FROM science_item_points WHERE item_id = ?").run(it.id);
      }
      db.prepare("DELETE FROM science_session_items WHERE session_id = ?").run(id);
      const info = db.prepare("DELETE FROM science_sessions WHERE id = ?").run(id);
      if (!info.changes) return sendJSON(404, { error: "session not found" });
      return sendJSON(200, { ok: true });
    }

    // --- the diagnosis: which kinds of point get missed (admin) --------------
    if (method === "GET" && pathname === "/api/science/stats/failure-modes") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const rows = db.prepare(`
        SELECT mp.point_kind pointKind,
               COUNT(*) total,
               SUM(CASE WHEN ip.final_hit = 1 THEN 1 ELSE 0 END) hit
          FROM science_item_points ip
          JOIN science_mark_points mp ON mp.id = ip.mark_point_id
         WHERE ip.final_hit IS NOT NULL
         GROUP BY mp.point_kind
         ORDER BY (COUNT(*) - SUM(CASE WHEN ip.final_hit = 1 THEN 1 ELSE 0 END)) DESC`).all();
      return sendJSON(200, {
        kinds: rows.map((r) => ({ ...r, missed: r.total - r.hit })),
      });
    }

    // ================================================== 英语试卷 (English Paper 2) ==

    // --- question images (open; same 3-layer traversal guard as science-images) --
    // --- 客户端安装包（局域网下载，开放 —— 这些文件本来就是公开的）--------
    if (method === "GET" && pathname.startsWith("/downloads/")) {
      const file = path.basename(decodeURIComponent(pathname));
      const full = path.join(DOWNLOADS_DIR, file);
      if (!full.startsWith(DOWNLOADS_DIR) || !/^[\w.-]+\.(zip|dmg|pkg)$/.test(file) ||
          !fs.existsSync(full)) {
        return sendJSON(404, { error: "file not found" });
      }
      const stat = fs.statSync(full);
      res.writeHead(200, {
        "Content-Type": "application/zip",
        "Content-Length": stat.size,
        "Content-Disposition": `attachment; filename="${file}"`,
        "Cache-Control": "no-store",
      });
      return fs.createReadStream(full).pipe(res);
    }

    if (method === "GET" && pathname.startsWith("/epaper-images/")) {
      const file = path.basename(pathname);
      const full = path.join(EPAPER_IMAGES_DIR, file);
      if (!full.startsWith(EPAPER_IMAGES_DIR) || !/^[\w.-]+\.png$/.test(file) || !fs.existsSync(full)) {
        return sendJSON(404, { error: "image not found" });
      }
      const data = fs.readFileSync(full);
      res.writeHead(200, { "Content-Type": "image/png", "Cache-Control": "public, max-age=86400" });
      return res.end(data);
    }

    // --- list papers for the browse screen (open; the kid app calls this) --------
    if (method === "GET" && pathname === "/api/epaper/papers") {
      const papers = db.prepare(`
        SELECT paper_key AS paperKey, school, year,
               COUNT(*) AS questionCount, SUM(marks) AS marksTotal
          FROM epaper_questions WHERE paper_key != ''
         GROUP BY paper_key ORDER BY year DESC, school ASC`).all();
      const mistakeCount = db.prepare("SELECT COUNT(*) n FROM epaper_questions WHERE in_mistake_bank = 1").get().n;
      // Latest fully-graded ("paper" mode) attempt per paper, so the kid app
      // can show a score badge + report-download button without a separate
      // round trip per paper.
      const lastResultStmt = db.prepare(`
        SELECT id, score_earned AS scoreEarned, marks_total AS marksTotal, completed_at AS completedAt
          FROM epaper_sessions
         WHERE paper_key = ? AND mode = 'paper' AND status = 'reviewed'
         ORDER BY completed_at DESC LIMIT 1`);
      const withResults = papers.map((p) => {
        const last = lastResultStmt.get(p.paperKey);
        return { ...p, lastResult: last ? { sessionId: last.id, scoreEarned: last.scoreEarned, marksTotal: last.marksTotal, completedAt: last.completedAt } : null };
      });
      return sendJSON(200, { papers: withResults, mistakeCount });
    }

    // --- start a practice set (open; the kid app calls this) ---------------------
    // Resumes an existing in_progress session that matches the requested source
    // first (paper mode: same paper_key; mistakes mode: any in-progress mistakes
    // session) instead of always creating a new one — without this, a kid who
    // force-quits mid-paper leaves that session stranded in_progress forever
    // (ungradeable: the admin row for in_progress sessions isn't clickable), and
    // every subsequent "开始" press creates ANOTHER orphaned session on top of
    // it. Confirmed happening in production (2026-09-10): one paper attempt
    // abandoned at 65/75 answered spawned three more abandoned attempts before
    // anyone noticed, all stuck un-gradeable until a parent manually completed
    // them via the API. Mirrors dictation's existing resume logic (see
    // POST /api/dictation/sessions above) but goes further: dictation just
    // replays its word list from the top on resume (cheap — a few dozen words, and
    // re-submitting an already-answered word is idempotent); a 75-question
    // paper is too expensive to redo, so every resumed item also reports
    // whether it's already been answered, and the client
    // (EnglishPaperRunnerView) uses that to jump straight to the first
    // unanswered step instead of restarting from question 1.
    if (method === "POST" && pathname === "/api/epaper/sessions") {
      const body = await readBody(req);
      const paperKey = String(body.paperKey || "");
      const mistakesMode = body.mistakes === true;
      // 网页端「在线做题」：按错题本当前的筛选条件（卷子 / 题型多选 / 关键词）抽题，
      // 一次把这一批做完。只收客观题 —— 阅读理解要家长批改后才出报告，放进来就做不到
      // 「交卷即出报告」（2026-10-16）。
      const drillMode = body.drill === true;
      const drillFilter = (body.filter && typeof body.filter === "object") ? body.filter : {};

      let existing;
      if (paperKey) {
        existing = db.prepare(
          "SELECT id FROM epaper_sessions WHERE status = 'in_progress' AND mode = 'paper' AND paper_key = ? ORDER BY created_at DESC LIMIT 1"
        ).get(paperKey);
      } else if (mistakesMode) {
        existing = db.prepare(
          "SELECT id FROM epaper_sessions WHERE status = 'in_progress' AND mode = 'mistakes' ORDER BY created_at DESC LIMIT 1"
        ).get();
      }
      if (existing) {
        const rows = db.prepare(`
          SELECT i.id itemId, i.seq, i.question_id questionId, q.section, q.question_type questionType,
                 q.context, q.passage, q.prompt, q.options, q.marks, q.image, q.paper_key,
                 i.final_correct finalCorrect,
                 (SELECT COUNT(*) FROM epaper_item_points ip WHERE ip.item_id = i.id) pointCount
            FROM epaper_session_items i JOIN epaper_questions q ON q.id = i.question_id
           WHERE i.session_id = ? ORDER BY i.seq`).all(existing.id);
        const existingSession = db.prepare("SELECT mode FROM epaper_sessions WHERE id = ?").get(existing.id);
        const sectionText = epaperSectionTextLookup(db);
        const items = rows.map((it) => {
          const text = epaperEffectiveText(db, it, sectionText);
          return {
            itemId: it.itemId, seq: it.seq, questionId: it.questionId, section: it.section,
            questionType: it.questionType, context: text.context, passage: text.passage,
            prompt: it.prompt, options: it.options ? JSON.parse(it.options) : null, marks: it.marks,
            image: it.image,
            blanks: it.questionType === "oeq" ? epaperAnswerBlanks(it.prompt) : 1,
            // oeq "answered" = at least one mark point was auto-scored at submit
            // time (see the /submit handler below); mcq/fill_blank "answered" =
            // final_correct has been set. Both are set exactly once, at first
            // submit — matches how /submit's own idempotency check works.
            answered: it.questionType === "oeq" ? it.pointCount > 0 : it.finalCorrect !== null,
          };
        });
        return sendJSON(200, { sessionId: existing.id, mode: existingSession.mode, items });
      }

      let qids, mode, label = "";
      if (drillMode) {
        // 跨卷子专项：把所有 prelim 卷子的同一题型挑出来，一次做完。
        // 和下面「错题本筛选」的 drill 不同 —— 这个不要求 in_mistake_bank，
        // 而是按卷子顺序铺开（2026-10-17 家长要「一口气做完」）。
        const scope = String(body.scope || "");
        if (scope === "all-vocab") {
          const rows = db.prepare(
            `SELECT id FROM epaper_questions
              WHERE section = 'vocab_mcq'
                AND (context IS NULL OR context = '')
                AND paper_key NOT IN ('my-wrong-answers', 'learninglab-2026')
              ORDER BY paper_key ASC, paper_seq ASC`
          ).all();
          if (!rows.length) return sendJSON(400, { error: "题库里没有词汇选择题" });
          qids = rows.map((r) => r.id);
          mode = "drill";
          label = `全部卷子 · 词汇 ${qids.length} 题`;   // 只要不带短文的（每卷 5 道）
        } else if (scope === "gep-grammar-vocab") {
          // GEP P5 专项（2026-10-20）：六份 GEP 卷子的语法题（语法 MCQ / 时态填空 /
          // 词库填空）和词汇题（选词 / 近义词）一次做完。时态填空和完形填空同在
          // cloze_open，只能靠题干区分 —— 时态题的题干是
          // "Fill in blank (n) with the correct form of the verb given."
          const rows = db.prepare(
            `SELECT id FROM epaper_questions
              WHERE paper_key LIKE 'gep-p5-%'
                AND (section IN ('grammar_mcq', 'vocab_mcq', 'cloze_mcq', 'cloze_wordbank')
                     OR (section = 'cloze_open' AND prompt LIKE '%with the correct form%'))
              ORDER BY paper_key ASC, paper_seq ASC`
          ).all();
          if (!rows.length) return sendJSON(400, { error: "GEP 卷子里还没有语法/词汇题" });
          qids = rows.map((r) => r.id);
          mode = "drill";
          label = `GEP 语法+词汇 · ${qids.length} 题`;
        } else if (scope === "gep-cloze-synthesis") {
          // GEP 完形填空 + 句子改写专项（2026-10-20）：完形 60 道（1 分/题，考固定
          // 搭配与介词）加改写 20 道（2 分/题，单题分值最高）。完形题和时态题同在
          // cloze_open，这里反过来只取题干是 "…with a suitable word" 的那批，
          // 时态那 20 道留给「语法+词汇」专项。
          const rows = db.prepare(
            `SELECT id FROM epaper_questions
              WHERE paper_key LIKE 'gep-p5-%'
                AND (section = 'synthesis'
                     OR (section = 'cloze_open' AND prompt LIKE '%a suitable word%'))
              ORDER BY CASE section WHEN 'cloze_open' THEN 1 ELSE 2 END,
                       paper_key ASC, paper_seq ASC`
          ).all();
          if (!rows.length) return sendJSON(400, { error: "GEP 卷子里还没有完形/改写的题" });
          qids = rows.map((r) => r.id);
          mode = "drill";
          label = `GEP 完形+改写 · ${qids.length} 题`;
        } else {
        // Reuse the mistake-bank filter so the drill is always exactly what the
        // parent sees on screen (same helper the list and the PDF export use).
        const params = new URLSearchParams();
        for (const [k, v] of Object.entries(drillFilter)) {
          if (v !== "" && v != null) params.set(k, String(v));
        }
        const f = epaperQuestionFilters(new URL("http://drill/?" + params.toString()));
        const clauses = [
          "in_mistake_bank = 1",
          "section NOT IN ('comprehension_oeq', 'comprehension_mcq')",
          ...f.clauses,
        ];
        // 一次最多几题：请求里带了就用它，否则用家长在设置里存的默认值（0 = 不限制）。
        const rawLimit = (body.limit === undefined || body.limit === null || body.limit === "")
          ? getSetting("epaper.drill.limit") : Number(body.limit);
        const limit = (Number.isFinite(rawLimit) && rawLimit > 0)
          ? Math.min(500, Math.floor(rawLimit)) : 0;
        // Weakest first, like the app's own mistake practice, so the questions he
        // keeps getting wrong come up first; ties are randomised. With a limit the
        // LIMIT therefore keeps the N most-in-need questions, not an arbitrary N.
        const rows = db.prepare(
          `SELECT id FROM epaper_questions WHERE ${clauses.join(" AND ")}
            ORDER BY correct_count ASC, RANDOM() ASC${limit ? " LIMIT ?" : ""}`
        ).all(...f.args, ...(limit ? [limit] : []));
        if (!rows.length) {
          return sendJSON(400, { error: "这批筛选里没有可在线做的题（阅读理解请在 app 里做）" });
        }
        qids = rows.map((r) => r.id);
        mode = "drill";
        label = (f.filterNote ? `错题本 · ${f.filterNote}` : "错题本") + (limit ? ` · 前 ${limit} 题` : "");
        }
      } else if (paperKey) {
        // 句子改写 + 阅读理解开放题不上线：孩子线上做完其余题后，app 自动下载
        // 打印讲义（/api/epaper/handout），这两类做在纸上（2026-11-24 家长要求，
        // 之前这些题也被塞进屏幕逐题作答，和打印讲义重复）。
        const rows = db.prepare(
          `SELECT id FROM epaper_questions
            WHERE paper_key = ? AND section NOT IN ('synthesis', 'comprehension_oeq')
           ORDER BY paper_seq ASC`
        ).all(paperKey);
        if (!rows.length) return sendJSON(404, { error: "paper not found" });
        qids = rows.map((r) => r.id);
        mode = "paper";
      } else if (mistakesMode) {
        // Pick the 15 weakest (lowest correct_count) rather than dumping the
        // whole bank into one session — family found the full bank (which had
        // grown past 30 questions) too long to finish in one sitting
        // (2026-09-09). RANDOM() breaks ties among equally-weak questions so
        // the same 15 aren't picked every time; the Fisher-Yates below still
        // separately shuffles the *presentation* order of whichever 15 got picked.
        const rows = db.prepare(
          "SELECT id FROM epaper_questions WHERE in_mistake_bank = 1 ORDER BY correct_count ASC, RANDOM() ASC LIMIT 15"
        ).all();
        if (!rows.length) return sendJSON(400, { error: "错题本是空的，继续保持！" });
        qids = rows.map((r) => r.id);
        for (let i = qids.length - 1; i > 0; i--) {   // Fisher-Yates
          const j = Math.floor(Math.random() * (i + 1));
          [qids[i], qids[j]] = [qids[j], qids[i]];
        }
        mode = "mistakes";
      } else {
        return sendJSON(400, { error: "paperKey, mistakes or drill is required" });
      }

      const sessionId = db.prepare(
        "INSERT INTO epaper_sessions (mode, paper_key, label) VALUES (?, ?, ?)"
      ).run(mode, drillMode ? String(drillFilter.paperKey || "") : paperKey, label).lastInsertRowid;
      const items = [];
      const sectionText = epaperSectionTextLookup(db);
      qids.forEach((qid, idx) => {
        const itemId = db.prepare(
          "INSERT INTO epaper_session_items (session_id, question_id, seq) VALUES (?, ?, ?)"
        ).run(sessionId, qid, idx + 1).lastInsertRowid;
        const q = db.prepare("SELECT * FROM epaper_questions WHERE id = ?").get(qid);
        // 重排/抽题后，同段原文可能不在被抽中的那几题里 —— 补上，保证每道题都答得了。
        const text = epaperEffectiveText(db, q, sectionText);
        // 段落里的空位是按**卷面题号**标的（"…she reciefed(36) an alert…"）。app 里整卷
        // 按卷面顺序做，题号对得上；网页端是最弱优先重排 + 可能只抽几题，题号对不上，
        // 所以在题干里写明是哪一个空（2026-10-17）。
        let prompt = q.prompt;
        if (EPAPER_SHARED_TEXT_SECTIONS.has(q.section) && text.context.includes(`(${q.paper_seq})`)) {
          prompt = `Blank ${q.paper_seq} — ${q.prompt}`;
        }
        items.push({
          itemId: Number(itemId), seq: idx + 1, questionId: qid, section: q.section,
          questionType: q.question_type, context: text.context, passage: text.passage,
          prompt,
          options: q.options ? JSON.parse(q.options) : null, marks: q.marks, image: q.image,
          blanks: q.question_type === "oeq" ? epaperAnswerBlanks(q.prompt) : 1,
          answered: false,
        });
      });
      // correct_answer/explanation deliberately withheld until submit, same as
      // science withholds model_answer.
      return sendJSON(201, { sessionId: Number(sessionId), mode, items });
    }

    // --- submit one answer (open) -------------------------------------------
    const epaperSubmit = pathname.match(/^\/api\/epaper\/sessions\/(\d+)\/items\/(\d+)\/submit$/);
    if (epaperSubmit && method === "POST") {
      const sessionId = Number(epaperSubmit[1]), itemId = Number(epaperSubmit[2]);
      const item = db.prepare(
        "SELECT * FROM epaper_session_items WHERE id = ? AND session_id = ?"
      ).get(itemId, sessionId);
      if (!item) return sendJSON(404, { error: "item not found" });
      const body = await readBody(req);
      const answer = String(body.answer || "");
      const q = db.prepare("SELECT * FROM epaper_questions WHERE id = ?").get(item.question_id);

      if (q.question_type === "oeq") {
        const points = db.prepare(
          "SELECT * FROM epaper_mark_points WHERE question_id = ? ORDER BY seq"
        ).all(q.id);
        const already = db.prepare(
          "SELECT COUNT(*) n FROM epaper_item_points WHERE item_id = ?"
        ).get(itemId).n > 0;
        if (!already) {
          const missed = [];
          for (const p of points) {
            const hit = epaperAutoHit(p, answer) ? 1 : 0;
            db.prepare(
              "INSERT INTO epaper_item_points (item_id, mark_point_id, auto_hit) VALUES (?, ?, ?)"
            ).run(itemId, p.id, hit);
            if (!hit) missed.push(p);
          }
          db.prepare("UPDATE epaper_session_items SET answer = ? WHERE id = ?").run(answer, itemId);
          // Second opinion on the points the keyword matcher missed, deliberately
          // off the request path — submit returns to the kid immediately.
          epaperRunAiSuggest(itemId, q, answer, missed);
        }
        // Kid never sees auto-score, the model answer (explanation doubles as one
        // for oeq — see the schema comment), or per-point hits at submit time
        // (2026-09-09, after a cheating incident where the old response gave all of
        // that away immediately). Grading above is unaffected — final_hit still gets
        // set by the parent's review, same as always; the kid just learns the result
        // later, via the score badge on the paper list and the downloadable report.
        return sendJSON(200, { questionType: "oeq", marks: q.marks, submitted: true });
      }

      // mcq / fill_blank — objective, instant, non-provisional. Idempotent:
      // re-posting returns the stored verdict instead of re-scoring and
      // double-counting attempts/score_total.
      if (item.final_correct === null) {
        const correct = epaperGradeObjective(
          answer,
          epaperAcceptedAnswers(db, q),
          { tolerant: q.section === "synthesis" }
        );
        db.prepare(
          "UPDATE epaper_session_items SET answer = ?, auto_correct = ?, final_correct = ? WHERE id = ?"
        ).run(answer, correct ? 1 : 0, correct ? 1 : 0, itemId);
        db.prepare("UPDATE epaper_questions SET attempts = attempts + 1, score_total = score_total + ? WHERE id = ?")
          .run(correct ? q.marks : 0, q.id);
        // 判错 → 进错题本 + 正确数归零；判对 → 正确数 +1。和「纸面答案」里
        // 人工批改句子改写完全同一条规矩（2026-11-24 家长要求自动批的题也这样
        // 收集）。原来判错只 -1、等家长复核才入本 —— 但整卷模式现在只在线上
        // 做客观题、交卷即定分，基本不经过复核页，等复核等于永远进不了错题本。
        // "误判污染错题本"的旧顾虑由 sticky + 手动「已掌握」兜底：错收的能出去，
        // 真错过的不能漏进来。
        db.prepare("UPDATE epaper_questions SET correct_count = ?, in_mistake_bank = ? WHERE id = ?")
          .run(correct ? q.correct_count + 1 : 0, correct ? q.in_mistake_bank : 1, q.id);
        item.final_correct = correct ? 1 : 0;
        // Sentence rewrites that the string comparison rejected get a second
        // opinion from the local model, off the request path — same fire-and-
        // forget policy as the OEQ points above. It only ever writes a hint
        // (ai_correct) for the parent; final_correct stays as auto-scored.
        if (!correct && q.section === "synthesis") {
          epaperRunAiJudgeObjective(itemId, q, answer);
        }
      }
      // Kid never sees correct/wrong or the answer key at submit time (2026-09-09,
      // same cheating-incident decision as the oeq branch above) — grading above is
      // unaffected (final_correct/attempts/score_total/correct_count all still get
      // written), just not echoed back. Revealed later via the score badge on the
      // paper list and the downloadable mistake report, once a parent has reviewed.
      return sendJSON(200, { questionType: q.question_type, marks: q.marks, submitted: true });
    }

    // --- finish a set: straight to 'reviewed' if no oeq item, else the parent's
    // review queue (open) ------------------------------------------------------
    const epaperComplete = pathname.match(/^\/api\/epaper\/sessions\/(\d+)\/complete$/);
    if (epaperComplete && method === "POST") {
      const sessionId = Number(epaperComplete[1]);
      const session = db.prepare("SELECT id FROM epaper_sessions WHERE id = ?").get(sessionId);
      if (!session) return sendJSON(404, { error: "session not found" });
      const hasOeq = db.prepare(`
        SELECT COUNT(*) n FROM epaper_session_items i
          JOIN epaper_questions q ON q.id = i.question_id
         WHERE i.session_id = ? AND q.question_type = 'oeq'`).get(sessionId).n > 0;
      const { marksTotal, scoreEarned } = epaperComputeScore(db, sessionId);
      const status = hasOeq ? "pending_review" : "reviewed";
      db.prepare(`UPDATE epaper_sessions SET status = ?, completed_at = datetime('now'),
        reviewed_at = CASE WHEN ? THEN reviewed_at ELSE datetime('now') END,
        score_earned = ?, marks_total = ? WHERE id = ?`)
        .run(status, hasOeq ? 1 : 0, scoreEarned, marksTotal, sessionId);
      // scoreEarned/marksTotal are computed and stored above as always, just not
      // echoed back — same 2026-09-09 no-reveal-before-review policy as /submit.
      // (The kid app already discards this response entirely and shows a generic
      // "done!" screen, but stripping it here too closes the gap for anyone poking
      // the API directly instead of relying on the client not reading the field.)
      // restMinutes is the one thing the app DOES read from here: it drives the
      // "take a break" popup, so the length is tunable without an app rebuild.
      return sendJSON(200, { ok: true, status, restMinutes: EPAPER_REST_MINUTES });
    }

    // --- kid-facing mistake report, one reviewed session, as a downloadable
    // self-contained HTML page (open — same trust model as submit/complete) --
    const epaperReport = pathname.match(/^\/api\/epaper\/sessions\/(\d+)\/report$/);
    if (epaperReport && method === "GET") {
      const sessionId = Number(epaperReport[1]);
      const html = epaperBuildReportHTML(db, sessionId);
      if (html === null) return sendJSON(409, { error: "session isn't fully graded yet" });
      res.writeHead(200, { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" });
      return res.end(html);
    }

    // --- 同一份报告，直接给 PDF 文件（一步下载，不经过打印框）------------------
    const epaperReportPdfRoute = pathname.match(/^\/api\/epaper\/sessions\/(\d+)\/report\.pdf$/);
    if (epaperReportPdfRoute && method === "GET") {
      const sessionId = Number(epaperReportPdfRoute[1]);
      const html = epaperBuildReportHTML(db, sessionId);
      if (html === null) return sendJSON(409, { error: "这份还没有批改完，暂时不能导出报告" });
      try {
        const pdf = await epaperReportPdf(html);
        const row = db.prepare("SELECT label, paper_key FROM epaper_sessions WHERE id = ?").get(sessionId);
        const label = String((row && row.label) || (row && row.paper_key) || "mistake-report")
          .replace(/[^\x20-\x7E]+/g, "")
          .replace(/[^A-Za-z0-9 ._-]+/g, "")
          .trim().replace(/\s+/g, "-").slice(0, 60) || "mistake-report";
        res.writeHead(200, {
          "Content-Type": "application/pdf",
          "Content-Disposition": `attachment; filename="mistake-report-${label}-${sessionId}.pdf"`,
          "Cache-Control": "no-store",
        });
        return res.end(pdf);
      } catch (e) {
        // 环境问题（例如没装 Chrome）：把 HTML 报告页的位置一并告诉前端，它可以退回打开网页。
        return sendJSON(501, { error: e.message, reportHTML: `/api/epaper/sessions/${sessionId}/report` });
      }
    }

    // --- session list (admin): full history, not just pending -----------------
    if (method === "GET" && pathname === "/api/epaper/sessions") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const status = url.searchParams.get("status");
      const where = status ? "WHERE status = ?" : "";
      const args = status ? [status] : [];
      const rows = db.prepare(`SELECT * FROM epaper_sessions ${where} ORDER BY created_at DESC`).all(...args);
      return sendJSON(200, { sessions: rows });
    }

    // --- one session in full, for the review dialog (admin) --------------------
    const epaperSessDetail = pathname.match(/^\/api\/epaper\/sessions\/(\d+)$/);
    if (epaperSessDetail && method === "GET") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const id = Number(epaperSessDetail[1]);
      const session = db.prepare("SELECT * FROM epaper_sessions WHERE id = ?").get(id);
      if (!session) return sendJSON(404, { error: "session not found" });
      const items = db.prepare(`
        SELECT i.*, q.section, q.question_type, q.context, q.passage, q.prompt, q.options,
               q.correct_answer, q.explanation, q.marks, q.image, q.school, q.year, q.paper_key
          FROM epaper_session_items i JOIN epaper_questions q ON q.id = i.question_id
         WHERE i.session_id = ? ORDER BY i.seq`).all(id);
      // 在线做题重排过顺序，同段原文可能没被抽中 —— 补上，批改界面才看得到短文。
      const sectionText = epaperSectionTextLookup(db);
      for (const it of items) {
        if (!EPAPER_SHARED_TEXT_SECTIONS.has(it.section)) continue;
        const text = epaperEffectiveText(db, it, sectionText);
        it.context = text.context;
        it.passage = text.passage;
      }
      const detailed = items.map((it) => {
        let points = null;
        if (it.question_type === "oeq") {
          // 照抄比例：只呈现给家长看，不影响任何分数 —— 摘录题照抄是对的。
          it.liftRatio = epaperLiftRatio(it.answer, it.passage);
          it.liftExpected = epaperLiftExpected(it.prompt);
          it.wordCount = epaperAnswerWords(it.answer);
          points = db.prepare(`
            SELECT mp.id markPointId, mp.seq, mp.point_kind pointKind, mp.description, mp.keywords,
                   ip.auto_hit autoHit, ip.final_hit finalHit,
                   ip.ai_hit aiHit, ip.ai_reason aiReason
              FROM epaper_mark_points mp
              LEFT JOIN epaper_item_points ip ON ip.mark_point_id = mp.id AND ip.item_id = ?
             WHERE mp.question_id = ? ORDER BY mp.seq`).all(it.id, it.question_id);
          // 无关内容：拆句后没有任何一个得分点用得上 —— 老师说的 "out of point"
          it.offPoint = epaperOffPoint(it.answer, points, it.passage);
          // 预勾建议：照抄 → 归零；无关内容 → 扣一半。家长未批改过时前端才用它。
          it.suggest = {
            liftZero: it.liftRatio !== null && it.liftRatio >= 0.6 && !it.liftExpected,
            simplifyHalf: !!(it.offPoint && it.offPoint.ratio >= 0.4),
          };
        }
        return {
          ...it,
          options: it.options ? JSON.parse(it.options) : null,
          // keywords 只在服务端用来判分，不必发给前端
          points: points ? points.map(({ keywords, ...rest }) => rest) : null,
        };
      });
      return sendJSON(200, { session, items: detailed });
    }

    // --- 家长端导出「英语错题本重做 PDF」（题目 + 留白，答案在最后一页）--------
    if (method === "GET" && pathname === "/api/epaper/mistakes.pdf") {
      if (req.headers["x-admin-pin"] !== ADMIN_PIN) return sendJSON(401, { error: "admin pin required" });
      try {
        const f = epaperQuestionFilters(url);
        // This export is only ever the mistake bank, whatever the URL says.
        if (!f.mistakeOnly) f.clauses.push("in_mistake_bank = 1");
        // Comprehension is deliberately left out (parent, 2026-10-13): it needs
        // the printed passage to answer, and redoing those on paper means
        // embedding a scan per paper — 14 MB for the full bank, for a section
        // the app already handles. Everything else is self-contained text.
        f.clauses.push("section NOT IN ('comprehension_oeq', 'comprehension_mcq')");
        const where = f.clauses.length ? `WHERE ${f.clauses.join(" AND ")}` : "";
        const rows = db.prepare(
          `SELECT * FROM epaper_questions ${where} ORDER BY paper_key, paper_seq`).all(...f.args);
        // The worksheet and its answers are two files (parent, 2026-10-13), so
        // the kid's copy never carries the answers. ?part=answers fetches the
        // other half; the UI asks for both on one click.
        const part = url.searchParams.get("part") === "answers" ? "answers" : "questions";
        const buf = await epaperMistakesPdf(db, { rows, filterNote: f.filterNote, part });
        const name = "mistakes-" + (part === "answers" ? "answers-" : "")
          + new Date().toISOString().slice(0, 10) + "-" + rows.length + ".pdf";
        res.writeHead(200, {
          "Content-Type": "application/pdf",
          "Content-Disposition": `attachment; filename="${name}"`,
          "Content-Length": buf.length,
          "Cache-Control": "no-store",
        });
        return res.end(buf);
      } catch (e) {
        return sendJSON(400, { error: e.message });
      }
    }

    // --- 家长端下载「孩子作答 PDF」（原题 + 孩子的答案）------------------------
    const epaperAnswersPdfMatch = pathname.match(/^\/api\/epaper\/sessions\/(\d+)\/answers\.pdf$/);
    if (epaperAnswersPdfMatch && method === "GET") {
      if (req.headers["x-admin-pin"] !== ADMIN_PIN) return sendJSON(401, { error: "admin pin required" });
      try {
        const buf = await epaperAnswersPdf(db, Number(epaperAnswersPdfMatch[1]));
        const s = db.prepare("SELECT paper_key FROM epaper_sessions WHERE id = ?")
                    .get(Number(epaperAnswersPdfMatch[1]));
        const name = ((s && s.paper_key) || "paper") + "-my-answers.pdf";
        res.writeHead(200, {
          "Content-Type": "application/pdf",
          "Content-Disposition": `attachment; filename="${name}"`,
          "Content-Length": buf.length,
          "Cache-Control": "no-store",
        });
        return res.end(buf);
      } catch (e) {
        return sendJSON(400, { error: e.message });
      }
    }

    // --- parent review: can correct EITHER tier, on ANY completed session ------
    // Not gated to pending_review — an already-reviewed session (including a
    // fully-objective one that never needed review) can be reopened if a
    // parent spots an auto-grading mistake (e.g. an unlisted synonym).
    const epaperReview = pathname.match(/^\/api\/epaper\/sessions\/(\d+)\/review$/);
    if (epaperReview && method === "POST") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const sessionId = Number(epaperReview[1]);
      const session = db.prepare("SELECT * FROM epaper_sessions WHERE id = ?").get(sessionId);
      if (!session) return sendJSON(404, { error: "session not found" });
      const body = await readBody(req);
      if (!Array.isArray(body.items)) return sendJSON(400, { error: "items array required" });
      const alreadyReviewed = session.status === "reviewed";

      for (const entry of body.items) {
        const itemId = Number(entry.itemId);
        const item = db.prepare(
          "SELECT * FROM epaper_session_items WHERE id = ? AND session_id = ?"
        ).get(itemId, sessionId);
        if (!item) continue;
        const q = db.prepare("SELECT * FROM epaper_questions WHERE id = ?").get(item.question_id);

        // 扣分规则，逐题勾选
        for (const [field, col] of [["liftZero", "lift_zero"], ["simplifyHalf", "simplify_half"],
                                    ["tenseError", "tense_error"],
                                    ["meaningChanged", "syn_meaning_changed"],
                                    ["langError", "syn_lang_error"]]) {
          if (entry[field] !== undefined) {
            db.prepare(`UPDATE epaper_session_items SET ${col} = ? WHERE id = ?`)
              .run(entry[field] ? 1 : 0, itemId);
          }
        }

        if (Array.isArray(entry.points)) {
          // oeq: mirrors science's review delta exactly — attempts only
          // increments the FIRST time this session's verdict is finalized.
          const before = db.prepare(
            "SELECT auto_hit, final_hit FROM epaper_item_points WHERE item_id = ?"
          ).all(itemId);
          const prev = before.reduce((s, p) => s + (p.final_hit !== null ? p.final_hit : p.auto_hit), 0);
          let final = 0;
          for (const p of entry.points) {
            const hit = p.hit ? 1 : 0;
            final += hit;
            db.prepare(
              "UPDATE epaper_item_points SET final_hit = ? WHERE item_id = ? AND mark_point_id = ?"
            ).run(hit, itemId, Number(p.markPointId));
          }
          const prevAttempt = alreadyReviewed ? 1 : 0;
          db.prepare("UPDATE epaper_questions SET attempts = attempts + ?, score_total = score_total + ? WHERE id = ?")
            .run(1 - prevAttempt, final - prev, q.id);
          // 错题本标记跟随最终判定：没拿满分就进，拿了满分就摘掉。
          // 曾经是"只增不减"（sticky），结果是早期判错、后来改对的题永远留在错题本里
          // —— 实测 6 份 prelim 卷 123 个标记里有 34 个已经不再是错题。
          //
          // 注意这里要按**实际得分**判断，不能只看命中几个得分点：照抄归零
          // (lift_zero)、simplify 扣半、时态扣 1 分都不改 final_hit，只看 final
          // 会漏掉"两个点都命中但整题被判 0 分"这种情况（Rulang Q67 就是）。
          const fresh = db.prepare("SELECT * FROM epaper_session_items WHERE id = ?").get(itemId);
          let earned = final;
          if (fresh.lift_zero) earned = 0;
          else {
            if (fresh.simplify_half) earned -= q.marks * 0.5;
            if (fresh.tense_error) earned -= 1;
            earned = Math.max(0, earned);
          }
          // 错题本只收不删：批改判错的收进来，判对的**不动**（2026-10-17）。原来
          // 满分就自动移出，家长批一道阅读理解时会把同一趟里孩子做对的客观题一起
          // 带走 —— 而移出是不可逆的，删掉就再也练不到了。要移出只有一条路：家长
          // 在错题本列表点「✅ 已掌握」。想「别看已经会的」用正确数筛选就行。
          // 阅读理解开放题例外 —— 不收（2026-11-24 家长要求）：这类题连着整篇
          // 原文才有意义，错题重练时孤立地刷一道问句没价值，纸上重做才对症。
          if (earned < q.marks && q.section !== "comprehension_oeq") {
            db.prepare("UPDATE epaper_questions SET in_mistake_bank = 1 WHERE id = ?").run(q.id);
          }
          // 与人工批改统一：满分 → 正确数 +1，否则归零（重错之前攒的不作数）。
          // 只在本次复核改变了结论时动手（首次复核，或满分与否被翻案），
          // 重复提交同一判定不重复计数。满分用扣分后的 earned 判断，
          // 和上面入本同一口径（lift_zero/simplify/tense 都算进来）。
          const nowFullMarks = earned >= q.marks;
          if (!alreadyReviewed || nowFullMarks !== (prev >= q.marks)) {
            if (nowFullMarks) db.prepare("UPDATE epaper_questions SET correct_count = correct_count + 1 WHERE id = ?").run(q.id);
            else db.prepare("UPDATE epaper_questions SET correct_count = 0 WHERE id = ?").run(q.id);
          }
        } else if (typeof entry.finalCorrect === "boolean") {
          // objective: a pure correction to what submit already counted once —
          // attempts never changes here, only score_total's delta and the
          // mistake-bank flag.
          const prev = item.final_correct ? q.marks : 0;
          const now = entry.finalCorrect ? q.marks : 0;
          db.prepare("UPDATE epaper_session_items SET final_correct = ? WHERE id = ?")
            .run(entry.finalCorrect ? 1 : 0, itemId);
          db.prepare("UPDATE epaper_questions SET score_total = score_total + ? WHERE id = ?")
            .run(now - prev, q.id);
          // 和阅读理解、人工批改同一条规矩：判错 → 入错题本 + 正确数归零；
          // 判对（把自动误判翻案回来）→ 正确数从归零后的状态重新 +1 起攒。
          // 错题本移出只由家长在错题本管理页点「✅ 已掌握」控制。
          if (!entry.finalCorrect) {
            db.prepare("UPDATE epaper_questions SET in_mistake_bank = 1, correct_count = 0 WHERE id = ?").run(q.id);
          } else if (entry.finalCorrect !== !!item.final_correct) {
            db.prepare("UPDATE epaper_questions SET correct_count = correct_count + 1 WHERE id = ?").run(q.id);
          }
        }
      }

      const { marksTotal, scoreEarned } = epaperComputeScore(db, sessionId);
      db.prepare(`UPDATE epaper_sessions SET status = 'reviewed', reviewed_at = datetime('now'),
        score_earned = ?, marks_total = ? WHERE id = ?`).run(scoreEarned, marksTotal, sessionId);
      return sendJSON(200, { ok: true, scoreEarned, marksTotal });
    }

    // --- clear (or set) a question's 错题本 membership (admin only) ------------
    const epaperQuestionMatch = pathname.match(/^\/api\/epaper\/questions\/(\d+)$/);
    if (epaperQuestionMatch && method === "PATCH") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const body = await readBody(req);
      if (typeof body.inMistakeBank !== "boolean") {
        return sendJSON(400, { error: "inMistakeBank (boolean) is required" });
      }
      const info = db.prepare("UPDATE epaper_questions SET in_mistake_bank = ? WHERE id = ?")
        .run(body.inMistakeBank ? 1 : 0, Number(epaperQuestionMatch[1]));
      if (!info.changes) return sendJSON(404, { error: "question not found" });
      return sendJSON(200, { ok: true });
    }

    // --- delete a session record (admin) ----------------------------------------
    if (epaperSessDetail && method === "DELETE") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const id = Number(epaperSessDetail[1]);
      const items = db.prepare("SELECT id FROM epaper_session_items WHERE session_id = ?").all(id);
      for (const it of items) {
        db.prepare("DELETE FROM epaper_item_points WHERE item_id = ?").run(it.id);
      }
      db.prepare("DELETE FROM epaper_session_items WHERE session_id = ?").run(id);
      const info = db.prepare("DELETE FROM epaper_sessions WHERE id = ?").run(id);
      if (!info.changes) return sendJSON(404, { error: "session not found" });
      return sendJSON(200, { ok: true });
    }

    // Also browse the bank directly (admin), mirroring GET /api/science/questions —
    // needed by the mistake-bank management tab, and (via paperKey) the admin
    // paper-preview dialog, which renders a whole paper read-only for a parent
    // to check content before assigning it — same paper_seq order and the same
    // shared-passage grouping the macOS runner applies, so what a parent sees
    // here matches what the kid sees exactly.
    // 打印讲义：句子改写 + 阅读理解（孩子做完线上题后自动下载去打印）
    if (method === "GET" && pathname === "/api/epaper/handout") {
      // 孩子端也能下载（做完题自动取讲义），所以 admin / kid 两种 PIN 都放行
      const ok = req.headers["x-admin-pin"] === ADMIN_PIN || req.headers["x-kid-pin"] === KID_PIN;
      if (!ok) return sendJSON(401, { error: "pin required" });
      const paperKey = (url.searchParams.get("paperKey") || "").replace(/[^a-zA-Z0-9_-]/g, "");
      if (!paperKey) return sendJSON(400, { error: "paperKey required" });
      let buf = null;
      try { buf = await ensureEpaperHandout(db, paperKey); }
      catch (err) { console.error(`[kid-reminder] handout render failed (${paperKey}): ${err.message}`); }
      if (!buf) return sendJSON(404, { error: "no handout for this paper" });
      res.writeHead(200, {
        "Content-Type": "application/pdf",
        "Content-Disposition": `attachment; filename="${paperKey}-synthesis-comprehension.pdf"`,
        "Content-Length": buf.length,
        "Cache-Control": "no-store",
      });
      return res.end(buf);
    }

    if (method === "GET" && pathname === "/api/epaper/answers") {
      if (req.headers["x-admin-pin"] !== ADMIN_PIN) return sendJSON(401, { error: "admin pin required" });
      const paperKey = (url.searchParams.get("paperKey") || "").replace(/[^a-zA-Z0-9_-]/g, "");
      if (!paperKey) return sendJSON(400, { error: "paperKey required" });
      const r = await epaperBuildAnswerKey(db, paperKey);
      if (r.error) return sendJSON(r.status || 400, { error: r.error });
      return sendJSON(200, r);
    }

    if (method === "POST" && pathname === "/api/epaper/answers") {
      if (req.headers["x-admin-pin"] !== ADMIN_PIN) return sendJSON(401, { error: "admin pin required" });
      const body = await readBody(req);
      const paperKey = String(body.paperKey || "").replace(/[^a-zA-Z0-9_-]/g, "");
      if (!paperKey) return sendJSON(400, { error: "paperKey required" });
      if (epaperAiInFlight.has(paperKey)) return sendJSON(409, { error: "这份卷的解析正在生成，稍等一下" });
      const p = (async () => {
        try { return await epaperBuildAnswerKey(db, paperKey, { generate: true, force: !!body.force }); }
        finally { epaperAiInFlight.delete(paperKey); }
      })();
      epaperAiInFlight.set(paperKey, p);
      try {
        const r = await p;
        if (r.error) return sendJSON(r.status || 400, { error: r.error });
        return sendJSON(200, r);
      } catch (err) {
        console.error(`[kid-reminder] answers generate failed (${paperKey}): ${err.message}`);
        return sendJSON(502, { error: err.message });
      }
    }

    // 人工批改纸面题（句子改写）：家长对着纸上的作答在网页判对/错。
    // 判错 → 进错题本 + correct_count 归零 —— 已在错题本里的同样归零：重错的题
    // 之前攒的正确数不作数（2026-11-24 家长要求）；判对 → correct_count +1。
    // 错题本依然 sticky，移出只在错题本管理页手动来。
    if (method === "POST" && pathname === "/api/epaper/answers/grade") {
      if (req.headers["x-admin-pin"] !== ADMIN_PIN) return sendJSON(401, { error: "admin pin required" });
      const body = await readBody(req);
      const q = db.prepare(
        "SELECT id, section, paper_key, paper_seq, in_mistake_bank, correct_count FROM epaper_questions WHERE id = ?"
      ).get(Number(body.questionId));
      if (!q) return sendJSON(404, { error: "question not found" });
      if (q.section !== "synthesis") return sendJSON(400, { error: "只有句子改写题在这里人工批改" });
      const verdict = body.verdict === "wrong" ? "wrong" : body.verdict === "correct" ? "correct" : "";
      if (!verdict) return sendJSON(400, { error: "verdict 必须是 correct 或 wrong" });
      let cc = q.correct_count, bank = q.in_mistake_bank, note;
      if (verdict === "wrong") {
        cc = 0; bank = 1;
        note = q.in_mistake_bank ? "重错 —— 已在错题本，正确数归零" : "已加入错题本，正确数归零";
      } else {
        cc = q.correct_count + 1;
        note = `已记答对，正确数 +1（当前 ${cc}）`;
      }
      db.prepare("UPDATE epaper_questions SET manual_verdict = ?, correct_count = ?, in_mistake_bank = ? WHERE id = ?")
        .run(verdict, cc, bank, q.id);
      console.log(`[kid-reminder] manual grade ${q.paper_key}#${q.paper_seq}: ${verdict}`);
      return sendJSON(200, { ok: true, verdict, correctCount: cc, inMistakeBank: !!bank, note });
    }

    if (method === "GET" && pathname === "/api/epaper/questions") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      if (!isAdmin) return sendJSON(401, { error: "admin pin required" });
      const f = epaperQuestionFilters(url);
      const paperKey = f.paperKey, mistakeOnly = f.mistakeOnly;
      const clauses = f.clauses.slice(), args = f.args.slice();
      const limit = Math.min(200, Math.max(1, parseInt(url.searchParams.get("limit") || (paperKey ? "100" : "50"), 10)));
      const where = clauses.length ? `WHERE ${clauses.join(" AND ")}` : "";
      const total = db.prepare(`SELECT COUNT(*) n FROM epaper_questions ${where}`).get(...args).n;
      // Dropdown options for the mistake-bank filter bar: what is actually in the
      // bank right now, not every paper ever imported.
      const facets = mistakeOnly ? {
        papers: db.prepare(`
          SELECT paper_key AS paperKey, school, year, COUNT(*) n FROM epaper_questions
           WHERE in_mistake_bank = 1 GROUP BY paper_key ORDER BY year DESC, school ASC`).all(),
        sections: db.prepare(`
          SELECT section, COUNT(*) n FROM epaper_questions
           WHERE in_mistake_bank = 1 GROUP BY section`).all(),
      } : null;
      const rows = db.prepare(
        `SELECT * FROM epaper_questions ${where} ORDER BY paper_key, paper_seq LIMIT ?`
      ).all(...args, limit);
      const questions = rows.map((q) => {
        let points = null;
        if (q.question_type === "oeq") {
          points = db.prepare(`
            SELECT id AS markPointId, seq, point_kind AS pointKind, description, keywords
              FROM epaper_mark_points WHERE question_id = ? ORDER BY seq`).all(q.id);
        }
        return { ...q, options: q.options ? JSON.parse(q.options) : null, points };
      });
      return sendJSON(200, { total, questions, facets });
    }

    // ================================================== 奥数专区 (Math Olympiad) ==
    // 孩子做错的奥数题：家长（或离线导入工具）录题，孩子在 mac app 里重做。
    // 只有两种题型 —— 选择题 (mcq) 和填空题 (fill_blank)，都机器判分，答完立刻
    // 回显对错 + 正确答案 + 解析（走 english 模块那套即时反馈，不是 epaper 的
    // "提交不告诉结果"，因为奥数题没有"看答案抄下一题"的作弊面：一题一张草稿）。
    // 抽题永远按 correct_count 升序 —— 家长 2026-12-01 明确要的就是这个。

    // --- 配图（tools/math-olympiad 从 PDF 裁出来的图）------------------------
    if (method === "GET" && pathname.startsWith("/math-images/")) {
      const file = path.basename(pathname);
      const full = path.join(MATH_IMAGES_DIR, file);
      // PDFs ride the same route so a parent can open a printed drill pack on the
      // phone and print / AirDrop / save it from the browser's own file viewer.
      const MIME = { png: "image/png", webp: "image/webp", gif: "image/gif", jpg: "image/jpeg",
                     jpeg: "image/jpeg", pdf: "application/pdf" };
      const m = /^[\w.-]+\.(png|jpg|jpeg|webp|gif|pdf)$/i.exec(file);
      if (!full.startsWith(MATH_IMAGES_DIR) || !m || !fs.existsSync(full)) {
        return sendJSON(404, { error: "file not found" });
      }
      const data = fs.readFileSync(full);
      const ext = m[1].toLowerCase();
      const head = {
        "Content-Type": MIME[ext],
        "Content-Length": data.length,
        "Cache-Control": "public, max-age=86400",
      };
      if (ext === "pdf") head["Content-Disposition"] = `inline; filename="${file}"`;
      res.writeHead(200, head);
      return res.end(data);
    }



    // --- 问 Qwen（本机 omlx 上的 qwen38-flash-next，带视觉）-----------------
    // 家长和孩子看题时随手提问：文字 + 可选的题目裁图一起发给模型，所以它看到的
    // 就是卷子上那张图，不是转述。enable_thinking:false 是必须的 —— 这模型开着思考
    // 会把整个 token 预算吃在 reasoning_content 里，正文空着，网页上等十几秒没反应。
    // 限流很轻（每个 IP 每分钟 12 次），够用又不让孩子刷屏把 Studio 占满。
    if (method === "POST" && pathname === "/drills/api/ask") {
      const rl = askRate(clientIP(req));
      if (!rl.ok) {
        return sendJSON(429, { error: `问太快了，等 ${rl.wait} 秒再问`, retryAfter: rl.wait });
      }
      let body;
      try { body = await readBody(req); } catch { return sendJSON(400, { error: "body 不是合法 JSON" }); }
      const q = String(body.q || "").trim().slice(0, 1200);
      if (!q) return sendJSON(400, { error: "先写一句要问什么" });
      const msgs = [{ role: "system", content:
        "You are a maths tutor for a 12-year-old in a Singapore olympiad camp. Work the way a " +
        "teacher's board does: clever arithmetic in short lines that a child can copy onto paper, " +
        "never computer enumeration or 'try every case'. Say why each line is allowed in a few " +
        "words. If the question is in Chinese, answer in Chinese; English question, English answer. " +
        "End with a line of the form: Answer: <value>" }];
      for (const h of (Array.isArray(body.history) ? body.history.slice(-6) : [])) {
        const role = h && (h.role === "assistant" || h.role === "user") ? h.role : null;
        const content = String((h && h.content) || "").slice(0, 1200);
        if (role && content) msgs.push({ role, content });
      }
      let imgName = null;
      const parts = [{ type: "text", text: q }];
      if (body.image) {
        const f = path.basename(String(body.image));
        if (!/^[\w.-]+\.(png|jpe?g|webp)$/i.test(f)) return sendJSON(400, { error: "图片名不对" });
        const full = path.join(MATH_IMAGES_DIR, f);
        if (full.startsWith(MATH_IMAGES_DIR) && fs.existsSync(full)) {
          parts.push({ type: "image_url", image_url: {
            url: `data:image/${path.extname(f).slice(1).toLowerCase().replace("jpg", "jpeg")};base64,` +
                 fs.readFileSync(full).toString("base64") } });
          imgName = f;
        }
      }
      msgs.push({ role: "user", content: parts });
      const t0 = Date.now();
      try {
        const res = await fetch(`${STUDIO_URL}/v1/chat/completions`, {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${STUDIO_KEY}` },
          body: JSON.stringify({ model: QWEN_MODEL, messages: msgs, temperature: 0.3,
                                 max_tokens: 1200, chat_template_kwargs: { enable_thinking: false } }),
          signal: AbortSignal.timeout(90000),
        });
        const d = await res.json().catch(() => ({}));
        const text = ((d.choices && d.choices[0] && d.choices[0].message) || {}).content || "";
        if (!res.ok || !text.trim()) {
          const why = (d.error && (d.error.message || d.error)) || d.detail || `HTTP ${res.status}`;
          return sendJSON(502, { error: "Qwen 没给出正文：" + String(why).slice(0, 200), ms: Date.now() - t0 });
        }
        return sendJSON(200, { answer: text.trim(), model: QWEN_MODEL, ms: Date.now() - t0,
                               tokens: (d.usage || {}).total_tokens || 0, image: imgName });
      } catch (e) {
        return sendJSON(502, { error: "叫不动本机 Qwen：" + (e.message || String(e)), ms: Date.now() - t0 });
      }
    }

    // --- 错题分册下载站（tools/math-olympiad 生成，见 drills/index.html）----
    // 家长要的是"手机上点开就能下载打印"，所以这里只做最朴素的静态托管：
    // 目录锁死在 drills/，扩展名白名单，PDF 用 inline 让浏览器直接预览。
    if (method === "GET" && (pathname === "/drills" || pathname === "/drills/" || pathname.startsWith("/drills/"))) {
      let file = pathname.replace(/^\/drills\/?/, "") || "index.html";
      if (!/^[\w./-]+$/.test(file) || file.includes("..")) {
        return sendJSON(400, { error: "bad file name" });
      }
      let full = path.join(DRILLS_DIR, file);
      if (!full.startsWith(DRILLS_DIR) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) {
        full = path.join(DRILLS_DIR, path.basename(file));
      }
      const MIME2 = { html: "text/html; charset=utf-8", pdf: "application/pdf", png: "image/png",
                      css: "text/css; charset=utf-8", js: "text/javascript; charset=utf-8",
                      json: "application/json; charset=utf-8" };
      const m2 = /^([\w.-]+)\.(html|pdf|png|css|js|json)$/i.exec(path.basename(full));
      if (!full.startsWith(DRILLS_DIR) || !m2 || !fs.existsSync(full)) {
        return sendJSON(404, { error: "file not found", hint: "GET /drills/ 是索引页" });
      }
      const data2 = fs.readFileSync(full);
      const ext2 = m2[2].toLowerCase();
      const head2 = { "Content-Type": MIME2[ext2], "Content-Length": data2.length };
      if (ext2 === "pdf") head2["Content-Disposition"] = `inline; filename="${path.basename(full)}"`;
      else head2["Cache-Control"] = "no-cache";
      res.writeHead(200, head2);
      return res.end(data2);
    }

    // 一道题进库前的统一校验 + 归一。PATCH 时把当前行的值补进来再验，
    // 这样单独改选项或单独改答案都不会绕过 MCQ 的键校验。
    function mathValidateQuestion(body, cur = {}) {
      const type = body.type !== undefined
        ? (["mcq", "fill_blank"].includes(body.type) ? body.type : null)
        : (cur.type !== undefined ? cur.type : null);
      if (!type) return { error: "type must be 'mcq' or 'fill_blank'" };
      const prompt = body.prompt !== undefined ? String(body.prompt).trim() : (cur.prompt ?? "");
      if (!prompt) return { error: "prompt (题干) is required" };
      let correctAnswer = body.correctAnswer !== undefined
        ? String(body.correctAnswer).trim()
        : (cur.correct_answer ?? "");
      const image = body.image !== undefined ? path.basename(String(body.image).trim()) : (cur.image ?? "");
      const answerImage = body.answerImage !== undefined
        ? path.basename(String(body.answerImage).trim())
        : (cur.answer_image ?? "");
      // 裁图导入的题，答案就是老师那张手写图，文字答案可以留空 —— 孩子是对着图
      // 自评的，不填答案不影响做题；但后台列表里没答案可读，所以能填就填。
      if (!correctAnswer && !answerImage) return { error: "correctAnswer (正确答案) 和 answerImage (答案图) 至少要有一个" };
      let options = cur.options ? JSON.parse(cur.options) : null;
      if (body.options !== undefined) {
        options = Array.isArray(body.options) ? body.options.map((o) => String(o).trim()).filter(Boolean) : null;
      }
      if (type === "mcq") {
        if (!Array.isArray(options) || options.length < 2) {
          return { error: "选择题至少要有 2 个选项" };
        }
        if (correctAnswer) {
          const coerced = coerceMcqAnswer(options, correctAnswer);
          if (coerced === null) {
            return { error: `正确答案 ${JSON.stringify(correctAnswer)} 不在选项里 —— 填选项原文或它的字母 A–E` };
          }
          correctAnswer = coerced;
        }
      } else {
        // 填空题的选项一律丢掉，免得界面上删了一半的选项还留在库里。
        options = null;
      }
      const difficulty = body.difficulty !== undefined
        ? Math.max(1, Math.min(5, parseInt(body.difficulty, 10) || 3))
        : (cur.difficulty ?? 3);
      return {
        ok: true,
        fields: {
          type,
          prompt,
          options,
          correctAnswer,
          topic: body.topic !== undefined ? String(body.topic).trim() : (cur.topic ?? ""),
          explanation: body.explanation !== undefined ? String(body.explanation).trim() : (cur.explanation ?? ""),
          image,
          answerImage,
          marks: body.marks !== undefined ? Math.max(1, Math.min(20, parseInt(body.marks, 10) || 1)) : (cur.marks ?? 1),
          difficulty,
          source: body.source !== undefined ? String(body.source).trim() || "manual" : (cur.source ?? "manual"),
          sourceRef: body.sourceRef !== undefined ? String(body.sourceRef).trim() : (cur.source_ref ?? ""),
          needsReview: body.needsReview !== undefined ? (body.needsReview ? 1 : 0) : (cur.needs_review ?? 0),
        },
      };
    }

    const mathRow = (r) => ({
      ...r,
      options: r.options ? JSON.parse(r.options) : null,
      in_mistake_bank: !!r.in_mistake_bank,
      needs_review: !!r.needs_review,
      // 录题的输入口是 camelCase（correctAnswer / answerImage / sourceRef …），
      // 返回也照样给一份 camelCase，省得前端一会儿 answer_image 一会儿 answerImage。
      // snake_case 那份原样留着，已有的 curl 和后台脚本还在读它。
      correctAnswer: r.correct_answer,
      answerImage: r.answer_image,
      sourceRef: r.source_ref,
      correctCount: r.correct_count,
      wrongCount: r.wrong_count,
      wrongStreak: r.wrong_streak,
      lastResult: r.last_result,
      lastAttemptedAt: r.last_attempted_at,
      lastWrongAt: r.last_wrong_at,
      inMistakeBank: !!r.in_mistake_bank,
      needsReview: !!r.needs_review,
      createdAt: r.created_at,
    });

    // 题库浏览。筛选题型/知识点/难度/是否在轮换里，附 facet 计数给筛选条用。
    if (method === "GET" && pathname === "/api/math/questions") {
      if (req.headers["x-admin-pin"] !== ADMIN_PIN) return sendJSON(401, { error: "admin pin required" });
      const search = (url.searchParams.get("search") || "").trim();
      const type = url.searchParams.get("type") || "";
      const topic = url.searchParams.get("topic") || "";
      const difficulty = url.searchParams.get("difficulty") || "";
      const bank = url.searchParams.get("mistakeBank");           // "1" 在轮换 / "0" 已移出 / "" 全部
      const review = url.searchParams.get("review");               // "1" = 只看答案待核对的
      const limit = Math.max(1, Math.min(200, parseInt(url.searchParams.get("limit") || "50", 10) || 50));
      const offset = Math.max(0, parseInt(url.searchParams.get("offset") || "0", 10) || 0);
      const clauses = [];
      const args = [];
      if (search) {
        clauses.push("(prompt LIKE ? OR correct_answer LIKE ? OR explanation LIKE ? OR topic LIKE ? OR source LIKE ? OR source_ref LIKE ?)");
        const like = `%${search}%`;
        args.push(like, like, like, like, like, like);
      }
      if (type) { clauses.push("type = ?"); args.push(type); }
      if (topic) { clauses.push("topic = ?"); args.push(topic); }
      if (difficulty) { clauses.push("difficulty = ?"); args.push(parseInt(difficulty, 10) || 3); }
      if (bank === "1" || bank === "0") { clauses.push("in_mistake_bank = ?"); args.push(bank === "1" ? 1 : 0); }
      if (review === "1") clauses.push("needs_review = 1");
      const where = clauses.length ? `WHERE ${clauses.join(" AND ")}` : "";
      const total = db.prepare(`SELECT COUNT(*) n FROM math_questions ${where}`).get(...args).n;
      // 正确数为 0 = 一次都没答对过（和 /api/english/questions 的 zeroCount 同义），
      // 跟着当前筛选走，所以选了「行程问题」后这个数只数行程问题。
      const zeroCount = db.prepare(
        `SELECT COUNT(*) n FROM math_questions ${clauses.length ? where + " AND" : "WHERE"} correct_count = 0`
      ).get(...args).n;
      const needsReview = db.prepare(
        `SELECT COUNT(*) n FROM math_questions ${clauses.length ? where + " AND" : "WHERE"} needs_review = 1`
      ).get(...args).n;
      const topics = db.prepare(
        `SELECT topic, COUNT(*) n FROM math_questions WHERE topic <> '' GROUP BY topic ORDER BY n DESC, topic ASC`
      ).all();
      const rows = db.prepare(
        `SELECT * FROM math_questions ${where} ORDER BY correct_count ASC, wrong_count DESC, id DESC LIMIT ? OFFSET ?`
      ).all(...args, limit, offset);
      return sendJSON(200, {
        total, zeroCount, needsReview, limit, offset, topics,
        questions: rows.map(mathRow),
      });
    }

    // 单题录入（后台表单 / mac app 的"记一道错题"）
    if (method === "POST" && pathname === "/api/math/questions") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const body = await readBody(req);
      const v = mathValidateQuestion(body, { source: isKid && !isAdmin ? "kid" : "manual" });
      if (v.error) return sendJSON(400, { error: v.error });
      const f = v.fields;
      let info;
      try {
        info = db.prepare(
          `INSERT INTO math_questions (type, topic, difficulty, prompt, options, correct_answer, explanation,
                                       image, answer_image, marks, source, source_ref, needs_review)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
        ).run(f.type, f.topic, f.difficulty, f.prompt, f.options ? JSON.stringify(f.options) : null,
              f.correctAnswer, f.explanation, f.image, f.answerImage, f.marks, f.source, f.sourceRef, f.needsReview);
      } catch (e) {
        if (/UNIQUE/i.test(e.message)) return sendJSON(409, { error: `来源编号 ${f.sourceRef} 已经导入过了` });
        throw e;
      }
      return sendJSON(201, { id: Number(info.lastInsertRowid) });
    }

    // 批量导入（PDF 解析工具用这个；后台的「批量粘贴」也走这里）。
    // 带 sourceRef 的题按它 upsert：重跑一次导入不会出重复题，也不会把孩子
    // 已经攒下的 correct_count 抹掉。
    if (method === "POST" && pathname === "/api/math/questions/batch") {
      const isAdmin = req.headers["x-admin-pin"] === ADMIN_PIN;
      const isKid = req.headers["x-kid-pin"] === KID_PIN;
      if (!isAdmin && !isKid) return sendJSON(401, { error: "admin or kid pin required" });
      const body = await readBody(req);
      const items = Array.isArray(body.questions) ? body.questions : null;
      if (!items || !items.length) return sendJSON(400, { error: "questions[] (题目数组) is required" });
      if (items.length > 500) return sendJSON(400, { error: "一次最多 500 题" });
      const dryRun = !!body.dryRun;
      const added = [];
      const updated = [];
      const errors = [];
      items.forEach((item, i) => {
        const v = mathValidateQuestion(item, { source: "pdf-import" });
        if (v.error) {
          errors.push({ index: i, label: item && (item.sourceRef || item.prompt) ? String(item.sourceRef || item.prompt).slice(0, 60) : `#${i + 1}`, error: v.error });
          return;
        }
        const f = v.fields;
        const sourceRef = f.sourceRef || `paste-${Date.now()}-${i}`;
        // 空跑也要查一次「这道题在不在库里」，只是不落笔。原先这行 dryRun 直接 return，
        // 于是空跑永远报「新增 N」，真跑下去才发现是覆盖更新 —— 一个只会说「要新增」的
        // 试跑，等于没有预报。
        const cur = f.sourceRef ? db.prepare("SELECT * FROM math_questions WHERE source_ref = ?").get(f.sourceRef) : null;
        if (dryRun) {
          (cur ? updated : added).push({ id: cur ? cur.id : undefined, sourceRef, willOverwrite: !!cur });
          return;
        }
        if (cur) {
          db.prepare(
            `UPDATE math_questions SET type = ?, topic = ?, difficulty = ?, prompt = ?, options = ?,
                    correct_answer = COALESCE(NULLIF(?, ''), correct_answer),
                    explanation = ?, image = ?,
                    answer_image = COALESCE(NULLIF(?, ''), answer_image),
                    marks = ?, source = ?, needs_review = ?
             WHERE id = ?`
          ).run(f.type, f.topic, f.difficulty, f.prompt, f.options ? JSON.stringify(f.options) : null,
                f.correctAnswer, f.explanation, f.image, f.answerImage, f.marks, f.source || "pdf-import",
                f.needsReview, cur.id);
          updated.push({ id: cur.id, sourceRef: f.sourceRef });
        } else {
          const info = db.prepare(
            `INSERT INTO math_questions (type, topic, difficulty, prompt, options, correct_answer, explanation,
                                         image, answer_image, marks, source, source_ref, needs_review)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
          ).run(f.type, f.topic, f.difficulty, f.prompt, f.options ? JSON.stringify(f.options) : null,
                f.correctAnswer, f.explanation, f.image, f.answerImage, f.marks, f.source || "pdf-import",
                sourceRef, f.needsReview);
          added.push({ id: Number(info.lastInsertRowid), sourceRef });
        }
      });
      console.log(`[kid-reminder] math import: +${added.length} 新题, ~${updated.length} 更新, ${errors.length} 条被拒${dryRun ? "（dryRun，未落库）" : ""}`);
      return sendJSON(200, { added: added.length, updated: updated.length, rejected: errors.length, addedIds: added, updatedIds: updated, errors });
    }

    // 知识点计数（app 的筛选条 + 后台的 chip 行都读它）
    if (method === "GET" && pathname === "/api/math/topics") {
      const ok = req.headers["x-admin-pin"] === ADMIN_PIN || req.headers["x-kid-pin"] === KID_PIN;
      if (!ok) return sendJSON(401, { error: "pin required" });
      const bankOnly = url.searchParams.get("bankOnly") !== "0";
      const where = bankOnly ? "WHERE in_mistake_bank = 1" : "";
      const topics = db.prepare(
        `SELECT topic, COUNT(*) AS total,
                SUM(CASE WHEN correct_count = 0 THEN 1 ELSE 0 END) AS neverRight,
                SUM(attempts) AS attempts
           FROM math_questions ${where ? where + " AND" : "WHERE"} topic <> '' GROUP BY topic ORDER BY total DESC, topic ASC`
      ).all();
      const t = db.prepare(
        `SELECT COUNT(*) AS total,
                SUM(in_mistake_bank) AS inBank,
                SUM(CASE WHEN correct_count = 0 THEN 1 ELSE 0 END) AS neverRight,
                SUM(needs_review) AS needsReview,
                SUM(CASE WHEN type = 'mcq' THEN 1 ELSE 0 END) AS mcq,
                SUM(CASE WHEN type = 'fill_blank' THEN 1 ELSE 0 END) AS fillBlank
           FROM math_questions`
      ).get();
      const lastSession = db.prepare(
        "SELECT id, label, score_earned AS scoreEarned, marks_total AS marksTotal, completed_at AS completedAt FROM math_sessions WHERE status = 'reviewed' ORDER BY id DESC LIMIT 1"
      ).get() || null;
      // 有没有做了一半的场次：练习历史那个接口只给家长（要 admin pin），孩子在
      // app 里想知道「上次那组还剩几题」就只能开一场，一开就把这一档续上了。
      // 所以这里顺手带上，首页可以先把「继续上次」显示出来。
      const open = db.prepare(
        "SELECT id, mode, topic, label, created_at AS createdAt FROM math_sessions WHERE status = 'in_progress' ORDER BY id DESC LIMIT 1"
      ).get();
      let openSession = null;
      if (open) {
        const st = db.prepare(
          `SELECT COUNT(*) AS total,
                  COALESCE(SUM(final_correct IS NOT NULL), 0) AS answered,
                  COALESCE(SUM(final_correct), 0) AS correct
             FROM math_session_items WHERE session_id = ?`
        ).get(open.id);
        openSession = { ...open, total: st.total, answered: st.answered, correct: st.correct };
      }
      return sendJSON(200, { total: t.total || 0, inBank: t.inBank || 0, neverRight: t.neverRight || 0, needsReview: t.needsReview || 0, mcq: t.mcq || 0, fillBlank: t.fillBlank || 0, topics, lastSession, openSession });
    }

    // --- 练习会话 ------------------------------------------------------------
    // 抽题：correct_count 升序（"按正确数最低的抽"），同分再按连错次数倒序，
    // 再同则随机，免得每次都是同一批顺序。
    if (method === "POST" && pathname === "/api/math/sessions") {
      const body0 = await readBody(req).catch(() => ({}));
      // 断点续做：孩子中途退出（关窗口、切去写作业）再进来，不该重新抽一批把刚才
      // 想到的题丢掉。但**明确点名**要哪个知识点/哪种抽法时不能乱续 —— 不然在
      // 「行程问题」里做了一半，点「数量关系」却把行程问题那半场上来，很莫名。
      // 所以：带 mode/topic 的请求只续那一档；裸请求（app 的「继续练习」）续最近一场。
      const explicit = body0 && (body0.mode !== undefined || body0.topic !== undefined);
      const wantMode = ["weakest", "topic", "all"].includes(body0 && body0.mode) ? body0.mode : "weakest";
      const wantTopic = String((body0 && body0.topic) || "").trim();
      const resume = db.prepare(
        `SELECT * FROM math_sessions WHERE status = 'in_progress'
           AND (? = 0 OR (mode = ? AND topic = ?))
          ORDER BY id DESC LIMIT 1`
      ).get(explicit ? 1 : 0, wantMode, wantTopic);
      if (resume) {
        const items = db.prepare(
          `SELECT msi.id AS itemId, msi.seq, msi.final_correct AS finalCorrect, mq.id AS questionId,
                  mq.type, mq.topic, mq.difficulty, mq.prompt, mq.options, mq.image, mq.marks,
                  mq.correct_answer AS correctAnswer, mq.explanation,
                  mq.answer_image AS answerImage
             FROM math_session_items msi JOIN math_questions mq ON mq.id = msi.question_id
            WHERE msi.session_id = ? ORDER BY msi.seq`
        ).all(resume.id).map((it) => ({
          ...it,
          // final_correct 在库里是 SQLite 的 0/1，直接吐出去是数字不是布尔：Swift 的
          // Codable 把数字喂给 Bool? 会整条解码失败（mac app 那边实测），所以在这里
          // 归成真 JSON 布尔，未作答仍是 null。
          finalCorrect: it.finalCorrect === null ? null : it.finalCorrect === 1,
          options: it.options ? JSON.parse(it.options) : null,
          answered: it.finalCorrect !== null,
        }));
        if (items.length) return sendJSON(200, { sessionId: resume.id, resumed: true, mode: resume.mode, topic: resume.topic, label: resume.label, items });
      }
      const body = body0;
      const mode = wantMode;
      const topic = wantTopic;
      if (mode === "topic" && !topic) return sendJSON(400, { error: "topic is required when mode = 'topic'" });
      const cap = getSetting("math.drill.limit");
      const want = Math.max(1, Math.min(100, parseInt(body.limit, 10) || cap));
      const clauses = [];
      const args = [];
      // mode=all = 连家长移出的题也一起做（想通刷一遍时用）；weakest/topic 只在轮换里抽。
      if (mode !== "all") clauses.push("in_mistake_bank = 1");
      if (mode === "topic") { clauses.push("topic = ?"); args.push(topic); }
      const where = clauses.length ? `WHERE ${clauses.join(" AND ")}` : "";
      const pool = db.prepare(
        `SELECT id FROM math_questions ${where}
          ORDER BY correct_count ASC, RANDOM() LIMIT ?`
      ).all(...args, want * 3).map((r) => r.id);
      if (!pool.length) {
        return sendJSON(400, { error: mode === "topic" ? `「${topic}」里还没有题` : "奥数题库是空的，先在后台录几道错题" });
      }
      const ids = pool.slice(0, want);   // oversample-then-shuffle，同 science 的做法
      // 标签原样显示在孩子界面上，抽法不同就得写不同的话（以前 mode=all 也写
      // 「最弱优先」，孩子看到的名目和实际抽法不符）。
      const how = mode === "topic" ? topic : mode === "all" ? "全部重做（含已移出）" : "最弱优先";
      const label = `奥数 · ${how} · ${ids.length} 题`;
      const info = db.prepare("INSERT INTO math_sessions (mode, topic, label) VALUES (?, ?, ?)").run(mode, topic, label);
      const sessionId = Number(info.lastInsertRowid);
      const ins = db.prepare("INSERT INTO math_session_items (session_id, question_id, seq) VALUES (?, ?, ?)");
      ids.forEach((qid, i) => ins.run(sessionId, qid, i + 1));
      const items = db.prepare(
        `SELECT msi.id AS itemId, msi.seq, mq.id AS questionId, mq.type, mq.topic, mq.difficulty,
                mq.prompt, mq.options, mq.image, mq.marks,
                  mq.correct_answer AS correctAnswer, mq.explanation,
                  mq.answer_image AS answerImage
           FROM math_session_items msi JOIN math_questions mq ON mq.id = msi.question_id
          WHERE msi.session_id = ? ORDER BY msi.seq`
      ).all(sessionId).map((it) => ({
        ...it, finalCorrect: null, options: it.options ? JSON.parse(it.options) : null, answered: false,
      }));
      return sendJSON(201, { sessionId, resumed: false, mode, topic, label, items });
    }

    const mathSubmitMatch = pathname.match(/^\/api\/math\/sessions\/(\d+)\/items\/(\d+)\/submit$/);
    if (mathSubmitMatch) {
      const sessionId = Number(mathSubmitMatch[1]);
      const itemId = Number(mathSubmitMatch[2]);
      const item = db.prepare(
        `SELECT msi.*, mq.type, mq.prompt, mq.options, mq.correct_answer, mq.explanation,
                mq.marks, mq.topic, mq.difficulty, mq.correct_count, mq.wrong_streak
           FROM math_session_items msi JOIN math_questions mq ON mq.id = msi.question_id
          WHERE msi.id = ? AND msi.session_id = ?`
      ).get(itemId, sessionId);
      if (!item) return sendJSON(404, { error: "item not found" });
      const body = await readBody(req);
      const answer = String(body.answer == null ? "" : body.answer).trim();
      if (!answer) return sendJSON(400, { error: "answer is required" });
      const options = item.options ? JSON.parse(item.options) : null;
      // 选择题：孩子在 app 里点的是整条选项文本，手打时也可能只打个 "C"。
      const correct = mathAnswerMatches(answer, item.correct_answer, item.type === "mcq" ? options : null);
      if (item.final_correct === null) {
        db.prepare("UPDATE math_session_items SET answer = ?, auto_correct = ?, final_correct = ? WHERE id = ?")
          .run(answer, correct ? 1 : 0, correct ? 1 : 0, itemId);
        // 答错【不动】correct_count —— 家长 2026-12-04：「错误就不扣正确数就好了呀」。
        // 原来错了 -1（下限 0），于是做对过一次、后来一次手滑就掉回最前面重抽，惩罚
        // 落在已经会了的题上。连错数照旧单独累加、答对即归零，只是它不参与抽题排序。
        // MAX(0, …) 留着：万一以后又改成能减，账上不会出现负数。
        db.prepare(
          `UPDATE math_questions SET attempts = attempts + 1,
                   correct_count = MAX(0, correct_count + ?),
                   wrong_count = wrong_count + ?,
                   wrong_streak = ?,
                   last_result = ?, last_attempted_at = datetime('now'),
                   last_wrong_at = CASE WHEN ? THEN datetime('now') ELSE last_wrong_at END
             WHERE id = ?`
        ).run(correct ? 1 : 0, correct ? 0 : 1, correct ? 0 : item.wrong_streak + 1,
              correct ? "correct" : "incorrect", correct ? 0 : 1, item.question_id);
      }
      return sendJSON(200, {
        correct,
        correctAnswer: item.correct_answer,
        explanation: item.explanation,
        topic: item.topic,
        marks: item.marks,
        // 答错的题重新回到轮换最前面（家长移出的也算）——"错了就再练"是这个板块的全部意义。
        requeued: correct ? false : (db.prepare("SELECT in_mistake_bank FROM math_questions WHERE id = ?").get(item.question_id).in_mistake_bank === 1),
      });
    }

    // 自评：孩子先在草稿纸上做，点开老师的解答图对照，然后自己点「对了 / 错了」。
    // 这是奥数专区正常的记账入口 —— 家长 2026-12-01 明确不要机器批改，答案就是
    // 老师那张手写图，对不对孩子自己看得出来。计数规则跟 submit 完全一致，
    // 重复点同一题不会重复计数（只有第一次 final_correct 从 NULL 变成有值才记账）。
    const mathSelfMarkMatch = pathname.match(/^\/api\/math\/sessions\/(\d+)\/items\/(\d+)\/selfmark$/);
    if (mathSelfMarkMatch) {
      const sessionId = Number(mathSelfMarkMatch[1]);
      const itemId = Number(mathSelfMarkMatch[2]);
      const item = db.prepare(
        `SELECT msi.*, mq.marks, mq.topic, mq.in_mistake_bank, mq.wrong_streak,
                mq.answer_image, mq.correct_answer
           FROM math_session_items msi JOIN math_questions mq ON mq.id = msi.question_id
          WHERE msi.id = ? AND msi.session_id = ?`
      ).get(itemId, sessionId);
      if (!item) return sendJSON(404, { error: "item not found" });
      const body = await readBody(req);
      if (typeof body.correct !== "boolean") return sendJSON(400, { error: "correct (true/false) is required" });
      const correct = body.correct;
      if (item.final_correct === null) {
        // answer 留空：孩子的算草在纸上，机器没见过他的答案，自评结果本身就是记录。
        db.prepare("UPDATE math_session_items SET final_correct = ? WHERE id = ?").run(correct ? 1 : 0, itemId);
        db.prepare(
          `UPDATE math_questions SET attempts = attempts + 1,
                   correct_count = MAX(0, correct_count + ?),
                   wrong_count = wrong_count + ?,
                   wrong_streak = ?,
                   last_result = ?, last_attempted_at = datetime('now'),
                   last_wrong_at = CASE WHEN ? THEN datetime('now') ELSE last_wrong_at END
             WHERE id = ?`
        ).run(correct ? 1 : 0, correct ? 0 : 1, correct ? 0 : item.wrong_streak + 1,
              correct ? "correct" : "incorrect", correct ? 0 : 1, item.question_id);
      }
      // 重复点评（手滑点两次、网络重发）不动计数，回的是【库里第一次记下】的
      // 结论。把这次请求原样吐回去的话，先 true 再 false 会让界面显示「做错了」
      // 而账上仍记着对，孩子对着答案图就糊涂了。
      const stored = item.final_correct === null ? correct : item.final_correct === 1;
      return sendJSON(200, {
        correct: stored,
        alreadyMarked: item.final_correct !== null,
        requeued: stored ? false : item.in_mistake_bank === 1,
        answerImage: item.answer_image,
        correctAnswer: item.correct_answer,
      });
    }

    const mathCompleteMatch = pathname.match(/^\/api\/math\/sessions\/(\d+)\/complete$/);
    if (mathCompleteMatch) {
      const sessionId = Number(mathCompleteMatch[1]);
      const sess = db.prepare("SELECT * FROM math_sessions WHERE id = ?").get(sessionId);
      if (!sess) return sendJSON(404, { error: "session not found" });
      const agg = db.prepare(
        `SELECT COUNT(*) AS total,
                COALESCE(SUM(msi.final_correct), 0) AS correct,
                COALESCE(SUM(CASE WHEN msi.final_correct = 1 THEN mq.marks ELSE 0 END), 0) AS earned,
                COALESCE(SUM(mq.marks), 0) AS marksTotal,
                COALESCE(SUM(CASE WHEN msi.final_correct IS NULL THEN 1 ELSE 0 END), 0) AS unanswered
           FROM math_session_items msi JOIN math_questions mq ON mq.id = msi.question_id
          WHERE msi.session_id = ?`
      ).get(sessionId);
      db.prepare(
        "UPDATE math_sessions SET status = 'reviewed', score_earned = ?, marks_total = ?, completed_at = datetime('now'), reviewed_at = datetime('now') WHERE id = ?"
      ).run(agg.earned, agg.marksTotal, sessionId);
      // wrong 服务端算好给出去：汇总页本地数出来的数和服务端记的账可能差一时序，
      // 有两个来源就得说清以谁为准，不如直接给全。
      return sendJSON(200, {
        ok: true, status: "reviewed", total: agg.total, correct: agg.correct,
        wrong: agg.total - agg.correct - agg.unanswered, unanswered: agg.unanswered,
        scoreEarned: agg.earned, marksTotal: agg.marksTotal,
      });
    }

    if (method === "GET" && pathname === "/api/math/sessions") {
      if (req.headers["x-admin-pin"] !== ADMIN_PIN) return sendJSON(401, { error: "admin pin required" });
      const limit = Math.max(1, Math.min(100, parseInt(url.searchParams.get("limit") || "20", 10) || 20));
      const sessions = db.prepare(
        `SELECT s.id, s.mode, s.topic, s.label, s.status, s.created_at AS createdAt, s.completed_at AS completedAt,
                (SELECT COUNT(*) FROM math_session_items i WHERE i.session_id = s.id) AS total,
                (SELECT COALESCE(SUM(i.final_correct), 0) FROM math_session_items i WHERE i.session_id = s.id) AS correct
           FROM math_sessions s ORDER BY s.id DESC LIMIT ?`
      ).all(limit);
      return sendJSON(200, { sessions });
    }

    const mathSessionMatch = pathname.match(/^\/api\/math\/sessions\/(\d+)$/);
    if (mathSessionMatch) {
      const id = Number(mathSessionMatch[1]);
      if (req.headers["x-admin-pin"] !== ADMIN_PIN) return sendJSON(401, { error: "admin pin required" });
      if (method === "GET") {
        const sess = db.prepare("SELECT * FROM math_sessions WHERE id = ?").get(id);
        if (!sess) return sendJSON(404, { error: "session not found" });
        const items = db.prepare(
          `SELECT i.id AS itemId, i.seq, i.answer, i.final_correct AS finalCorrect, q.type, q.topic,
                  q.prompt, q.options, q.correct_answer AS correctAnswer, q.explanation, q.image
             FROM math_session_items i JOIN math_questions q ON q.id = i.question_id
            WHERE i.session_id = ? ORDER BY i.seq`
        ).all(id).map((it) => ({ ...it, options: it.options ? JSON.parse(it.options) : null }));
        return sendJSON(200, { ...sess, items });
      }
      if (method === "DELETE") {
        // node:sqlite 的 FK 级联不可靠，子表显式先删（同 english/science 的做法）。
        db.prepare("DELETE FROM math_session_items WHERE session_id = ?").run(id);
        const info = db.prepare("DELETE FROM math_sessions WHERE id = ?").run(id);
        if (!info.changes) return sendJSON(404, { error: "session not found" });
        return sendJSON(200, { ok: true });
      }
    }

    const mathQuestionMatch = pathname.match(/^\/api\/math\/questions\/(\d+)$/);
    if (mathQuestionMatch) {
      const id = Number(mathQuestionMatch[1]);
      if (req.headers["x-admin-pin"] !== ADMIN_PIN) return sendJSON(401, { error: "admin pin required" });
      const cur = db.prepare("SELECT * FROM math_questions WHERE id = ?").get(id);
      if (!cur) return sendJSON(404, { error: "question not found" });

      if (method === "PATCH") {
        const body = await readBody(req);
        const v = mathValidateQuestion(body, cur);
        if (v.error) return sendJSON(400, { error: v.error });
        const f = v.fields;
        const sets = ["type = ?", "topic = ?", "difficulty = ?", "prompt = ?", "options = ?",
                      "correct_answer = ?", "explanation = ?", "image = ?", "answer_image = ?",
                      "marks = ?", "source = ?", "source_ref = ?", "needs_review = ?"];
        const vals = [f.type, f.topic, f.difficulty, f.prompt, f.options ? JSON.stringify(f.options) : null,
                      f.correctAnswer, f.explanation, f.image, f.answerImage, f.marks, f.source, f.sourceRef,
                      f.needsReview];
        // 「移出错题本」/「放回轮换」是家长专属开关，也是这一页最常点的按钮。
        if (typeof body.inMistakeBank === "boolean") {
          sets.push("in_mistake_bank = ?");
          vals.push(body.inMistakeBank ? 1 : 0);
        }
        if (typeof body.wrongStreak === "number" && Number.isFinite(body.wrongStreak)) {
          sets.push("wrong_streak = ?");
          vals.push(Math.max(0, Math.round(body.wrongStreak)));
        }
        db.prepare(`UPDATE math_questions SET ${sets.join(", ")} WHERE id = ?`).run(...vals, id);
        return sendJSON(200, { ok: true, question: mathRow(db.prepare("SELECT * FROM math_questions WHERE id = ?").get(id)) });
      }
      if (method === "DELETE") {
        db.prepare("DELETE FROM math_session_items WHERE question_id = ?").run(id);
        db.prepare("DELETE FROM math_questions WHERE id = ?").run(id);
        return sendJSON(200, { ok: true });
      }
    }

    sendJSON(404, { error: "not found" });
  } catch (err) {
    const status = err.status || 500;
    console.error(`[kid-reminder] ${method} ${pathname} -> ${status}: ${err.message}`);
    sendJSON(status, { error: status === 500 ? "server error" : err.message });
  }
});

// server.log is world-readable and never rotates, so printing the PIN in full
// left a permanent plaintext copy of it (plus every previous PIN) on disk. Show
// just enough to confirm *which* PIN is live without disclosing it.
function maskPin(pin) {
  const s = String(pin ?? "");
  if (s.length < 4) return "*".repeat(s.length || 1); // too short to reveal any of
  return "*".repeat(s.length - 2) + s.slice(-2);
}

server.listen(PORT, () => {
  console.log(`[kid-reminder] listening on http://0.0.0.0:${PORT} (admin pin: ${maskPin(ADMIN_PIN)})`);
});
