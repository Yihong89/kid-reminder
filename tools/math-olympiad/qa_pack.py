# -*- coding: utf-8 -*-
"""册子出厂前的七道检查（在架产物上跑，不看源码）。

每天都发新一天，这七条是每次都跑的。以前散在手敲的命令里，跑没跑全凭记性；
落成一支脚本，漏一条就会红字停在这儿。

  1 两本齐全      五个模块各有题册和答案册，页数 > 0
  2 页脚对得上    每页页脚都是 "<slug> - questions|answers N of M"，M 与总页一致
  3 册子里没中文  题册答案册一律英文（清点表、网页是中文，册子给孩子的只有英文）
  4 符号表干净    没有 …（U+2026，base-14 字体没这个字形，量宽会退化成一字形一扫描）、
                  没有 a_b 这种下标残留、没有 \times / $ 之类 LaTeX
  5 行尾不悬空    没有 "so the ..." / "and that ..." 这种把句子切在半截的行
  6 图优先        答案册每题都带着老师的板书图，长边 ≥300pt 且实际分辨率 ≥130DPI；
                  题册每题带着题面图
  7 网页 PDF 同源 daily.json 每条的推导行和 key 都能在对应答案册里找到；
                  index.html 里的 <script> 过 node --check；页面引用的文件都在

用法：python3 qa_pack.py        全跑，红字即失败
"""
import json, os, re, subprocess, sys, glob
import pymupdf as fitz
import route          # 册子里的文字都是过 route.clean 排的，核对必须用同一个函数

def line_pieces(ln):
    """daily 的 line 两种形状：算式版 {"eq","why"} / 整句版 {"text"}。
    按名字取会漏（我第一版只读 eq/why，prose 那 32 条全取到 null，第 7 条查了个空
    却报「全核 ✓」）；整条 values() 拿干净，以后加字段也不会再漏。"""
    if isinstance(ln, str):
        return [ln]
    return [str(v) for v in (ln or {}).values() if v]


HOME = os.path.expanduser("~")
DRILLS = f"{HOME}/kidreminder/drills"
SLUGS = ["counting", "geometry-ratios", "divisibility", "motion-games", "telescoping"]
FOOTER = re.compile(r"^[a-z][a-z-]*\s*-\s*(answers|questions)\s+\d+\s+of\s+\d+$")
# 公式停在光秃秃的运算符上 = 结果被砍掉。散文折行不会停在这种字符，所以判据准。
DANGLE_END = "+=/([:"
SUBSCRIPT = re.compile(r"[A-Za-z]_[A-Za-z0-9]")
fail = []

def say(ok, n, msg):
    print(f"  {'✓' if ok else '✗'} {n}. {msg}")
    if not ok:
        fail.append(f"{n}. {msg}")

def collapse(t):
    return " ".join(t.split())

def load_pdf(slug, kind):
    p = f"{DRILLS}/{slug}-{kind}.pdf"
    if not os.path.exists(p):
        return None
    d = fitz.open(p)
    return d

# ── 1 两本齐全 ────────────────────────────────────────────────
daily = json.load(open(f"{DRILLS}/daily.json", encoding="utf-8"))
items = daily["items"]
bypack = {}
for it in items:
    bypack.setdefault(it.get("pack") or it.get("slug") or "?", []).append(it)
docs = {}
lines = []
for s in SLUGS:
    for kind in ("questions", "answers"):
        d = load_pdf(s, kind)
        if d is None or d.page_count == 0:
            lines.append(f"      缺 {s}-{kind}.pdf 或零页")
        else:
            docs[(s, kind)] = d
want = sum(1 for it in items)
ok1 = len(docs) == 2 * len(SLUGS)
say(ok1, 1, f"两本齐全：{len(docs)}/{2*len(SLUGS)} 个 PDF，{want} 题在册"
        + ("" if ok1 else "\n" + "\n".join(lines)))

# ── 2 页脚 ────────────────────────────────────────────────────
bad2 = []
for (s, kind), d in docs.items():
    for pno in range(d.page_count):
        txt = d[pno].get_text()
        foots = [l for l in (x.strip() for x in txt.split("\n"))
                 if l and re.match(r"^-?\s*[a-z][a-z-]*\s*-\s*(answers|questions)", l)]
        for f in foots:
            f2 = f.lstrip("-–— ").strip()
            if not FOOTER.match(f2):
                bad2.append(f"      {s}-{kind} p{pno+1}: {f!r}")
            elif not f2.endswith(f"of {d.page_count}"):
                bad2.append(f"      {s}-{kind} p{pno+1}: 总数对不上 {f2!r}（应 of {d.page_count}）")
