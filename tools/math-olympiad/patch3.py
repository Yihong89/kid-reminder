# -*- coding: utf-8 -*-
"""Correct the C3 mathematics in the principles booklet.

The paper's rule has two halves - every 2 x 2 block must hold at least one blank AND
at least one coloured square. An earlier draft solved the half-rule and printed 416.
Verified this round: half-rule (no full block) = 417, both halves = 322 (teacher's
column table 5/6/8/6/6/8/6/5, sum of squares 322, brute force on all 512 boards
322), and 417 - 95 = 322. Rotation classes for the 322 boards = 66."""
import ast, json, textwrap

SRC = "/tmp/drill/kid_principles.py"

S3 = dict(
    num="3", title="Count the bad ones instead",
    sub="When the good ones look endless and the bad ones have a name, count the bad and take them away.",
    blocks=[
      ("p", "C3 asks: colour squares of a 3 x 3 grid so that EVERY 2 x 2 corner block has at least one blank square AND at least one coloured square. Read that twice - it is two rules standing in one sentence. A block that is completely coloured is wrong. A block that is completely blank is wrong too."),
      ("p", "Good colourings come in a thousand shapes, so do not try to list them. Bad colourings have names: a full block, or an empty block. Count those and take them away."),
      ("fig", "grid3", dict(pat=[[1, 1, 0], [1, 1, 0], [0, 0, 1]], block=(0, 0), note="full - breaks rule one")),
      ("cap", "Nine squares, two choices each: 2^9 = 512 boards in total. The red box is a board that breaks rule one."),
      ("fig", "grid3", dict(pat=[[0, 0, 1], [0, 0, 1], [1, 1, 1]], block=(0, 0), note="all blank - breaks rule two")),
      ("cap", "The red box here is completely blank. It breaks rule two, and it is the half of this question people skip."),
      ("p", "Start with rule one. If a block is full, its 4 squares are decided and the other 5 are free: 2^5 = 32 boards. There are 4 blocks, so you might take away 4 x 32 = 128. Careful - a board with two full blocks has just been thrown away twice, so put those back, then fix the triples, then the lot."),
      ("rule", "INCLUSION-EXCLUSION. Take away the single bad blocks. PUT BACK the pairs (each was thrown twice). Take away the triples (each was put back once too often). Put back the lot. The signs always march: minus, plus, minus, plus. For each group ask one question: how many squares are forced? Call that number u. Then the group has 2^(9-u) boards. Sort the groups by shape, because the shape decides u - but only if every group of that shape forces the same number of squares. If one forces a different number, count it alone."),
      ("p", "Do it tiny first, so the signs feel normal. Take a 2 x 2 grid and forbid a full top row and a full bottom row. All 16, minus the 4 with a full top row, minus the 4 with a full bottom row, plus back the 1 you threw twice: 16 - 4 - 4 + 1 = 9. Colour them in and count. Nine."),
      ("p", "Now the real grid, ruling out full blocks:"),
      ("tbl", [["group", "squares forced", "how many groups", "add or take"], ["nothing bad", "0", "1", "+ 2^9 = +512"], ["one block full", "4", "4", "- 4 x 2^5 = -128"], ["two blocks side by side", "6", "4", "+ 4 x 2^3 = +32"], ["two blocks corner to corner", "7", "2", "+ 2 x 2^2 = +8"], ["three blocks", "8", "4", "- 4 x 2^1 = -8"], ["all four blocks", "9", "1", "+ 2^0 = +1"], ["", "", "TOTAL", "417"]]),
      ("p", "So 417 boards obey rule one. Rule two is not done yet: from those 417 you must throw away every board that hides a completely blank block, and that takes out 95 more. 417 - 95 = 322."),
      ("note", "You can check that 95 from the other end. Swap the words coloured and blank - the grid does not care which name you give the two states. So the number of boards obeying rule two alone is 417 as well, and the leftover on that side is the same 95 seen in a mirror. Run the subtraction from both ends and they agree, which is a strong sign that nothing was double-counted."),
      ("trap", "Look at the options again: C is 417 and D is 416. Those are the two answers you get from reading half the rule - 417 is rule one only, and 416 is rule one with the empty board also removed. The setter put both traps on the shelf, and the right answer, 322, is not on it at all - so it is E. When a rule has two halves, underline both of them on the paper and tick each one off as you finish it."),
      ("try", "Tiny version of the real question: one 2 x 2 square, and that single block must be neither full nor empty. How many colourings? 16 boards, take away the all-coloured one and the all-blank one: 16 - 2 = 14."),
      ("p", "One more thing these counts assume: the board does not move, and the top-left square stays the top-left square. If a question says two boards count as the same when one is a turned copy of the other, you have to merge turned and flipped copies together, and you may only divide by 4 or 8 when no picture looks the same after a turn. For C3's 322 boards the merge leaves 66 groups - a patience job with a computer, not something to attempt at 10 past ten. Ask which kind the question wants before you count."),
    ])

