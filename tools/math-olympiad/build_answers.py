# -*- coding: utf-8 -*-
"""Booklet 2 - the seven answers, worked slowly, with the teacher's handwriting."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fitz
from kidlib import Book, render, M, W, H, BODY, BOLD, ITAL, INK, BLUE, CORAL, GREEN, FGREY, SIZE
from kidlib import wrap
from kid_answers import ANSWERS

IMG = os.path.expanduser("~/kidreminder/math-images")
OUT = os.path.expanduser("~/kidreminder/tools/math-olympiad/colouring-counting-answers.pdf")
Q = {q["code"]: q for q in json.load(open("/tmp/drill/seven.json"))}

b = Book(footer="page")
# ---------------------------------------------------------------- cover
b.newpage()
pg = b.pg
y = M + 2
pg.insert_text((M, y + 18), "The answers, worked slowly", fontname=BOLD, fontsize=24, color=BLUE)
y += 40
pg.insert_text((M, y + 12), "Every step shown - nothing hidden behind 'clearly' or 'similarly'",
               fontname=ITAL, fontsize=12.5, color=FGREY)
y += 36
for t in ["Open this booklet only AFTER you have had a real go at the question. Looking at a worked answer "
          "before you try teaches you almost nothing - your brain has not asked the question yet.",
          "When you read a solution, hold a pencil. Put a tick by each line you can justify on your own. A line you "
          "cannot justify is the only line worth studying.",
          "At the bottom of most answer pages you will find the teacher's own handwriting from the lesson, so you "
          "can compare methods and not just answers."]:
    for j, ln in enumerate(wrap("-  " + t, BODY, 11.2, W - 2 * M)):
        pg.insert_text((M, y + 18 + j * 15), ln, fontname=BODY, fontsize=11.2, color=INK)
    y += 18 + 15 * len(wrap("-  " + t, BODY, 11.2, W - 2 * M)) + 10
y += 6
rows = [["", "question", "answer it should reach"]]
for a in ANSWERS:
    rows.append([a["code"], a["title"], a["key"]])
b.y = y + 8
b.table(rows, colw=[42, 300, 162], size=10.2, lead=19)
y = b.y + 12
NOTE = ("That question's rule has two halves: every 2 x 2 block must keep a blank square AND a coloured square. "
        "Read only the first half and you land on 417 or 416, both of which are printed as options. Read both and "
        "you land on 322, which is not on the list - so the answer is E, exactly as your teacher's board says. "
        "Pages 6 and 7 work it out twice.")
lines = wrap(NOTE, BODY, 10.6, W - 2 * M - 24)
boxh = 40 + 15 * len(lines) + 8
pg.draw_rect(fitz.Rect(M, y, W - M, y + boxh), color=(0.86, 0.66, 0.62), fill=(0.995, 0.94, 0.92), width=1.0,
             radius=0.05)
pg.insert_text((M + 12, y + 20), "One thing worth noticing on C3", fontname=BOLD, fontsize=11, color=CORAL)
for j, ln in enumerate(lines):
    pg.insert_text((M + 12, y + 40 + j * 15), ln, fontname=BODY, fontsize=10.6, color=INK)

# ---------------------------------------------------------------- answer pages
for a in ANSWERS:
    q = Q[a["code"]]
    day = "Day " + q["ref"].replace("decamp2026d", "").split("-")[0]
    b.heading(a["code"], a["title"], day + " - question " + q["ref"].split("-q")[1].lstrip("0"))
    blocks = []
    for blk in a["blocks"]:
        if blk[0] == "photo":
            blocks.append(("photo", os.path.join(IMG, q["answer_image"]), blk[2]))
        else:
            blocks.append(blk)
    render(b, blocks, do_finish=False)

doc = b.finish()
doc.save(OUT)
print("saved", OUT, doc.page_count, "pages", round(os.path.getsize(OUT) / 1024), "KB")