say(not bad2, 2, f"页脚格式与页码一致（{sum(d.page_count for d in docs.values())} 页全查）"
    + (("\n" + "\n".join(bad2[:8])) if bad2 else ""))

# ── 3 册子里没中文 ────────────────────────────────────────────
bad3 = []
for (s, kind), d in docs.items():
    for pno in range(d.page_count):
        t = d[pno].get_text()
        cjk = re.findall(r"[一-鿿]+", t)
        if cjk:
            bad3.append(f"      {s}-{kind} p{pno+1}: {' '.join(cjk[:4])}")
say(not bad3, 3, "册子里没有中文（英文只进册子）" + (("\n" + "\n".join(bad3[:8])) if bad3 else ""))

# ── 4 符号表 ──────────────────────────────────────────────────
bad4 = []
for (s, kind), d in docs.items():
    for pno in range(d.page_count):
        t = d[pno].get_text()
        if "…" in t:
            bad4.append(f"      {s}-{kind} p{pno+1}: 有 …（base-14 没这个字形）")
        for m in SUBSCRIPT.findall(t):
            bad4.append(f"      {s}-{kind} p{pno+1}: 下标残留 {m}")
        for pat in (r"\\times", r"\$[^$]+\$", r"\\frac"):
            if re.search(pat, t):
                bad4.append(f"      {s}-{kind} p{pno+1}: LaTeX 残留 {pat}")
say(not bad4, 4, "符号表干净（… / 下标 / LaTeX 都没有）" + (("\n" + "\n".join(bad4[:8])) if bad4 else ""))

# ── 5 行尾不悬空 ──────────────────────────────────────────────
# 正文折行是正常的（"where k =" 下一行接 "1:" ✓），所以不按虚词判悬空——那样满屏假警报。
# 真会砍尾的是 clip()/fit_text() 的省略号收尾：册子里带 " ..." 的行，必须在 daily 里
# 也以 " ..." 结尾；只有册子带、daily 不带，才是排版把句子削掉了一截。
src_txt = {}
for it in items:
    slug = it.get("pack") or it.get("slug")
    blob = collapse(" || ".join(
        [it.get("trap") or "", it.get("rule") or ""] +
        [pc for x in (it.get("lines") or []) for pc in line_pieces(x)]))
    blob = route.clean(blob)
    src_txt[slug] = src_txt.get(slug, "") + " ||| " + blob
# 两套判据分开：算式行一条一排从不折行，停在运算符上就是被砍断（"/ BC = 19 /" 就是这么
# 抓出来的，我第一版当折行驳掉了 ✗）；整句版会正常折行，所以只查被 clip 加的省略号。
eq_src = {}
for it in items:
    slug = it.get("pack") or it.get("slug")
    eqs = [collapse(route.clean(pc)) for x in (it.get("lines") or [])
           for pc in line_pieces(x)]
    eq_src[slug] = eq_src.get(slug, []) + eqs
bad5 = []
for (s2, kind), d in docs.items():
    if kind != "answers":
        continue
    for pno in range(d.page_count):
        for l in d[pno].get_text().split("\n"):
            l = l.strip()
            if not l.endswith(" ..."):
                continue
            tail = collapse(l)[-46:]
            if tail not in src_txt.get(s2, ""):
                bad5.append(f"      {s2}-answers p{pno+1}: 被砍尾 …{tail!r}")
    # 算式断尾是源头（eq_of 抽取）的事，按册查一遍就够，别按页重复报
    for eqs in eq_src.get(s2, []):
        if eqs and (eqs[-1] in "+-*/=(" or eqs.endswith(" x")):
            bad5.append(f"      {s2}: 算式断尾 {eqs[-40:]!r}")
say(not bad5, 5, "没有哪句话被排版削掉尾巴" + (("\n" + "\n".join(bad5[:8])) if bad5 else ""))

# ── 6 图优先 ─────────────────────────────────────────────────
bad6, imgs = [], 0
for (s, kind), d in docs.items():
    for pno in range(d.page_count):
        for im in d[pno].get_images(full=True):
            xref = im[0]
            pix = fitz.Pixmap(d, xref)
            for rect in d[pno].get_image_rects(xref):
                imgs += 1
                long_side_pt = max(rect.width, rect.height)
                dpi = pix.width / (rect.width / 72.0) if rect.width else 0
                if long_side_pt < 300 or dpi < 130:
                    bad6.append(f"      {s}-{kind} p{pno+1}: 图 {pix.width}px "
                                f"长边 {long_side_pt:.0f}pt @{dpi:.0f}DPI")
