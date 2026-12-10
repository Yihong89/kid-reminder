# -*- coding: utf-8 -*-
"""下载页的两块交互界面：一题一练 + 问 Qwen。

单独放一个文件是因为这两块带着一段前端脚本，混在 build_index.py 的模板里
会把那个文件搞得没法读。这里的字符串都不走 f-string，所以 CSS/JS 的花括号
不用写成 {{}}。
"""

CSS_EXTRA = """
  /* 一题一练 */
  .daily { background:#fff; border:1px solid var(--line); border-left:4px solid var(--blue);
           border-radius:14px; padding:16px 18px; margin-bottom:14px; }
  .dhead { display:flex; justify-content:space-between; align-items:baseline; gap:10px; flex-wrap:wrap; }
  .badge { background:var(--blue); color:#fff; border-radius:8px; padding:3px 10px; font-weight:700;
           font-family:ui-monospace,Menlo,monospace; font-size:14px; }
  .dtitle { font-size:16.5px; font-weight:650; color:var(--blue); }
  .dmeta { font-size:12.5px; color:#6b7a8d; }
  .qimg { display:block; width:100%; height:auto; border:1px solid var(--line); border-radius:10px; margin:12px 0 4px; }
  .opts { display:flex; flex-wrap:wrap; gap:6px 16px; margin:8px 0; font-size:13.5px; }
  .row { display:flex; gap:9px; flex-wrap:wrap; align-items:center; margin-top:12px; }
  .sbtn { border:1px solid var(--line); background:#fff; color:#33455c; border-radius:9px;
          padding:8px 14px; font-size:13.5px; cursor:pointer; font:inherit; }
  .sbtn.pri { background:var(--blue); border-color:var(--blue); color:#fff; font-weight:600; }
  .sbtn.done { background:#e8f4ec; border-color:#bfe0cc; color:#2c6b45; }
  .sbtn:disabled { opacity:.55; cursor:default; }
  .ans { margin-top:14px; border-top:1px dashed var(--line); padding-top:12px; }
  .rule { background:#eef4fb; border-radius:9px; padding:8px 12px; font-size:13px; color:#2c4e73; margin-bottom:10px; }
  .rule b { color:#1d3c5c; font-size:10.5px; letter-spacing:.6px; display:block; margin-bottom:2px; }
  ol.steps { margin:0; padding-left:24px; }
  ol.steps li { margin:0 0 7px; }
  .eq { font-size:16px; font-weight:650; color:var(--ink); font-family:ui-monospace,Menlo,monospace;
        letter-spacing:.2px; }
  .why { font-size:12px; color:#6b7a8d; margin-top:1px; }
  .prose { font-size:14px; color:#33455c; }
  .keybox { display:inline-flex; align-items:center; gap:10px; background:#eef4fb; border:1.5px solid var(--blue);
            border-radius:11px; padding:7px 16px; margin:10px 0; }
  .keybox .k { font-size:26px; font-weight:800; color:var(--blue); font-family:ui-monospace,Menlo,monospace; }
  .keybox .kl { width:34px; height:34px; border:2px solid var(--blue); border-radius:7px; color:var(--blue);
                font-size:20px; font-weight:800; display:flex; align-items:center; justify-content:center; }
  .trap { color:var(--red); font-size:12.5px; margin-top:6px; }
  .hint { font-size:12px; color:#8b98a8; margin-top:8px; }
  /* 问 Qwen */
  .ask { background:#fff; border:1px solid var(--line); border-radius:14px; padding:16px 18px; margin-bottom:14px; }
  .ask textarea { width:100%; min-height:76px; border:1px solid var(--line); border-radius:10px; padding:10px 12px;
                  font:inherit; font-size:14.5px; resize:vertical; color:var(--ink); }
  .ask textarea:focus { outline:2px solid #cfe0f2; border-color:var(--blue); }
  .chk { display:flex; gap:7px; align-items:center; font-size:13px; color:#4a5b70; margin-top:9px; }
  .log { margin-top:12px; display:flex; flex-direction:column; gap:9px; }
  .msg { border-radius:11px; padding:9px 13px; font-size:14px; white-space:normal; overflow-wrap:anywhere; }
  .msg.u { background:#eef2f7; align-self:flex-end; max-width:88%; color:#33455c; }
  .msg.a { background:#f7fafd; border:1px solid #e3ecf5; align-self:flex-start; max-width:97%; }
  .msg.err { background:#fdf1ef; border:1px solid #f3d3cd; color:var(--red); }
  .msg b { color:#1d3c5c; }
  .msg code { background:#eef2f7; border-radius:4px; padding:1px 5px; font-family:ui-monospace,Menlo,monospace;
              font-size:13px; }
  .meta { font-size:11.5px; color:#8b98a8; margin-top:5px; }
"""

