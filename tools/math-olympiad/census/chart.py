# -*- coding: utf-8 -*-
# 普查表 → 一张图。matplotlib 没装，直接用 PIL 画；所有数字都从 CSV / DB 现算，
# 新加一天之后 python3 census/tag_dN.py && python3 census/chart.py 就出新高。
import csv, collections, math, os, sqlite3
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
def F(s, i=0): return ImageFont.truetype(FONT, s, index=i)
RED, BLUE, ORANGE, GRAY, DARK, LIGHT = "#c0392b", "#2b6cb0", "#d97706", "#b8bfc7", "#1f2937", "#eef1f4"
LOW = 0.60                      # 正确率低于这条的天数标红

# 染色计数 / 图形计数 历史上跨在几何和计数两边（D2Q23 计数、D4Q9 计数、D5Q19/Q20 几何），
# 按模块归到计数 —— 不然同一类题在两张表里算两个地方。
CANON = {"染色计数": "计数", "图形计数": "计数"}

rows = list(csv.DictReader(open(os.path.join(HERE, "..", "decamp2026-census.csv"), encoding="utf-8")))
for r in rows:
    r["n"] = int(r["题号"]); r["w"] = (r["结果"] == "错")
    r["知识点归"] = CANON.get(r["模块"], r["知识点"])
DAYS = sorted({r["天"] for r in rows})
NW = sum(r["w"] for r in rows); N = len(rows)

from chi2 import chi2_p, z2p

SEGS = [(1, 5), (6, 10), (11, 15), (16, 20), (21, 25)]
seg = []
for lo, hi in SEGS:
    g = [r for r in rows if lo <= r["n"] <= hi]
    seg.append((lo, hi, sum(r["w"] for r in g), len(g)))
X, P = chi2_p([s[2] for s in seg], [s[3] * NW / N for s in seg], len(SEGS) - 1)
last = [r for r in rows if r["n"] >= 21]; first = [r for r in rows if r["n"] <= 10]
Z, PZ = z2p(sum(r["w"] for r in last), len(last), sum(r["w"] for r in first), len(first))

TOPICS = sorted({r["知识点归"] for r in rows})
tstat = {t: (sum(r["w"] for r in rows if r["知识点归"] == t), sum(1 for r in rows if r["知识点归"] == t)) for t in TOPICS}
TX, TP = chi2_p([tstat[t][0] for t in TOPICS], [tstat[t][1] * NW / N for t in TOPICS], len(TOPICS) - 1)

M = collections.defaultdict(lambda: [0, 0, []])
for r in rows:
    M[r["模块"]][0] += r["w"]; M[r["模块"]][1] += (not r["w"])
    if r["w"]: M[r["模块"]][2].append(f"{r['天']}Q{r['n']}")

att = ansq = 0
try:
    db = sqlite3.connect(os.path.join(HERE, "..", "..", "..", "kidreminder.db"))
    att, ansq = db.execute("SELECT COALESCE(SUM(attempts),0), COUNT(*) FROM math_questions WHERE attempts > 0").fetchone()
except Exception as e:
    print("读不到库（app 进度那行会空着）：", e)

W, H = 1500, 1010
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
h1, h2, body, small = F(30), F(21), F(18), F(15)
d.text((40, 26), f"DEC Camp 错题统计 · 第 1–{DAYS[-1][1:]} 天（共 {N} 题，错 {NW} = {NW/N:.0%}）", font=h1, fill=DARK)
d.text((40, 68), "数据源 decamp2026-census.csv：每天 25 题全录。错题模块按老师板书定，做对的题只有题干、模块按措辞推 —— 跨天比总量可信，单个小格子只当方向。",
       font=small, fill="#6b7280")

def panel(x, y, w, h, title, note=""):
    d.rectangle([x, y, x + w, y + h], outline=LIGHT, width=2)
    d.text((x + 16, y + 12), title, font=h2, fill=DARK)
    if note: d.text((x + 16, y + 42), note, font=small, fill="#6b7280")

# ── A 每天正确率 ─────────────────────────────────────────────────
px, py, pw, ph = 40, 110, 700, 400
panel(px, py, pw, ph, f"① 每天正确率（每天都是 25 题，可比）", f"低于 {LOW:.0%} 的标红；题量相同，天与天能直接比")
base = py + ph - 78; top = py + 96
step = (pw - 120) // len(DAYS); bw = step - 40
for i, dy in enumerate(DAYS):
    g = [r for r in rows if r["天"] == dy]; ok = sum(not r["w"] for r in g); rate = ok / len(g)
    x0 = px + 60 + i * step; hh = int((base - top) * rate)
    col = RED if rate < LOW else BLUE
    d.rectangle([x0, base - hh, x0 + bw, base], fill=col)
    d.text((x0 + 10, base - hh - 30), f"{rate:.0%}", font=h2, fill=col)
    d.text((x0 + 2, base + 8), f"Day {dy[1:]}", font=body, fill=DARK)
    d.text((x0, base + 34), f"错{sum(r['w'] for r in g)}/25", font=small, fill="#6b7280")
d.line([px + 40, base, px + pw - 20, base], fill=GRAY)

