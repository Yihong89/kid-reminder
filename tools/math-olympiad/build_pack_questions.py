# -*- coding: utf-8 -*-
"""按模块生成题目册（两题一页，高图独占一页）—— 五个册子，68 道错题全覆盖。

版式规矩（家长定下的）：
- 每题给卷子里的原始裁图；选择题的选项本来就印在裁图上，绝不重打一遍占地方；
- 裁图太高（长宽比 > 0.45，整段文字的应用题）就独占一页，硬塞半页字会小到看不清；
- 剩下的竖向空间全部画成带横线的草稿区 —— 答案单独成册，题目册必须能直接写；
- 册子里只出现英文，模块中文名只在 Census 里用，这里一律换成英文说法。
"""
import os, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fitz
from kidlib import Book, M, W, H, BODY, BOLD, ITAL, INK, BLUE, CORAL, GREEN, FGREY, SKY, SIZE
from kidlib import wrap
from PIL import Image

DRILLS = os.path.expanduser("~/kidreminder/drills")
IMGROOT = os.path.expanduser("~/kidreminder/math-images")
ALL = json.load(open("/tmp/drill/packs.json"))          # 全部 68 道错题（按旧四分组）
MAP = json.load(open("/tmp/drill/module_map.json"))
MOD_EN, MOD_PACK, META = MAP["mod_en"], MAP["mod_pack"], MAP["packs"]
ORDER = ["geometry-ratios", "divisibility", "counting", "telescoping", "motion-games"]
CHECKS = ["1. Did they say 'at least one'?", "2. Can a side or a gap be 1 or 0?",
          "3. Is the shape a ring, so rotations repeat?", "4. Can two choices want the same thing?",
          "5. Did I arrange the actual people, not just the seats?",
          "6. Does my method work on a tiny version first?"]
BLURB = {
    "geometry-ratios": "Cut the figure into equal parts and share by ratio. Every one of these needs a line "
                       "you have to draw yourself - the paper never draws it for you.",
    "divisibility": "Last digits, the tests for 3 / 9 / 11, and sorting cases by remainder. This is where the "
                    "marks quietly disappear.",
    # 数字不写死：原先这里写 "the four colouring questions"，Day 8 之后染色只剩 3 道，
    # 册子还在说 4 道，孩子数一遍就觉得册子在编。具体数量交给下面的 tally 现算。
    "counting": "Order things, list them, subtract the doubles - the trap here is counting one"
                " shape twice, or forgetting that a rotation gives the same solid.",
    "telescoping": "Fractions that eat each other, sequences, and the 'largest possible' questions. Few "
                   "questions, but each one is a pattern worth memorising.",
    "motion-games": "Meeting twice on a track, taking turns until someone wins, and filling a number array. "
                    "Different stories, same habit: write the first two rounds down."}


def img(it):
    return it["image"] if it["image"].startswith("/") else os.path.join(IMGROOT, it["image"])


def ratio(path):
    with Image.open(path) as im:
        return im.height / im.width


def code_of(it):
    return "D%sQ%d" % (it["day"].split()[1], it["num"])