S4 = dict(
    num="4", title="Build it a column at a time",
    sub="Test the rule on BOTH halves. That is exactly where this question bites.",
    blocks=[
      ("p", "Here is the second road through C3, and it is the one on your teacher's board. Build the grid one column at a time, and each time you add a column ask one thing: does it fit the column I already have?"),
      ("p", "The important part first. Two columns side by side make two 2 x 2 blocks, and each of those blocks must be neither full nor empty. So a column is judged ONLY by which of its rows are coloured. Nothing else about it matters. A column of 3 squares has 2 x 2 x 2 = 8 possibilities, and those eight are the entire memory you need to carry."),
      ("fig", "grid3", dict(pat=[[1, 0, 1], [1, 1, 0], [0, 1, 1]], cols=["col 1", "col 2", "col 3"])),
      ("cap", "Read a column as a 3-letter word: B = coloured, W = blank. The left column above reads BBW."),
      ("p", "Write the eight words and count how many of the eight can stand next to each one. Test both halves every time. Do it slowly for two of them:"),
      ("p", "Column BBB, three coloured squares. Its neighbour's TOP block is made of the neighbour's rows 1 and 2 next to two coloured squares, so that block is full exactly when the neighbour colours rows 1 and 2 too - that bans BBW and BBB. The BOTTOM block is full when the neighbour colours rows 2 and 3 - that bans WBB and BBB. Together the banned words are BBW, BBB, WBB: three of eight, so 5 fit. Rule two costs nothing here, because this column has no blank square, so no block touching it can ever be completely blank."),
      ("p", "Column WWW, three blanks. Now nothing can be full, because this column contributes no colour. Instead the top block goes blank exactly when the neighbour's top two squares are blank - banning WWB and WWW - and the bottom block goes blank when the neighbour's rows 2 and 3 are blank - banning BWW and WWW. Union: WWB, WWW, BWW - three banned, so again 5 fit. Rule two is the only rule that can bite here."),
      ("tbl", [["column", "BBB", "BBW", "BWB", "WBB", "WWB", "WBW", "BWW", "WWW"], ["fits beside", "5", "6", "8", "6", "6", "8", "6", "5"], ["squared", "25", "36", "64", "36", "36", "64", "36", "25"]]),
      ("p", "Now choose the MIDDLE column freely. The left column is then any word that fits beside it, and the right column is any word that fits beside it, and the left choice does not restrict the right one. So a middle column gives its number times itself, and the eight results add to 25 + 36 + 64 + 36 + 36 + 64 + 36 + 25 = 322. Counting all 512 boards by machine gives 322 as well, so this road is right."),
      ("trap", "Now see what a half-rule costs. If you test only 'not full' and forget 'not blank', the pale columns look free - WWB, BWW and WWW jump from 6, 6, 5 up to 8, 8, 8 - and your total becomes 417, a perfectly tidy number that is printed as option C. The arithmetic never broke. What broke was reading only half the sentence. That is why this section's advice is not 'be careful with sums'; it is 'underline every half of the rule and test each one'."),
      ("note", "The eight-word trick generalises: whenever a rule only looks at neighbours, write down the small pieces, count which pieces can touch which, and build up one piece at a time. It also tells you when you have been sloppy - if your row of counts does not match your teacher's, walk back through the words pair by pair instead of re-doing the total. And never copy a number you have not re-earned, including a number printed in this book."),
    ])

