# -*- coding: utf-8 -*-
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
    have = [i for i in items if i["ref"] in SOLVED]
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
    for it in sorted(items, key=lambda x: (x["day"], x["num"])):
        d = SOLVED.get(it["ref"])
        rows.append([code_of(it), it["day"], MOD_EN[it["census_module"]],
                     key_only(d) if d else "not worked yet"])
    b.y = y + 12
    b.table(rows, colw=[52, 46, 250, 156], size=9.6, lead=21)

    for it in sorted(have, key=lambda x: (x["day"], x["num"])):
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
