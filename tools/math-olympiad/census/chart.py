# -*- coding: utf-8 -*-
# 5 天普查表 → 一张图。matplotlib 没装，直接用 PIL 画，改数字就改下面 DATA。
import csv, collections
from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
def F(s, i=0): return ImageFont.truetype(FONT, s, index=i)
RED, BLUE, ORANGE, GRAY, DARK, LIGHT = "#c0392b", "#2b6cb0", "#d97706", "#b8bfc7", "#1f2937", "#eef1f4"

rows = list(csv.DictReader(open("/Users/robot/kidreminder/tools/math-olympiad/decamp2026-census.csv", encoding="utf-8")))
for r in rows:
    r["n"] = int(r["题号"]); r["w"] = (r["结果"] == "错")
DAYS = sorted({r["天"] for r in rows})
DAYLBL = {"D1": "Day 1", "D2": "Day 2", "D3": "Day 3", "D4": "Day 4", "D5": "Day 5"}

W, H = 1500, 1010
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
h1, h2, body, small = F(30), F(21), F(18), F(15)

d.text((40, 26), "DEC Camp 错题统计 · Day 1–5（共 125 题，错 44 = 35%）", font=h1, fill=DARK)
d.text((40, 68), "数据源 decamp2026-census.csv：每天 25 题全录。错题模块按老师板书定，做对的题只有题干、模块按措辞推 —— 跨天比总量可信，单个小格子只当方向。",
       font=small, fill="#6b7280")

def panel(x, y, w, h, title, note=""):
    d.rectangle([x, y, x + w, y + h], outline=LIGHT, width=2)
    d.text((x + 16, y + 12), title, font=h2, fill=DARK)
    if note: d.text((x + 16, y + 42), note, font=small, fill="#6b7280")

# ── A 每天正确率 ─────────────────────────────────────────────────
px, py, pw, ph = 40, 110, 700, 400
panel(px, py, pw, ph, "① 每天正确率（每天都是 25 题，可比）", "每天分母相同，所以天与天之间能直接比；Day 5 是断崖")
base = py + ph - 78; top = py + 96
for i, dy in enumerate(DAYS):
    g = [r for r in rows if r["天"] == dy]; ok = sum(not r["w"] for r in g); rate = ok / len(g)
    bw = 78; x0 = px + 60 + i * 124; hh = int((base - top) * rate)
    col = RED if dy == "D5" else BLUE
    d.rectangle([x0, base - hh, x0 + bw, base], fill=col)
    d.text((x0 + 12, base - hh - 30), f"{rate:.0%}", font=h2, fill=col)
    d.text((x0 + 8, base + 8), DAYLBL[dy], font=body, fill=DARK)
    d.text((x0 + 6, base + 34), f"错{sum(r['w'] for r in g)}/25", font=small, fill="#6b7280")
d.line([px + 40, base, px + pw - 20, base], fill=GRAY)

# ── B 卷面位置梯度 ───────────────────────────────────────────────
px, py, pw, ph = 760, 110, 700, 400
panel(px, py, pw, ph, "② 越往后越错（按题在卷子里的位置）", "1–10 全是选择题、11–25 全是填空题；同一题型内部也单调变差 → 是难度递增，不是题型")
segs = [(1, 5, "1-5", BLUE), (6, 10, "6-10", BLUE), (11, 15, "11-15", ORANGE), (16, 20, "16-20", ORANGE), (21, 25, "21-25", ORANGE)]
base = py + ph - 78; top = py + 100
for i, (lo, hi, lab, col) in enumerate(segs):
    g = [r for r in rows if lo <= r["n"] <= hi]; wr = sum(r["w"] for r in g) / len(g)
    bw = 78; x0 = px + 60 + i * 124; hh = int((base - top) * wr)
    d.rectangle([x0, base - hh, x0 + bw, base], fill=col)
    d.text((x0 + 10, base - hh - 30), f"{wr:.0%}", font=h2, fill=col)
    d.text((x0 + 4, base + 8), f"第{lab}题", font=body, fill=DARK)
d.line([px + 40, base, px + pw - 20, base], fill=GRAY)
d.text((px + 44, py + 66), "末 5 题 64% vs 前 10 题 28%，卡方 p=0.0005 —— 图里最硬的一条", font=small, fill=RED)

# ── C 知识点 ─────────────────────────────────────────────────────
px, py, pw, ph = 40, 530, 700, 440
panel(px, py, pw, ph, "③ 五类知识点错率", "整体不均衡性 p=0.32 还没过显著线；计数最弱只当方向看")
TOP = ["计数", "几何", "行程", "数论", "代数"]
stats = []
for t in TOP:
    g = [r for r in rows if r["知识点"] == t]; stats.append((t, sum(r["w"] for r in g), len(g)))
stats.sort(key=lambda s: -s[1] / s[2])
y = py + 84
for t, w, n in stats:
    wr = w / n; bw = int((pw - 250) * wr)
    d.text((px + 24, y - 2), t, font=body, fill=DARK)
    d.rectangle([px + 92, y + 2, px + 92 + bw, y + 24], fill=RED if wr > 0.4 else BLUE)
    d.text((px + 104 + bw, y - 2), f"{wr:.0%}   错{w}/{n}", font=body, fill="#374151")
    y += 62
d.text((px + 24, y + 4), "5 天里题量最大的是数论(35)和计数(32)——计数错得最多", font=small, fill="#6b7280")

# ── D 模块 + 进度 ───────────────────────────────────────────────
px, py, pw, ph = 760, 530, 700, 440
panel(px, py, pw, ph, "④ 反复栽在同一类上（同一模块错 2 次以上）")
M = collections.defaultdict(lambda: [0, 0, []])
for r in rows:
    M[r["模块"]][0] += r["w"]; M[r["模块"]][1] += (not r["w"])
    if r["w"]: M[r["模块"]][2].append(f"{r['天']}Q{r['n']}")
# 显示「从没对过」的和「错 3 次以上」的，其余格子太小不进图
sel = [(m, v) for m, v in M.items() if v[1] == 0 and v[0] >= 2] + [(m, v) for m, v in M.items() if v[0] >= 3]
sel.sort(key=lambda kv: (-kv[1][0], kv[1][1]))
y = py + 68
for m, (w, ok, lst) in sel:
    never = (ok == 0)
    col = RED if never else "#374151"
    d.text((px + 24, y), f"{m}  错{w} 对{ok}" + ("  ← 从没对过" if never else ""), font=body, fill=col)
    d.text((px + 34, y + 21), "错在：" + "  ".join(lst), font=small, fill="#6b7280")
    y += 37
d.text((px + 24, y + 2), "另有 6 类只错 1 次且从没对过（辅助线、旋转与扇形、同余方程组等），样本 1 别当结论", font=small, fill="#9ca3af")
d.text((px + 24, y + 24), "App 里只做过 10 小题（4 道 Day 1 的，全错）—— 上面全是考卷数据，不是刷题记录", font=small, fill=DARK)
im.save("/tmp/aoshu5/stats-5days.png")
print("saved", im.size, "| ④ 显示", len(sel), "个模块，占位", y - py, "px")