tree = ast.parse(open(SRC, encoding="utf-8").read())
sections = None
for node in tree.body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SECTIONS":
        sections = eval(compile(ast.Expression(node.value), SRC, "eval"), {"dict": dict, "set": set})

for i, sec in enumerate(sections):
    if sec["num"] == "3":
        sections[i] = S3
    elif sec["num"] == "4":
        sections[i] = S4

edits = [
  ("10", "1. Did they say 'at least one'?", "1. Does the rule have two halves?"),
  ("10", "C3 - the empty board is still in my count", "C3 - each block needs a blank AND a coloured square"),
  ("10", "417 not 416", "417 or 416, not 322"),
]
for sec in sections:
    for j, blk in enumerate(sec["blocks"]):
        if blk[0] == "tbl":
            rows = [[c for c in r] for r in blk[1]]
            for old, new in [(e[1], e[2]) for e in edits if e[0] == sec["num"]]:
                for r in rows:
                    for k, cell in enumerate(r):
                        if isinstance(cell, str) and old in cell:
                            r[k] = cell.replace(old, new)
            sec["blocks"][j] = ("tbl", rows)
        elif blk[0] in ("p", "rule", "trap", "try", "note") and sec["num"] == "10":
            t = blk[1]
            t = t.replace("C3: 417 = you kept the empty board, 416 = correct.",
                          "C3: 417 = you read only the first half of the rule, 416 = that plus dropping the empty board, 322 = correct.")
            sec["blocks"][j] = (blk[0], t)


def lit(text, indent=8):
    chunks = textwrap.wrap(text, width=96 - indent - 6) or [""]
    return "\n".join(" " * indent + json.dumps(c + " " if i < len(chunks) - 1 else c)
                     for i, c in enumerate(chunks))


def emit_block(blk):
    kind = blk[0]
    if kind in ("p", "rule", "trap", "try", "note"):
        return f'      ("{kind}",\n' + lit(blk[1]) + "),"
    if kind == "tbl":
        return '      ("tbl", [\n' + ",\n".join(" " * 15 + repr(r) for r in blk[1]) + "]),"
    if kind == "fig":
        kw = ", ".join(f"{k}={v!r}" for k, v in blk[2].items())
        return f'      ("fig", {blk[1]!r}, dict({kw})),'
    if kind == "cap":
        return '      ("cap",\n' + " " * 14 + lit(blk[1], 14).lstrip() + "),"
    raise ValueError(kind)


parts = ['# -*- coding: utf-8 -*-',
         '"""The principles booklet, written for a bright 11-13 year old.',
         'Short sentences. Every number shown. A picture before every rule."""',
         '', 'SECTIONS = [']
for sec in sections:
    parts.append(f'dict(num="{sec["num"]}", title={sec["title"]!r},')
    parts.append(f'     sub={sec["sub"]!r},')
    parts.append('     blocks=[')
    for blk in sec["blocks"]:
        parts.append(emit_block(blk))
    parts.append('     ]),')
parts.append("]")
open(SRC, "w", encoding="utf-8").write("\n".join(parts) + "\n")
ast.parse(open(SRC, encoding="utf-8").read())
print("§3 §4 已重写，§10 两行已改 ✓  段落总数:", sum(len(s['blocks']) for s in sections))
