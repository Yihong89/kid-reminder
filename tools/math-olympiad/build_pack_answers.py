# -*- coding: utf-8 -*-
# DEPRECATED（2026-12-10）：这本是文字优先的旧版，会把在架的
# ~/kidreminder/drills/<slug>-answers.pdf 盖回不含 Day 8 的旧内容。
# 现在在架的那本由 build_viz.py 生成（图优先，和网页同源）。
# 要改答案册就改 build_viz.py / route.py，不要跑这个。
"""按模块生成答案册：每题 = 老师板书那条路 + 补齐的分步 + 陷阱 + 程序校验 + 板书原图。

分步文字来自 /tmp/drill/solved/<idx>.json（每题一个 agent 读题图与板书写出并用程序对过），
这里只负责排版；哪题的 agent 说"板书看不清"或"和我的答案不一致"，就在页顶打一条提示，
不把话说满。
"""
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fitz
from kidlib import Book, M, W, H, BODY, BOLD, ITAL, INK, BLUE, CORAL, GREEN, FGREY, SKY, SAND, MINT, SIZE
from kidlib import wrap

DRILLS = os.path.expanduser("~/kidreminder/drills")
IMGROOT = os.path.expanduser("~/kidreminder/math-images")
ALL = json.load(open("/tmp/drill/packs.json"))
MAP = json.load(open("/tmp/drill/module_map.json"))
MOD_EN, MOD_PACK, META = MAP["mod_en"], MAP["mod_pack"], MAP["packs"]
ORDER = ["geometry-ratios", "divisibility", "counting", "telescoping", "motion-games"]
from kidlib import render
import kid_answers
# 染色/排列组合那 7 题早先已经写好并给过家长（kid_answers.ANSWERS，块语言就是 kidlib 的
# render），这里直接接过来，免得同一道题在两处各写一版对不上。
CODE2REF = {q["code"]: q["ref"] for q in json.load(open("/tmp/drill/seven.json"))}
LEGACY = {}
for a in kid_answers.ANSWERS:
    ref = CODE2REF.get(a["code"])
    if ref:
        LEGACY[ref] = a["blocks"]
print("  接手已有 worked answers:", sorted(LEGACY))

ITEMS = json.load(open("/tmp/drill/items.json"))            # idx -> 题
BYREF = {it["ref"]: it for it in ITEMS}

SOLVED = {}
for f in sorted(glob.glob("/tmp/drill/solved/*.json")):
    try:
        d = json.load(open(f, encoding="utf-8"))
        SOLVED[d["ref"]] = d
    except Exception as e:
        print("  读不了", f, e)


def code_of(it):
    return "D%sQ%d" % (it["day"].split()[1], it["num"])


def key_only(d):
    k = (d.get("key") or "").strip()
    return k


def build(slug, items):
    meta = META[slug]
    have = [i for i in items if i["ref"] in SOLVED or i["ref"] in LEGACY]
    b = Book(footer="page")
    b.newpage()
    pg = b.pg
    y = M + 2
    pg.insert_text((M, y + 18), meta["en"] + " - the answers", fontname=BOLD, fontsize=21, color=BLUE)
    y += 36
    for i, t in enumerate([
        "Every answer follows the road on the teacher's board, with the steps he skipped on the board written out.",
        "Read the numbered lines with a pencil, not with your eyes - copy each line onto paper and you will see "
        "where your own working stops.",
        "The last picture on each page is the teacher's own handwriting, so you can check his numbers against ours."]):
        yy = y + 16 + i * 28
        for j, ln in enumerate(wrap("-  " + t, BODY, 11.2, W - 2 * M)):
            pg.insert_text((M, yy + j * 15), ln, fontname=BODY, fontsize=11.2, color=INK)
    y += 16 + 3 * 28 + 8
    rows = [["code", "paper", "what it is about", "answer"]]
    LEGACY_KEY = {"decamp2026d4-q09": "D. 732", "decamp2026d5-q19": "42", "decamp2026d6-q09": "E. 322",
                  "decamp2026d7-q20": "8", "decamp2026d2-q22": "43200", "decamp2026d4-q20": "12240",
                  "decamp2026d7-q07": "D. 7008"}
    for it in sorted(items, key=lambda x: (x["day"], x["num"])):
        d = SOLVED.get(it["ref"])
        ans = key_only(d) if d else (LEGACY_KEY.get(it["ref"]) or "not worked yet")
        rows.append([code_of(it), it["day"], MOD_EN[it["census_module"]], ans])
    b.y = y + 12
    b.table(rows, colw=[52, 46, 250, 156], size=9.6, lead=21)

    for it in sorted(have, key=lambda x: (x["day"], x["num"])):
        if it["ref"] in LEGACY and it["ref"] not in SOLVED:
            # 老内容的 blocks 里没有页眉（当年是 build_answers 另外调的），这里补一节
            b.heading(code_of(it), MOD_EN[it["census_module"]],
                      f'{it["day"]} - question {it["num"]}   ·   marks {it.get("marks") or "-"}')
            # 老内容里的 ("photo","ans",...) 是占位，换成这题板书图的真路径
            blocks = [("photo", os.path.join(IMGROOT, it["answer_image"]), blk[2])
                      if blk[0] == "photo" and blk[1] == "ans" else blk for blk in LEGACY[it["ref"]]]
            render(b, blocks)
            continue
        d = SOLVED[it["ref"]]
        code = code_of(it)
        b.heading(code, MOD_EN[it["census_module"]], f'{it["day"]} - question {it["num"]}'
                  f'   ·   marks {it.get("marks") or "-"}')
        if not d.get("board_readable", True):
            b.note("Read with care: the teacher's handwriting on this one is only partly readable. The lines "
                   "below that come from the board are what can be made out for certain.")
        elif d.get("board_method"):
            b.rule("The teacher's road on the board: " + d["board_method"])
        for s in d.get("steps", []):
            b.para(s)
        b.answer(key_only(d) + ("" if d.get("key_matched", True) else "   (needs a second look - see the check)"))
        if d.get("trap"):
            b.trap("Where marks are lost: " + d["trap"])
        if d.get("verification"):
            b.tryit("Checked by computer: " + d["verification"])
        if d.get("concern") and d["concern"].strip() not in ("", "(无)"):
            b.note("Worth knowing: " + d["concern"])
        b.photo(os.path.join(IMGROOT, it["answer_image"]),
                caption=f"the teacher's own working for {code}", maxh=300)
    if not have:
        b.newpage(f"{meta['en']} - answers")
        b.para("The worked answers for this pack are still being checked against the teacher's board. "
               "The questions booklet is ready to print now.")
    out = f"{DRILLS}/{slug}-answers.pdf"
    doc = b.finish(); doc.save(out)
    print(f"  {slug:16s} 答案 {len(have):>2}/{len(items):>2} 题  {doc.page_count:>2} 页  "
          f"{round(os.path.getsize(out)/1024):>4} KB")


if __name__ == "__main__":
    os.makedirs(DRILLS, exist_ok=True)
    bags = {s: [] for s in ORDER}
    for v in ALL.values():
        for it in v:
            bags[MOD_PACK[it["census_module"]]].append(it)
    for s in ORDER:
        build(s, bags[s])