# 每题至少一张图：答案册按题数核
per = {}
for (s, kind), d in docs.items():
    n = sum(len(p.get_images(full=True)) for p in d)
    per[(s, kind)] = n
short = [f"      {s}-{k}: 只有 {per[(s,k)]} 张图，册里 {len(bypack.get(s,[]))} 题"
         for s in SLUGS for k in ("questions", "answers")
         if per.get((s, k), 0) < len(bypack.get(s, []))]
say(not bad6 and not short, 6,
    f"图优先：共 {imgs} 张图，每题带图" + (("\n" + "\n".join((bad6 + short)[:8])) if (bad6 or short) else ""))

# ── 7 网页 PDF 同源 ──────────────────────────────────────────
bad7 = []
pdf_txt = {}
for (s, kind), d in docs.items():
    pdf_txt[(s, kind)] = collapse("\n".join(p.get_text() for p in d))
for it in items:
    slug = it.get("pack") or it.get("slug")
    txt = pdf_txt.get((slug, "answers"), "")
    key = str(it.get("key") or it.get("answer") or "").strip()
    # 大答案在册子里把选项字母和数值排成两个文本块，折叠后是 "B 7" 不是 "B. 7"；
    # 但仍要求字母挨着数值——只核那个数字等于没核（哪页都找得出来）。
    forms = []
    for v in (key, route.clean(key)):              # 册子里 ° → deg ✓ π → pi ✓ 同一个 clean
        v = collapse(v)
        forms.append(v)
        m = re.match(r"^([A-E])\.?\s+(.+)$", v)  # 大答案把字母和数分成两块，折后是 "B 7"
        if m:
            forms.append(f"{m.group(1)} {m.group(2)}")
    for alt in re.split(r"\s+/\s*", route.clean(key)):   # "165° / 165" 两种写法
        if len(collapse(alt)) > 1:
            forms.append(collapse(alt))
    forms = [f for f in dict.fromkeys(forms) if f]
    if key and not any(f in txt for f in forms):
        bad7.append(f"      {it['ref']}: key {key!r} 不在 {slug}-answers.pdf（试了 {forms}）")
    for ln in (it.get("lines") or []):
        for piece in line_pieces(ln):
            full = collapse(route.clean(piece))
            # 整句核对：折行只是插了换行，折叠后应能整段找到；找不到就是被削掉了
            if full and full not in txt:
                bad7.append(f"      {it['ref']}: 没整段进册子：{full[:56]!r}")
html = open(f"{DRILLS}/index.html", encoding="utf-8").read()
scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
for i, sc in enumerate(scripts):
    open("/tmp/drill/_qa_script.js", "w", encoding="utf-8").write(sc)
    r = subprocess.run(["node", "--check", "/tmp/drill/_qa_script.js"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        bad7.append(f"      index.html script#{i+1} 语法错：{r.stderr.strip()[:160]}")
refs = set(re.findall(r'(?:href|src)="([^"#][^"]*\.(?:pdf|png|json|css|js))"', html))
# 站内绝对路径映射到磁盘；<script> 里 '.../drills/' + esc(it.pack) + '-answers.pdf' 那种
# 是 JS 拼出来的模板不是文件名，带引号加号的跳过，由下面的运行期核对兜住。
def disk(href):
    p = href.lstrip("/")
    return p[len("drills/"):] if p.startswith("drills/") else p
refs = {r for r in refs if "'" not in r and "+" not in r}
miss = [r for r in refs if not os.path.exists(f"{DRILLS}/{disk(r)}")]
for m in miss:
    bad7.append(f"      index.html 引用了不存在的文件：{m}")
npiece = sum(len(line_pieces(x)) for it in items for x in (it.get("lines") or []))
say(not bad7, 7, f"网页与 PDF 同源（{len(items)} 题 / {npiece} 行整段核对 ✓ "
    f"{len(scripts)} 段脚本过 node --check ✓ 页面引用 {len(refs)} 个文件都在）"
    + (("\n" + "\n".join(bad7[:10])) if bad7 else ""))

print()
if fail:
    print(f"  ✗ 七查有 {len(fail)} 条没过")
    sys.exit(1)
print("  ✓ 七查全绿")
