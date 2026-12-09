# -*- coding: utf-8 -*-
"""Booklet 1 - the seven questions only (no answers)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fitz
from kidlib import Book, M, W, H, BODY, BOLD, ITAL, INK, BLUE, CORAL, GREEN, FGREY, SKY, SIZE
from kidlib import wrap

IMG = os.path.expanduser("~/kidreminder/math-images")
OUT = os.path.expanduser("~/kidreminder/tools/math-olympiad/colouring-counting-questions.pdf")
Q = json.load(open("/tmp/drill/seven.json"))

b = Book(footer="page")
# ---------------------------------------------------------- cover
b.newpage()
pg = b.pg
y = M + 2
pg.insert_text((M, y + 18), "Seven questions worth re-doing", fontname=BOLD, fontsize=24, color=BLUE)
y += 40
pg.insert_text((M, y + 12), "Colouring and counting - from your DEC Camp papers, Days 2 to 7",
               fontname=ITAL, fontsize=12.5, color=FGREY)
y += 34
for i, t in enumerate(["Try every question BEFORE you open the answers booklet. Give each one ten minutes.",
                       "Write your working on this page or on rough paper - the answer alone is worth almost nothing.",
                       "When you are done, the answers booklet works every step out slowly. The third booklet explains "
                       "the ideas behind them."]):
    yy = y + 18 + i * 30
    for j, ln in enumerate(wrap("-  " + t, BODY, 11.2, W - 2 * M)):
        pg.insert_text((M, yy + j * 15), ln, fontname=BODY, fontsize=11.2, color=INK)
y += 18 + 3 * 30 + 6

rows = [["code", "paper", "what it asks", "your answer"]]
what = {"C1": "six triangles round a point, four colours, neighbours different",
        "C2": "painted box cut into cubes - 12 cubes have two red faces",
        "C3": "3 x 3 grid - every 2 x 2 corner block keeps a blank square AND a coloured one",
        "C4": "4 x 4 grid of 1-4, side-neighbours add to a prime",
        "P1": "3 girls and 6 boys in a line, at least 2 boys between girls",
        "P2": "eight children in a line, three of them refuse certain seats",
        "P3": "football team, at most 3 substitutions, final eleven"}
for q in Q:
    rows.append([q["code"], "Day " + q["ref"].replace("decamp2026d", "").split("-")[0],
                 what[q["code"]], ""])
b.y = y + 14
b.table(rows, colw=[42, 44, 310, 108], size=10.0, lead=25)
y = b.y + 10
pg.draw_rect(fitz.Rect(M, y, W - M, y + 96), color=(0.62, 0.72, 0.85), fill=(0.905, 0.945, 1.0), width=1.0,
             radius=0.04)
pg.insert_text((M + 12, y + 18), "Six checks - copy them to the top of your rough paper", fontname=BOLD,
               fontsize=11, color=BLUE)
checks = ["1. Did they say 'at least one'?", "2. Can a side or a gap be 1 or 0?", "3. Is the shape a ring?",
          "4. Can two choices want the same thing?", "5. Did I arrange the actual people?",
          "6. Does my method work on a tiny version?"]
for i, c in enumerate(checks):
    pg.insert_text((M + 12 + (i % 2) * 250, y + 40 + (i // 2) * 20), c, fontname=BODY, fontsize=10.2, color=INK)

# ---------------------------------------------------------- question pages
# two questions to a page: each gets a slot, the paper crop is scaled to fit it,
# The three multiple-choice crops already carry their printed options, so those
# are not re-typed - repeating them just eats the working area. Fill-in crops get
# their line re-typed because the paper leaves only a blank.
OPTS_IN_CROP = {"C1", "C3", "P3"}

# and whatever height is left becomes the working area.
ITEM_H = (H - 2 * M - 18) / 2

def item(q, top, bot):
    day = "Day " + q["ref"].replace("decamp2026d", "").split("-")[0]
    num = "question " + q["ref"].split("-q")[1].lstrip("0")
    kind = "circle ONE letter, A to E" if q["type"] == "mcq" else "write ONE number"
    pg = b.pg
    pg.draw_rect(fitz.Rect(M, top, W - M, top + 26), color=(0.62, 0.72, 0.85), fill=(0.925, 0.955, 1.0),
                 width=0.8, radius=0.06)
    pg.draw_rect(fitz.Rect(M + 6, top + 5, M + 40, top + 21), color=BLUE, fill=BLUE, width=0.7, radius=0.28)
    pg.insert_text((M + 11, top + 17), q["code"], fontname=BOLD, fontsize=10.5, color=(1, 1, 1))
    pg.insert_text((M + 48, top + 16.5), day + " - " + num, fontname=BOLD, fontsize=10.5, color=BLUE)
    pg.insert_text((W - M - 176, top + 16.5), kind, fontname=ITAL, fontsize=9.8, color=CORAL)
    b.y = top + 32
    show_opts = bool(q["options"]) and q["code"] not in OPTS_IN_CROP
    opt_h = 15 * ((len(q["options"]) + 2) // 3) + 8 if show_opts else 0
    b.photo(os.path.join(IMG, q["image"]), maxw=W - 2 * M, maxh=bot - b.y - opt_h - 116)
    if show_opts:
        for i, o in enumerate(q["options"]):
            xoff = M + (i % 3) * ((W - 2 * M) / 3)
            b.pg.insert_text((xoff, b.y + 10 + (i // 3) * 15), o, fontname=BODY, fontsize=10, color=INK)
        b.y += opt_h
    wtop = b.y + 2
    if bot - wtop > 60:
        pg.draw_rect(fitz.Rect(M, wtop, W - M, bot), color=(0.78, 0.82, 0.87), width=0.6, radius=0.02)
        pg.insert_text((M + 8, wtop + 14), "your working  ->", fontname=ITAL, fontsize=9, color=FGREY)
        for n in range(int((bot - wtop - 32) // 22)):
            yy = wtop + 30 + n * 22
            pg.draw_line((M + 10, yy), (W - M - 10, yy), color=(0.85, 0.87, 0.9), width=0.5)

for pair in [Q[i:i + 2] for i in range(0, len(Q), 2)]:
    b.newpage()
    for k, q in enumerate(pair):
        top = M + k * (ITEM_H + 18)
        # a lone question on the last sheet gets the whole rest of the page
        bot = top + ITEM_H if len(pair) == 2 else H - M
        item(q, top, bot)
    if len(pair) == 2:
        mid = M + ITEM_H + 9
        b.pg.draw_line((M, mid), (W - M, mid), color=(0.80, 0.83, 0.88), width=0.6, dashes="[3 3] 0")

doc = b.finish()
doc.save(OUT)
print("saved", OUT, doc.page_count, "pages", round(os.path.getsize(OUT) / 1024), "KB")