DAILY_HTML = """
<section class="daily" id="daily">
  <div class="dhead">
    <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
      <span class="dtitle">一题一练</span><span class="badge" id="d-code">—</span>
    </div>
    <div class="dmeta" id="d-meta">正在读题…</div>
  </div>
  <div id="d-body"></div>
  <div class="row">
    <button class="sbtn pri" id="d-reveal">看答案</button>
    <button class="sbtn" id="d-ask">不懂，问 Qwen</button>
    <button class="sbtn" id="d-done">今天做过了</button>
    <span style="flex:1"></span>
    <button class="sbtn" id="d-prev">‹ 上一题</button>
    <button class="sbtn" id="d-next">下一题 ›</button>
  </div>
  <div class="hint" id="d-hint"></div>
</section>
"""

ASK_HTML = """
<section class="ask">
  <div class="dhead">
    <span class="dtitle">问 Qwen</span>
    <span class="dmeta">本机模型，图直接给它看，不出这台机器</span>
  </div>
  <textarea id="q" placeholder="例如：这一步为什么可以平移？／这道题我没看懂题目在问什么"></textarea>
  <label class="chk"><input type="checkbox" id="q-img" checked>
    <span>把上面这道题的图一起发过去（它会看到卷子上那张图）</span></label>
  <div class="row">
    <button class="sbtn pri" id="q-send">发送</button>
    <button class="sbtn" id="q-clear">清空对话</button>
    <span class="dmeta" id="q-status"></span>
  </div>
  <div class="log" id="q-log"></div>
</section>
"""

