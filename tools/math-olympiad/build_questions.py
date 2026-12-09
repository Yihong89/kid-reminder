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
        "C3": "3 x 3 grid, every 2 x 2 corner block keeps a blank square",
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
for q in Q:
    day = "Day " + q["ref"].replace("decamp2026d", "").split("-")[0]
    num = "question " + q["ref"].split("-q")[1].lstrip("0")
    kind = "circle ONE letter, A to E" if q["type"] == "mcq" else "write ONE number"
    b.newpage()
    pg = b.pg
    # header bar
    pg.draw_rect(fitz.Rect(M, M, W - M, M + 34), color=(0.62, 0.72, 0.85), fill=(0.925, 0.955, 1.0), width=0.9,
                 radius=0.05)
    pg.draw_rect(fitz.Rect(M + 8, M + 7, M + 46, M + 27), color=BLUE, fill=BLUE, width=0.8, radius=0.25)
    pg.insert_text((M + 14, M + 22), q["code"], fontname=BOLD, fontsize=12, color=(1, 1, 1))
    pg.insert_text((M + 56, M + 21), day + " - " + num, fontname=BOLD, fontsize=11.5, color=BLUE)
    pg.insert_text((W - M - 200, M + 21), kind, fontname=ITAL, fontsize=10.5, color=CORAL)
    b.y = M + 46
    b.photo(os.path.join(IMG, q["image"]), maxh=430)
    if q["options"]:
        for i, o in enumerate(q["options"]):
            xoff = M + (i % 3) * ((W - 2 * M) / 3)
            b.pg.insert_text((xoff, b.y + 12 + (i // 3) * 19), o, fontname=BODY, fontsize=11, color=INK)
        b.y += 19 * ((len(q["options"]) + 2) // 3) + 10
    # working area
    top = b.y + 4
    bot = H - M - 6
    if bot - top > 90:
        pg.draw_rect(fitz.Rect(M, top, W - M, bot), color=(0.78, 0.82, 0.87), width=0.7, radius=0.02)
        pg.insert_text((M + 10, top + 18), "your working  ->", fontname=ITAL, fontsize=10, color=FGREY)
        for n in range(int((bot - top - 42) // 27)):
            yy = top + 38 + n * 27
            pg.draw_line((M + 12, yy), (W - M - 12, yy), color=(0.85, 0.87, 0.9), width=0.5)

doc = b.finish()
doc.save(OUT)
print("saved", OUT, doc.page_count, "pages", round(os.path.getsize(OUT) / 1024), "KB")
