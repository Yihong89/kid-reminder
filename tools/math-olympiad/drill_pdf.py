#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the colouring & counting drill PDF (English): questions first, then worked
solutions (exam-style shortcuts, no computer enumeration) with the teacher's own
handwritten answer cropped from the solution paper under each one."""
import fitz, os, textwrap, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from principles import PRIN

IM = os.path.expanduser("~/kidreminder/math-images")
import PIL.Image
CACHE = "/tmp/drill/img"; os.makedirs(CACHE, exist_ok=True)
def pic(name, maxw=1250):
    """纸面上 7 英寸宽，150dpi 够了；原图 200dpi 的 PNG 直接嵌会撑到 30MB"""
    out = os.path.join(CACHE, name.replace(".png", ".jpg"))
    if not os.path.exists(out):
        im = PIL.Image.open(os.path.join(IM, name)).convert("RGB")
        if im.width > maxw:
            im = im.resize((maxw, round(im.height * maxw / im.width)), PIL.Image.LANCZOS)
        im.save(out, quality=82, optimize=True)
    return out
OUT = os.path.expanduser("~/kidreminder/tools/math-olympiad/drill-colouring-counting.pdf")
W, H, M = 595, 842, 46
BODY, BOLD = "helv", "hebo"

Q = [
 # tag, source label, options (or None), image, official key, my answer, agree?, solution lines
 dict(tag="C1", src="DEC Camp Day 4 - Q9 (multiple choice)",
      img="decamp2026d4-q09.png", key="D  (732)", mine="D  (732)", ok=True,
      opts=["A. 84","B. 240","C. 324","D. 732","E. None of above is correct"],
      stem="Four colours are used to colour the six triangles in the diagram; two adjacent triangles "
           "must be different colours. How many different methods of colouring are there?",
      sol=[
       "The six triangles around O form a RING: T1-T2-T3-T4-T5-T6-T1 (each triangle touches only its two "
       "neighbours along an edge, so only those two have to differ from it).",
       "Trick: colour round the ring and keep two running counts. Fix T1 first - 4 ways. Then for the triangle "
       "just coloured, count",
       "     s = ways that end on the SAME colour as T1,      d = ways that end on a DIFFERENT colour.",
       "To land on T1's colour you must come from a different colour, and there is only 1 way to do it:   s' = d.",
       "To land on a colour different from T1's: coming from s you may pick any of the 3 non-T1 colours; coming "
       "from d the colour you are standing on is already non-T1, so 2 remain:   d' = 3s + 2d.",
       "Start at T2 (it must differ from T1): s = 0, d = 3. Then step round:",
       "        T2:  s =  0,  d =   3        T3:  s =  3,  d =   6        T4:  s =   6,  d =  21",
       "        T5:  s = 21,  d =  60        T6:  s = 60,  d = 183",
       "The ring only closes when T6 differs from T1, so keep d = 183.   Total = 4 x 183 = 732.",
       "One-line check (the ring formula for n cells, k colours): (k-1)^n + (-1)^n (k-1) = 3^6 + 3 = 729 + 3 = 732.",
       "The teacher's board runs exactly this table - his last row is 60 next to three columns of 61, and "
       "4 x 3 x 61 = 732 = 4 x 183, the same numbers.",
      ]),
 dict(tag="C2", src="DEC Camp Day 5 - Q19 (fill in the blank)",
      img="decamp2026d5-q19.png", key="42", mine="42", ok=True, opts=None,
      stem="The length, width and height of a rectangular solid are positive integers. Its surface is painted "
           "red and it is cut into unit cubes. Exactly 12 small cubes have two red faces. What is the maximum "
           "volume of the original solid?",
      sol=[
       "A unit cube gets red faces only from the outside, so WHERE a cube sits decides how many faces are red. "
       "Split on whether an edge of the solid equals 1 - this is the case most people forget.",
       "Case 1, every edge >= 2. Two red faces happens only on an edge but not at a corner. The four edges of "
       "each direction contribute (a-2), (b-2), (c-2) cubes each:",
       "     4[(a-2) + (b-2) + (c-2)] = 12   ->   a + b + c = 9.",
       "Same sum, make them as close as possible for the biggest product: 3 x 3 x 3 = 27.",
       "Case 2, one edge = 1 (say a = 1). Now the solid is a single flat layer, and EVERY cube in it already owns "
       "a red top and a red bottom - two red faces. So the cubes with EXACTLY two red faces are the ones away "
       "from the rim of that layer:",
       "     (b-2)(c-2) = 12,   volume = b x c = (x+2)(y+2) where xy = 12.",
       "Factor pairs of 12:   1 x 12 -> 3 x 14 = 42;    2 x 6 -> 4 x 8 = 32;    3 x 4 -> 5 x 6 = 30.",
       "Push one factor to 1 - the further apart the pair, the bigger (x+2)(y+2) grows. Best is 42.",
       "Case 3, two edges = 1: a 1 x 1 x c rod, every cube has 4 or 5 red faces - can never give 12. Dead end.",
       "Maximum volume = 42. (Answering 27 means Case 2 was skipped - that is exactly the trap in this question.)",
      ]),
 dict(tag="C3", src="DEC Camp Day 6 - Q9 (multiple choice)",
      img="decamp2026d6-q09.png", key="E  (board total 322)", mine="D  (416)", ok=False,
      opts=["A. 64","B. 428","C. 417","D. 416","E. None of above is correct"],
      stem="Colour some squares of a 3 x 3 grid, at least one square coloured, so that every 2 x 2 sub-grid "
           "contains at least one uncoloured square. How many different ways are there?",
      sol=[
       "Count the COMPLEMENT with inclusion-exclusion - it is much shorter than building the pattern row by row. "
       "Name the four 2 x 2 corner blocks B1 (top left), B2 (top right), B3 (bottom left), B4 (bottom right); a "
       "way is bad if some block is fully coloured.",
       "Start from all 2^9 = 512 colourings. If a block is forced full, its 4 squares are fixed and the other 5 "
       "are free:   subtract 4 x 2^5 = 128.",
       "Add back pairs. B1 with B2 (and B1B3, B2B4, B3B4) cover 6 squares each -> 2^3; B1 with B4 (and B2 with "
       "B3) cover 7 -> 2^2:   add 4 x 8 + 2 x 4 = 40.",
       "Subtract triples: any three blocks cover 8 squares -> 2^1 each:   subtract 4 x 2 = 8.",
       "Add all four: the whole board is fixed -> add 1.",
       "     512 - 128 + 40 - 8 + 1 = 417   colourings with no full 2 x 2.",
       "The question asks for at least one square coloured, so drop the all-blank one:   417 - 1 = 416 -> D.",
       "Read the options: 417 (C) is the classic trap for forgetting the blank board, 416 (D) is the answer itself "
       "- which is a hint about what the setter had in mind.",
       "DIFFERENCE WORTH ASKING ABOUT, with a third opinion: the teacher's table runs over the 8 patterns of the "
       "middle column and gives 5, 6, 8, 6, 6, 8, 6, 5; he squares those and adds to 322, so he ticked E. Six of "
       "the eight entries are right. The three columns holding at most one coloured square are not: when the middle "
       "column has 0 or 1 coloured square, no 2 x 2 can be completed inside that column pair, so the column beside "
       "it may be ANY of the 8 patterns - the entries for WWB, BWW and WWW should be 8, 8, 8, not 6, 6, 5.",
       "     fixing those three cells: 25+36+64+36+64+64+64+64 = 417, and the shortfall is exactly",
       "     (64-36) + (64-36) + (64-25) = 28 + 28 + 39 = 95 = 417 - 322, to the unit.",
       "DeepSeek, asked the same question as a pure fill-in-the-blank with no options shown, answered 416 four times "
       "in a row (deepseek-chat at temperature 0 and at 0.7, deepseek-reasoner twice), by this same inclusion-"
       "exclusion. As a control, re-reading 'any 2 x 2 sub-grid' as 'any 2 rows crossed with any 2 columns' brings "
       "both DeepSeek and a straight 512-case enumeration out at 333 - so none of this is guesswork, and 322 is not "
       "the answer to any reading of the sentence. ",
       "Worth asking him to recheck the WWB, BWW and WWW columns - the app keeps his key (E) until he says otherwise.",
      ]),
 dict(tag="C4", src="DEC Camp Day 7 - Q20 (fill in the blank)",
      img="decamp2026d7-q20.png", key="8", mine="8", ok=True, opts=None,
      stem="Each square of the 4 x 4 grid is filled with a number from 1 to 4. Squares sharing a side or a vertex "
           "must hold different numbers, and squares sharing a side must hold numbers whose sum is prime. How many "
           "different ways are there?",
      sol=[
       "First work out what the prime condition really says. Sums of two different numbers from 1..4: "
       "1+2=3 prime, 1+3=4 no, 1+4=5 prime, 2+3=5 prime, 2+4=6 no, 3+4=7 prime.",
       "The two banned pairs {1,3} and {2,4} are exactly the two pairs of the SAME PARITY. So the rule is really: "
       "a side always joins an odd to an even - nothing more, nothing less.",
       "That forces a CHECKERBOARD: the four odd-square colours 1 and 3 sit on one colour of the board, 2 and 4 on "
       "the other. The board can be placed 2 ways (which colour class takes the odds).",
       "Now the vertex rule. Corner-touching squares are always on the SAME checkerboard colour, so inside the odd "
       "class the 1s and 3s must alternate across every corner contact; the even class (2s and 4s) the same.",
       "Draw the 8 odd squares and join the ones that touch at a corner: they form one connected ladder "
       "(2 squares per row, 4 rows, each rung joined to the two below). A connected ladder split into 2 values has "
       "only 2 valid colourings - pick the top square, everything else is forced.",
       "Same for the even ladder: 2 ways.",
       "     Total = 2 (checkerboard) x 2 (odd ladder) x 2 (even ladder) = 8.",
       "The teacher gets there the other way round - each 2 x 2 must contain 1..4, then his marked cells give "
       "A = 4, B = 1, C = 2, D = 1 and 4 x 2 = 8. Same eight boards.",
      ]),
 dict(tag="P1", src="DEC Camp Day 2 - Q22 (fill in the blank)",
      img="decamp2026d2-q22.png", key="43200", mine="43200", ok=True, opts=None,
      stem="3 girls and 6 boys stand in a line, with at least 2 boys between any two girls. How many different "
           "arrangements are there?",
      sol=[
       "Do the girls' SLOTS first, then fill in the people. Write the girls with the 4 gaps around them:   _ G _ G _ G _",
       "The two middle gaps must hold at least 2 boys each. Park those 4 boys there first (they are compulsory), "
       "leaving 6 - 4 = 2 boys free. Give the 2 free boys to the 4 gaps in any way - stars and bars:",
       "     C(2 + 4 - 1, 4 - 1) = C(5, 3) = 10   ways to choose how many boys go in each gap.",
       "(Which is the same as choosing the girls' 3 positions out of 9 with gaps of at least 3 - there are exactly "
       "10 of those: 147, 148, 149, 158, 159, 169, 258, 259, 269, 369.)",
       "Now the people: girls among themselves 3! = 6, boys among themselves 6! = 720.",
       "     10 x 6 x 720 = 43200.",
      ]),
 dict(tag="P2", src="DEC Camp Day 4 - Q20 (fill in the blank)",
      img="decamp2026d4-q20.png", key="12240", mine="12240", ok=True, opts=None,
      stem="8 people A, B, C, D, E, F, G, H stand in a line. A cannot take the 3 leftmost positions, B cannot take "
           "the 3 rightmost, and C cannot take either end. How many arrangements are there?",
      sol=[
       "Only A, B, C are restricted, so place THEIR positions first and multiply by 5! for the rest.",
       "Allowed positions per person (number the line 1..8):   A in {4,5,6,7,8} = 5;   B in {1,2,3,4,5} = 5;   "
       "C in {2,3,4,5,6,7} = 6.",
       "Ignore the clashes: 5 x 5 x 6 = 150 triples. Now remove triples where two people land on one position:",
       "     A = B  (both need {4,5})            -> 2 choices x 6 for C            = 12",
       "     A = C  (both need {4,5,6,7})        -> 4 choices x 5 for B            = 20",
       "     B = C  (both need {2,3,4,5})        -> 4 choices x 5 for A            = 20",
       "     all three equal (in {4,5})          -> 2,   added back after 3 double counts",
       "Clashing triples = 12 + 20 + 20 - 2 - 2 - 2 + 2 = 48, so clean triples = 150 - 48 = 102.",
       "     102 x 5! = 102 x 120 = 12240.",
       "This is the teacher's own route - his board ends with 102 x 5P5 = 12240.",
      ]),
 dict(tag="P3", src="DEC Camp Day 7 - Q7 (multiple choice)",
      img="decamp2026d7-q07.png", key="D  (7008)", mine="D  (7008)", ok=True, opts=["A. 1232","B. 1233","C. 7007","D. 7008","E. None of above is correct"],
      stem="11 players are on the field and 7 are substitutes. At most 3 players may be substituted; a player taken "
           "off cannot return. No one is sent off. How many different final sets of 11 could be on the field?",
      sol=[
       "Classify by k = how many players are taken off, k = 0, 1, 2, 3. Taking off k of the 11 and bringing on k of "
       "the 7 fixes the final eleven completely, and no final eleven can be produced two ways:",
       "     k = 0:  C(11,0) C(7,0) = 1 x 1     =     1",
       "     k = 1:  C(11,1) C(7,1) = 11 x 7     =    77",
       "     k = 2:  C(11,2) C(7,2) = 55 x 21    =  1155",
       "     k = 3:  C(11,3) C(7,3) = 165 x 35   =  5775",
       "     1 + 77 + 1155 + 5775 = 7008 -> D.",
       "Watch C = 7007: that is 7008 - 1, the trap for dropping the k = 0 case (nobody substituted at all).",
      ]),
]

def wrap(text, font, size, maxw):
    out, line = [], ""
    for word in text.split():
        t = (line + " " + word).strip()
        if fitz.get_text_length(t, fontname=font, fontsize=size) <= maxw:
            line = t
        else:
            out.append(line); line = word
    out.append(line); return out

def put(page, y, text, fontname=BODY, fontsize=10.5, lead=14, color=(0, 0, 0), x=M, indent=0):
    indent += (len(text) - len(text.lstrip())) * 3.4   # 数据里行首的空格 = 缩进
    text = text.strip()
    for ln in wrap(text, fontname, fontsize, W - 2 * M - indent):
        page.insert_text((x + indent, y), ln, fontname=fontname, fontsize=fontsize, color=color)
        y += lead
    return y

doc = fitz.open()
# ---- cover ----
pg = doc.new_page(width=W, height=H)
y = M + 6
y = put(pg, y, "DEC Camp 2026  -  Colouring & Permutations Drill", fontname=BOLD, fontsize=19)
y = put(pg, y + 4, "The 7 questions you keep getting wrong in these two families, with the teacher's own "
                   "handwritten answers attached - and my own worked solutions.", fontname=BODY, fontsize=11)
y += 8
pg.draw_line((M, y), (W - M, y), color=(0.6, 0.6, 0.6), width=0.8); y += 18
rows = [("Part I - Colouring & counting", None, None, None)]
for q in Q:
    rows.append((q["tag"], q["src"].replace(" (multiple choice)", " MC").replace(" (fill in the blank)", " FB"),
                 q["key"], q["mine"] + ("" if q["ok"] else "   <- differs")))
pg.insert_text((M, y), "Question", fontname=BOLD, fontsize=10.5)
pg.insert_text((M + 150, y), "Source", fontname=BOLD, fontsize=10.5)
pg.insert_text((M + 330, y), "Teacher's key", fontname=BOLD, fontsize=10.5)
pg.insert_text((M + 445, y), "My answer", fontname=BOLD, fontsize=10.5)
y += 6; pg.draw_line((M, y), (W - M, y), color=(0.85, 0.85, 0.85)); y += 15
for a, b, c, d in rows:
    if b is None:
        y = put(pg, y + 6, a, fontname=BOLD, fontsize=11, lead=16, color=(0.35, 0.35, 0.55)); continue
    pg.insert_text((M, y), a, fontname=BODY, fontsize=10.5)
    pg.insert_text((M + 150, y), b, fontname=BODY, fontsize=10.5)
    pg.insert_text((M + 330, y), c, fontname=BODY, fontsize=10.5)
    pg.insert_text((M + 445, y), d, fontname=BODY, fontsize=10.5, color=(0, 0, 0) if "differs" not in d else (0.75, 0.1, 0.1))
    y += 18
y += 10
pg.draw_line((M, y), (W - M, y), color=(0.85, 0.85, 0.85)); y += 20
y = put(pg, y, "How to use this", fontname=BOLD, fontsize=13)
for t in [
  "Pages 2-8 are the questions only - do them on paper first, in silence, no calculator. Give each one 6 minutes; "
  "that is what the exam allows.",
  "Pages 9-15 are the answers. Each one has my step-by-step method written the way you are meant to do it in the "
  "exam (a recurrence, a case split, inclusion-exclusion, a parity board, gaps, restricted positions) - no "
  "listing every case on earth, because that cannot be done in an exam hall.",
  "Under each of my solutions is the teacher's actual handwriting from the solution paper, so you can compare the "
  "route, not just the number.",
  "Pages 16 onwards are the principles these seven questions are built on, each with a small practice question. "
  "Read that part before doing the questions a second time.",
  "I got 6 of the 7 the same as the teacher. On C3 (Day 6 Q9) my count is 416, which is option D, while the "
  "teacher's table totals 322 and he ticked E. My working is on page 11 - worth showing him.",
  "Two habits worth fixing, straight from these seven: (1) always ask whether a dimension can equal 1 before you "
  "maximise (C2); (2) when a question says 'at least one', the all-empty case is the last thing to subtract (C3).",
]:
    y = put(pg, y, "-  " + t, fontname=BODY, fontsize=10.5)
    y += 3
# ---- question pages ----
for i, q in enumerate(Q, 1):
    pg = doc.new_page(width=W, height=H)
    y = M
    y = put(pg, y, f"{q['tag']}   {q['src']}", fontname=BOLD, fontsize=13.5)
    # 图本身就是原卷那一段，题干和选项都在里面 —— 别再打字重复一遍
    y += 2
    im = fitz.open(pic(q["img"]))
    w, h = im[0].rect.width, im[0].rect.height
    scale = min((W - 2 * M) / w, (H - y - M - 24) / h)
    box = fitz.Rect(M, y + 10, M + w * scale, y + 10 + h * scale)
    pg.insert_image(box, filename=pic(q["img"]))
    pg.insert_text((M, H - M + 10), f"Page {i+1}  -  question {q['tag']}   (my solution and the teacher's handwriting: page {i+8})", fontname=BODY, fontsize=8.5, color=(0.5,0.5,0.5))
# ---- answer pages ----
for i, q in enumerate(Q, 1):
    pg = doc.new_page(width=W, height=H)
    y = M
    pg.draw_rect(fitz.Rect(M, y - 4, W - M, y + 18), color=(0.8, 0.8, 0.8), fill=(0.96, 0.96, 0.98), width=0.7)
    pg.insert_text((M + 6, y + 10), f"{q['tag']}   {q['src']}   -   teacher's key: {q['key']}   |   mine: {q['mine']}", fontname=BOLD, fontsize=11.5, color=(0, 0, 0) if q["ok"] else (0.75, 0.1, 0.1))
    y += 30
    for t in q["sol"]:
        y = put(pg, y, t, fontname=BODY, fontsize=10.5, lead=13.5)
        y += 4.5
    y += 8
    im = fitz.open(pic(q["img"].replace(".png", "-ans.png")))
    w, h = im[0].rect.width, im[0].rect.height
    avail = H - y - M - 16
    scale = min((W - 2 * M) / w, avail / h)
    if scale >= 0.4:
        pg.draw_line((M, y - 2), (W - M, y - 2), color=(0.8, 0.8, 0.8), width=0.7)
        pg.insert_text((M, y + 8), "Teacher's own working, from the solution paper:", fontname=BOLD, fontsize=9, color=(0.4, 0.4, 0.4))
        box = fitz.Rect(M, y + 14, M + w * scale, y + 14 + h * scale)
        pg.insert_image(box, filename=pic(q["img"].replace(".png", "-ans.png")))
    else:
        put(pg, y + 8, "(the teacher's handwriting runs over the page break - see the answer crop in the app)", fontname=BODY, fontsize=9)
    pg.insert_text((M, H - M + 10), f"Page {i+8}  -  answer {q['tag']}", fontname=BODY, fontsize=8.5, color=(0.5,0.5,0.5))

# ---------------- Part III: the principles ----------------
def newsec_page():
    p = doc.new_page(width=W, height=H)
    p.draw_line((M, M - 12), (W - M, M - 12), color=(0.8, 0.8, 0.8), width=0.7)
    p.insert_text((M, M - 22), "Part III  -  What you actually have to know", fontname=BOLD, fontsize=9, color=(0.4, 0.4, 0.4))
    return p, M + 16

pg = doc.new_page(width=W, height=H)
y = M + 6
y = put(pg, y, "Part III  -  What you actually have to know", fontname=BOLD, fontsize=19)
y = put(pg, y + 4, "Ten principles behind the seven questions: the recipe, the trap it defends against, and a small "
                   "practice question with its answer.", fontname=BODY, fontsize=11)
y += 10
pg.draw_line((M, y), (W - M, y), color=(0.85, 0.85, 0.85)); y += 18
for t in ["Read it in order. Sections 1 and 3 are used by almost every question in this pack; 2, 4 and 5 are the three "
          "colouring ideas, and C1, C3 and C4 each turn on one of them.",
          "Do the Drill line at the end of each section on paper before moving on. If the drill does not come out, "
          "re-read the section instead of skipping ahead.",
          "Every number here was recomputed by hand, then the whole part was proof-read by DeepSeek (deepseek-chat and "
          "deepseek-reasoner). One of its corrections was wrong and is left wrong on purpose - see the caution at the "
          "end of section 4. Never accept a checker, human or machine, without re-deriving the step yourself.",
          "Section 10 is the exam checklist: learn it as six questions to ask yourself, not as a paragraph to read."]:
    y = put(pg, y, "-  " + t, fontname=BODY, fontsize=10.5); y += 3
pg.insert_text((M, H - M + 10), "Page 16  -  Part III opens here", fontname=BODY, fontsize=8.5, color=(0.5, 0.5, 0.5))

pg, y = newsec_page()
for sec in PRIN:
    if y + 30 > H - M - 60:
        pg, y = newsec_page()
    pg.draw_rect(fitz.Rect(M, y - 3, W - M, y + 17), color=(0.8, 0.8, 0.8), fill=(0.955, 0.96, 0.985), width=0.7)
    pg.insert_text((M + 6, y + 10), sec["head"], fontname=BOLD, fontsize=11.5)
    y += 26
    for t in sec["body"]:
        lead = 13.0
        ind = (len(t) - len(t.lstrip())) * 3.4
        nlines = len(wrap(t.strip(), BODY, 10.2, W - 2 * M - ind))
        if y + nlines * lead > H - M - 14:
            pg, y = newsec_page()
        y = put(pg, y, t, fontname=BODY, fontsize=10.2, lead=lead)
        y += 3.5
    y += 4
doc.save(OUT)
print("saved", OUT, doc.page_count, "pages")