SCRIPT = r"""
<script>
(function () {
  var IMG = "/math-images/";
  var D = null, idx = 0, open = {}, hist = [];
  try { hist = JSON.parse(localStorage.getItem("drills-ask") || "[]").slice(-12); } catch (e) { hist = []; }
  function done() { try { return JSON.parse(localStorage.getItem("drills-done") || "{}"); } catch (e) { return {}; } }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }
  function todayKey() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  // 每天固定一题：按日期取，不随机——孩子第二天还能记得"昨天那题"，
  // 家长也能对上说"往前翻两题"。
  function idxFor(k) {
    var n = Math.floor(Date.parse(k + "T00:00:00") / 86400000);
    var m = D.items.length;
    return ((n % m) + m) % m;
  }
  function keyOf(it) { return it.key || ""; }
  function splitKey(k) {
    var m = /^([A-E])[\s.]+\s*(.*)$/.exec(k.trim());
    if (m) return { letter: m[1], value: m[2] };
    return { letter: "", value: k };
  }
  // 模型爱写 LaTeX（$...$、\div、\times），网页里得变成能读的字符
  function md(t) {
    var s = esc(t);
    s = s.replace(/\$([^$]+)\$/g, "$1");
    // 顺序要紧：\pmod 必须先换，否则被 \p -> +/- 那条咬成 "+/-od" ✓
    // \ge 和 \geq 两种写法模型都会用，只认一个就漏。
    s = s.replace(/\\pmod\s*\{?([^{}\s]+)\}?/g, "(mod $1)");
    s = s.replace(/\\equiv/g, "≡").replace(/\\neq/g, "≠").replace(/\\leq?(?![a-zA-Z])/g, "≤")
         .replace(/\\geq?(?![a-zA-Z])/g, "≥").replace(/\\cdot/g, "·").replace(/\\approx/g, "≈")
         .replace(/\\d ?iv(?![a-zA-Z])/g, "÷").replace(/\\t ?imes(?![a-zA-Z])/g, "×")
         .replace(/\\pm(?![a-zA-Z])/g, "+/-")
         .replace(/\\text\{([^{}]*)\}/g, "$1").replace(/\\[a-zA-Z]+/g, " ");
    s = s.replace(/\\frac\{([^{}]*)\}\{([^{}]*)\}/g, "($1)/($2)");
    s = s.replace(/\\sqrt\s*\{([^{}]*)\}/g, "sqrt($1)").replace(/\\sqrt/g, "sqrt");
    s = s.replace(/\^\(([^()]*)\)/g, "^$1");
    s = s.replace(/([A-Za-z])_(\d)/g, "$1$2");   // O_1 这种下标写法，小孩看 O1 更顺
    s = s.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
    s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
    s = s.replace(/^[\s]*#{1,6}\s+(.*)$/gm, "<b>$1</b>");
    s = s.replace(/^[\s]*[-•]\s+/gm, "· ");
    s = s.replace(/^[\s]*(-{3,}|_{3,})\s*$/gm, "");
    s = s.replace(/\^(\d)/g, "<sup>$1</sup>");
    return s.replace(/\n/g, "<br>");
  }
  function ansHTML(it) {
    var h = "";
    if (it.rule) h += '<div class="rule"><b>老师那条路</b>' + esc(it.rule) + "</div>";
    h += '<ol class="steps">';
    it.lines.forEach(function (l) {
      if (it.mode === "eq") {
        h += '<li><div class="eq">' + esc(l.eq) + "</div>" +
             (l.why ? '<div class="why">' + esc(l.why) + "</div>" : "") + "</li>";
      } else {
        h += '<li><div class="prose">' + esc(l.text) + "</div></li>";
      }
    });
    h += "</ol>";
    var k = splitKey(keyOf(it));
    h += '<div class="keybox">' + (k.letter ? '<span class="kl">' + esc(k.letter) + "</span>" : "") +
         '<span class="k">' + esc(k.value || k.letter) + "</span></div>";
    if (it.trap) {
      var t = String(it.trap).replace(/^(Two traps?\.|Watch out:?|Trap:?)\s*/i, "");
      h += '<div class="trap">容易错在：' + esc(t) + "</div>";
    }
    if (it.answer_image) {
      h += '<img class="qimg" src="' + IMG + encodeURIComponent(it.answer_image) +
           '" alt="老师板书" loading="lazy">';
    }
    if (it.pack) {
      h += '<div class="hint">同一册里还有别的题：<a href="/drills/' + esc(it.pack) +
           '-answers.pdf">答案册 PDF</a> · <a href="/drills/' + esc(it.pack) + '-questions.pdf">题目册 PDF</a></div>';
    }
    return h;
  }
  function render() {
    var it = D.items[idx];
    var d = done();
    document.getElementById("d-code").textContent = it.code;
    var opts = it.options && it.options.length ? " · " + it.options.length + " 个选项" : "";
    document.getElementById("d-meta").innerHTML =
      esc(it.module_en) + " · " + esc(it.marks || "?") + " 分" + esc(opts) +
      " · 今天第 " + (idx + 1) + "/" + D.items.length + " 题";
    var h = '<img class="qimg" src="' + IMG + encodeURIComponent(it.image) + '" alt="题目" loading="lazy">';
    if (it.options && it.options.length) {
      // 裁图里本来就印着选项，这里再列一遍是给"复制去问 Qwen"用的，不是重复排版
      h += '<div class="hint" style="margin:6px 0 0">选项文字（要问 Qwen 可以直接复制这段）：</div>' +
           '<div class="opts">' + it.options.map(function (o) { return "<span>" + esc(o) + "</span>"; }).join("") + "</div>";
    }
    if (open[it.ref]) h += '<div class="ans">' + ansHTML(it) + "</div>";
    document.getElementById("d-body").innerHTML = h;
    var rb = document.getElementById("d-reveal");
    rb.textContent = open[it.ref] ? "收起答案" : "看答案";
    var db = document.getElementById("d-done");
    var isDone = !!d[it.ref];
    db.textContent = isDone ? "今天已完成 ✓" : "今天做过了";
    db.className = "sbtn" + (isDone ? " done" : "");
    var dd = Object.keys(d).length;
    document.getElementById("d-hint").innerHTML =
      "答案与答案册同一份内容（tools/math-olympiad 生成）。已标记完成 <b>" + dd + "</b> 题 · " +
      "日期 " + todayKey() + "；换一天就是另一题，‹ › 可以前后翻。";
  }
  function go(n) { idx = (n + D.items.length) % D.items.length; render(); }
  function paintLog() {
    document.getElementById("q-log").innerHTML = hist.map(function (m) {
      return '<div class="msg ' + (m.role === "user" ? "u" : (m.err ? "err" : "a")) + '">' +
             (m.err ? esc(m.content) : md(m.content)) +
             (m.ms ? '<div class="meta">' + (m.ms / 1000).toFixed(1) + " 秒 · " + (m.tokens || "?") +
              " tokens · " + esc(m.model || "") + "</div>" : "") + "</div>";
    }).join("");
  }
  function save() { try { localStorage.setItem("drills-ask", JSON.stringify(hist.slice(-12))); } catch (e) {} }
  async function ask() {
    var ta = document.getElementById("q");
    var q = ta.value.trim();
    if (!q) { ta.focus(); return; }
    var withImg = document.getElementById("q-img").checked && D ? D.items[idx].image : null;
    var body = { q: q, history: hist.filter(function (m) { return !m.err; }).slice(-6) };
    if (withImg) body.image = withImg;
    hist.push({ role: "user", content: q + (withImg ? "（附了 " + withImg + " 这张图）" : "") });
    ta.value = "";
    paintLog(); save();
    var btn = document.getElementById("q-send"), st = document.getElementById("q-status");
    btn.disabled = true; st.textContent = withImg ? "在看图想…" : "在想…";
    try {
      var r = await fetch("/drills/api/ask", { method: "POST", headers: { "Content-Type": "application/json" },
                                               body: JSON.stringify(body) });
      var d = await r.json().catch(function () { return {}; });
      if (!r.ok || !d.answer) {
        hist.push({ role: "assistant", err: true, content: d.error || ("HTTP " + r.status) });
      } else {
        hist.push({ role: "assistant", content: d.answer, ms: d.ms, tokens: d.tokens, model: d.model });
      }
    } catch (e) {
      hist.push({ role: "assistant", err: true, content: "没连上后台：" + e });
    }
    btn.disabled = false; st.textContent = "";
    paintLog(); save();
  }
  document.getElementById("d-reveal").onclick = function () {
    var it = D.items[idx]; open[it.ref] = !open[it.ref]; render();
    // 把状态写进地址栏，家长可以直接把带答案的链接发给我或发群里
    try { history.replaceState(null, "", "#" + it.code.toLowerCase() + (open[it.ref] ? "answer" : "")); } catch (e) {}
  };
  document.getElementById("d-done").onclick = function () {
    var it = D.items[idx], d = done();
    if (d[it.ref]) delete d[it.ref]; else d[it.ref] = todayKey();
    try { localStorage.setItem("drills-done", JSON.stringify(d)); } catch (e) {}
    render();
  };
  document.getElementById("d-prev").onclick = function () { go(idx - 1); };
  document.getElementById("d-next").onclick = function () { go(idx + 1); };
  document.getElementById("d-ask").onclick = function () {
    var it = D.items[idx];
    document.getElementById("q").value = it.code + " 这道题我没看懂，用老师板书那种巧算讲一遍，每行都要短。";
    document.getElementById("q-img").checked = true;
    document.getElementById("q").focus();
    document.getElementById("q").scrollIntoView({ behavior: "smooth", block: "center" });
  };
  document.getElementById("q-send").onclick = ask;
  document.getElementById("q-clear").onclick = function () { hist = []; save(); paintLog(); };
  document.getElementById("q").addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ask(); }
  });
  fetch("/drills/daily.json", { cache: "no-store" }).then(function (r) {
    if (!r.ok) throw new Error("HTTP " + r.status);
    return r.json();
  }).then(function (d) {
    D = d; idx = idxFor(todayKey());
    // #answer 直接展开答案，方便发链接给别人或自己截图；#D3Q15 这类题号直接跳过去
    // 早先这里写成 (d?\d+) 把 D 吞进了第一组，parseInt("D1") 是 NaN，跳转一直失效
    var hs = (location.hash || "").replace("#", "").toLowerCase();
    var wantAns = /ans/.test(hs);
    var m = /^d(\d{1,2})q(\d{1,2})/.exec(hs);
    if (m) {
      var want = "D" + parseInt(m[1], 10) + "Q" + String(m[2]).padStart(2, "0");
      var n = D.items.findIndex(function (it) { return it.code === want; });
      if (n >= 0) { idx = n; if (wantAns) open[D.items[n].ref] = true; }
    } else if (wantAns) {
      D.items.forEach(function (it) { open[it.ref] = true; });
    }
    render(); paintLog();
  }).catch(function (e) {
    document.getElementById("d-meta").textContent = "读不到题目数据：" + e;
  });
})();
</script>
"""