# ── B 卷面位置梯度 ───────────────────────────────────────────────
px, py, pw, ph = 760, 110, 700, 400
panel(px, py, pw, ph, "② 越往后越错（按题在卷子里的位置）", "1–10 全是选择题、11–25 全是填空题；同一题型内部也单调变差 → 是难度递增，不是题型")
base = py + ph - 78; top = py + 100
for i, (lo, hi, w, c) in enumerate(seg):
    wr = w / c; bw2 = 78; x0 = px + 60 + i * 124; hh = int((base - top) * wr)
    col = BLUE if hi <= 10 else ORANGE
    d.rectangle([x0, base - hh, x0 + bw2, base], fill=col)
    d.text((x0 + 10, base - hh - 30), f"{wr:.0%}", font=h2, fill=col)
    d.text((x0 + 4, base + 8), f"第{lo}-{hi}题", font=body, fill=DARK)
d.line([px + 40, base, px + pw - 20, base], fill=GRAY)
d.text((px + 44, py + 66),
       f"末 5 题 {sum(r['w'] for r in last)}/{len(last)}={sum(r['w'] for r in last)/len(last):.0%} vs "
       f"前 10 题 {sum(r['w'] for r in first)}/{len(first)}={sum(r['w'] for r in first)/len(first):.0%}"
       f"，z={Z:.2f} p={PZ:.4f}；五段卡方 p={P:.5f}", font=small, fill=RED)

# ── C 知识点 ─────────────────────────────────────────────────────
px, py, pw, ph = 40, 530, 700, 440
panel(px, py, pw, ph, "③ 五类知识点错率", f"整体不均衡性 p={TP:.2f} 还没过显著线；最弱那条只当方向看")
y = py + 84
for t in sorted(TOPICS, key=lambda t: -tstat[t][0] / tstat[t][1]):
    w, c = tstat[t]; wr = w / c; bar = int((pw - 260) * wr)
    d.text((px + 24, y - 2), t, font=body, fill=DARK)
    d.rectangle([px + 92, y + 2, px + 92 + bar, y + 24], fill=RED if wr > 0.4 else BLUE)
    d.text((px + 104 + bar, y - 2), f"{wr:.0%}   错{w}/{c}", font=body, fill="#374151")
    y += 62
big = sorted(TOPICS, key=lambda t: -tstat[t][1])[:2]
d.text((px + 24, y + 4), f"题量最大的是{big[0]}({tstat[big[0]][1]})和{big[1]}({tstat[big[1]][1]})", font=small, fill="#6b7280")

# ── D 模块 + 进度 ───────────────────────────────────────────────
px, py, pw, ph = 760, 530, 700, 440
panel(px, py, pw, ph, "④ 反复栽在同一类上（同一模块错 2 次以上）")
# 两条筛选都可能命中同一个模块（染色计数：既从没对过又错满 3 次），去重别印两行
sel = {m: v for m, v in M.items() if v[0] >= 3 or (v[1] == 0 and v[0] >= 2)}
sel = sorted(sel.items(), key=lambda kv: (-kv[1][0], kv[1][1]))
cut = 9; extra = max(0, len(sel) - cut); sel = sel[:cut]
y = py + 68
for m, (w, ok, lst) in sel:
    never = (ok == 0)
    d.text((px + 24, y), f"{m}  错{w} 对{ok}" + ("  ← 从没对过" if never else ""), font=body, fill=RED if never else "#374151")
    # 只列最近 6 处：整行列到第 9 天就有 11 个题号，正好顶到面板右边，而这一行
    # 下面只剩 13pt 就撞上下一个模块名，换不了行。家长要看的是「最近还栽不栽」。
    MAXR = 6
    if len(lst) > MAXR:
        head = f"近 {MAXR} 处："
        tail = f"（另有 {len(lst) - MAXR} 处更早）"
    else:
        head, tail = "错在：", ""
    d.text((px + 34, y + 21), head + "  ".join(lst[-MAXR:]) + tail,
           font=small, fill="#6b7280")
    y += 34
# 「挤不下」那行必须占自己的一行：先前写在 y-35，模块一多（第 8 天之后 9 类全挤进面板）
# 就直接压在最后一类「圆与割补」上面，两个半截字叠在一起。
if extra:
    d.text((px + 24, y), f"（还有 {extra} 类挤不下，完整清单跑 python3 census/stats.py）", font=small, fill=RED)
    y += 20
singles = sum(1 for m, v in M.items() if v[0] == 1 and v[1] == 0)
# 名字从 M 里现算：这半行看上去是统计，写死就是拿旧账充新数据。
# 清单里是 "D9Q24" 这种串，排序得拆成 (天, 题号)；直接给字符串取负会崩。
def _last(v):
    if not v[2]:
        return (0, 0)
    dn, qn = v[2][-1][1:].split("Q")
    return (int(dn), int(qn))

_sg = [m for m, v in sorted(M.items(), key=lambda kv: _last(kv[1]), reverse=True)
       if v[0] == 1 and v[1] == 0]
_sgs = "、".join(_sg[:3]) + ("等" if len(_sg) > 3 else "")
d.text((px + 24, y + 2), f"另有 {singles} 类只错 1 次且从没对过（{_sgs}），样本 1 别当结论", font=small, fill="#9ca3af")
d.text((px + 24, y + 22), f"App 里一共只做过 {att} 小题（{ansq} 道碰过）—— 上面全是考卷数据，不是刷题记录", font=small, fill=DARK)
if y + 34 > py + ph:
    print(f"  ⚠ ④ 面板溢出：内容到 {y + 34 - py} px，面板高 {ph} px")
out = os.path.join(HERE, f"stats-{len(DAYS)}days.png")
im.save(out); print(f"  末5vs前10 z={Z:.2f} p={PZ:.4f}"); print("saved", out, im.size, "| ④ 显示", len(sel), "个模块，占位", y - py, "px", f"| 位置卡方 p={P:.5f} 知识点 p={TP:.3f}")
