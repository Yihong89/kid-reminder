# -*- coding: utf-8 -*-
"""Build the principles booklet (kid edition)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kidlib import Book, render, M, W, H, BODY, BOLD, ITAL, INK, BLUE, FGREY, SIZE, LEAD
from kid_principles import SECTIONS
import fitz

OUT = os.path.expanduser("~/kidreminder/tools/math-olympiad/colouring-counting-principles.pdf")

b = Book(footer="page")
b.newpage(header="")
pg = b.pg
# ---- cover ----
y = M + 4
pg.insert_text((M, y + 16), "How to never lose these marks again", fontname=BOLD, fontsize=23, color=BLUE)
y += 34
pg.insert_text((M, y + 12), "The ten ideas behind the colouring and counting questions", fontname=ITAL, fontsize=12.5, color=FGREY)
y += 34
pg.draw_rect(fitz.Rect(M, y, W - M, y + 62), color=(0.62, 0.72, 0.85), fill=(0.905, 0.945, 1.0), width=1.0, radius=0.05)
for i, t in enumerate(["Read ONE section a day - not three. Each one takes about eight minutes.",
                       "Do the 'you try it' on paper before you read the next section. That is not optional."]):
    pg.insert_text((M + 14, y + 20 + i * 22), "-  " + t, fontname=BODY, fontsize=11.2, color=INK)
y += 80
pg.insert_text((M, y), "What is inside", fontname=BOLD, fontsize=13, color=BLUE)
y += 8
rows = [["#", "the idea", "the question it unlocks"]]
hook = [("AND vs OR: multiply or add", "every single one of them"),
        ("Colouring a ring of boxes", "C1  (732)"),
        ("Count the bad ones instead", "C3  (416)"),
        ("Build it a column at a time", "C3 again, the teacher's way"),
        ("Turn a number rule into a picture", "C4  (8)"),
        ("Can one side be 1?", "C2  (42, not 27)"),
        ("The gap game", "P1  (43200)"),
        ("Fussy children sit first", "P2  (12240)"),
        ("Count by one number k", "P3  (7008)"),
        ("Six checks before you hand in", "all seven")]
for i, (a, c) in enumerate(hook, 1):
    rows.append([str(i), a, c])
b.y = y + 16
b.table(rows, colw=[30, 300, 173], size=10.6, lead=17.5)
y = b.y
pg.insert_text((M, y + 6), "Two promises", fontname=BOLD, fontsize=13, color=BLUE)
for i, t in enumerate(["Every number in this book is worked out in front of you. Nothing says 'it is easy to see'.",
                       "Every section ends with the exact question in your pack that it fixes, so you can go "
                       "straight back and re-do it."]):
    yy = y + 28 + i * 30
    for j, ln in enumerate(__import__("kidlib").wrap("-  " + t, BODY, 11, W - 2 * M)):
        pg.insert_text((M, yy + j * 15), ln, fontname=BODY, fontsize=11, color=INK)

for sec in SECTIONS:
    b.heading(sec["num"], sec["title"], sec["sub"])
    render(b, sec["blocks"], do_finish=False)
doc = b.finish()
doc.save(OUT)
print("saved", OUT, doc.page_count, "pages", round(os.path.getsize(OUT) / 1024), "KB")