def item(b, it, top, bot):
    pg = b.pg
    kind = "circle ONE letter" if it["type"] == "mcq" else "write ONE number"
    pg.draw_rect(fitz.Rect(M, top, W - M, top + 26), color=(0.62, 0.72, 0.85), fill=(0.925, 0.955, 1.0),
                 width=0.8, radius=0.06)
    code = code_of(it)
    badge_w = 12 * len(code) + 12
    pg.draw_rect(fitz.Rect(M + 6, top + 5, M + 6 + badge_w, top + 21), color=BLUE, fill=BLUE, width=0.7, radius=0.28)
    pg.insert_text((M + 12, top + 17), code, fontname=BOLD, fontsize=10.5, color=(1, 1, 1))
    pg.insert_text((M + badge_w + 18, top + 16.5),
                   f'{it["day"]} - question {it["num"]}   ·   {MOD_EN[it["census_module"]]}',
                   fontname=BOLD, fontsize=10.2, color=BLUE)
    pg.insert_text((W - M - 118, top + 16.5), kind, fontname=ITAL, fontsize=9.8, color=CORAL)
    b.y = top + 32
    b.photo(img(it), maxw=W - 2 * M, maxh=bot - b.y - 92)
    wtop = b.y + 6
    if bot - wtop > 54:
        pg.draw_rect(fitz.Rect(M, wtop, W - M, bot), color=(0.78, 0.82, 0.87), width=0.6, radius=0.02)
        pg.insert_text((M + 8, wtop + 14), "your working  ->", fontname=ITAL, fontsize=9, color=FGREY)
        for n in range(int((bot - wtop - 32) // 22)):
            yy = wtop + 30 + n * 22
            pg.draw_line((M + 10, yy), (W - M - 10, yy), color=(0.85, 0.87, 0.9), width=0.5)


def build(slug, items):
    meta = META[slug]
    b = Book(footer="page")
    b.newpage()
    pg = b.pg
    y = M + 2
    pg.insert_text((M, y + 18), meta["en"], fontname=BOLD, fontsize=21, color=BLUE)
    y += 38
    days = sorted({int(x["day"].split()[1]) for x in items})
    dr = f"Days {days[0]} to {days[-1]}" if len(days) > 1 else f"Day {days[0]}"
    pg.insert_text((M, y + 12), f'{len(items)} questions you got wrong, from DEC Camp {dr}',
                   fontname=ITAL, fontsize=12.5, color=FGREY)
    y += 32
    tally = collections.Counter(MOD_EN.get(x["census_module"], x["census_module"]) for x in items)
    cnt = "   ".join(f"{c} x {m}" for m, c in sorted(tally.items(), key=lambda kv: (-kv[1], kv[0])))
    # 册子里只准英文：这里取的是 MOD_EN 的英文名，中文模块词不能漏进英文册子
    for i, t in enumerate([BLURB[slug], cnt,
                           "Ten minutes each. If it will not move, write the one line you are stuck on and move on.",
                           "The answers booklet follows the teacher's own board for every question, with the "
                           "skipped steps written out."]):
        yy = y + 16 + i * 28
        for j, ln in enumerate(wrap("-  " + t, BODY, 11.2, W - 2 * M)):
            pg.insert_text((M, yy + j * 15), ln, fontname=BODY, fontsize=11.2, color=INK)
    y += 16 + 3 * 28 + 4
    rows = [["code", "paper", "what it is about", "your answer"]]
    for it in sorted(items, key=lambda x: (x["day"], x["num"])):
        rows.append([code_of(it), it["day"], MOD_EN[it["census_module"]], ""])
    b.y = y + 12
    b.table(rows, colw=[52, 46, 262, 144], size=9.8, lead=21)
    pg = b.pg                      # 表格可能翻页，六检查框要画在活着的页上
    y = b.y + 10
    if y + 92 > H - M:
        b.newpage(); pg = b.pg; y = M
    pg.draw_rect(fitz.Rect(M, y, W - M, y + 92), color=(0.62, 0.72, 0.85), fill=(0.905, 0.945, 1.0), width=1.0,
                 radius=0.04)
    pg.insert_text((M + 12, y + 17), "Six checks - copy them to the top of your rough paper", fontname=BOLD,
                   fontsize=11, color=BLUE)
    for i, c in enumerate(CHECKS):
        pg.insert_text((M + 12 + (i % 2) * 250, y + 38 + (i // 2) * 19), c, fontname=BODY, fontsize=10.2, color=INK)

    order = sorted(items, key=lambda x: (x["day"], x["num"]))
    layout = ["full" if ratio(img(it)) > 0.45 else "half" for it in order]
    seq, i = [], 0
    while i < len(order):
        if layout[i] == "full":
            seq.append([order[i]]); i += 1
        elif i + 1 < len(order) and layout[i + 1] == "half":
            seq.append([order[i], order[i + 1]]); i += 2
        else:
            seq.append([order[i]]); i += 1
    ITEM_H = (H - 2 * M - 18) / 2
    for grp in seq:
        b.newpage()
        for k, it in enumerate(grp):
            top = M + k * (ITEM_H + 18)
            bot = top + ITEM_H if len(grp) == 2 else H - M
            item(b, it, top, bot)
        if len(grp) == 2:
            mid = M + ITEM_H + 9
            b.pg.draw_line((M, mid), (W - M, mid), color=(0.80, 0.83, 0.88), width=0.6, dashes="[3 3] 0")
    out = f"{DRILLS}/{slug}-questions.pdf"
    doc = b.finish(); doc.save(out)
    print(f'  {slug:16s} {len(order):>2} 题  {doc.page_count:>2} 页  {round(os.path.getsize(out)/1024):>4} KB'
          f'   高图独占 {sum(1 for l in layout if l == "full")} 页')


if __name__ == "__main__":
    os.makedirs(DRILLS, exist_ok=True)
    bags = {s: [] for s in ORDER}
    for v in ALL.values():
        for it in v:
            bags[MOD_PACK[it["census_module"]]].append(it)
    for s in ORDER:
        build(s, bags[s])
    print("  合计", sum(len(v) for v in bags.values()), "题")
