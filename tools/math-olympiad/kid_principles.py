# -*- coding: utf-8 -*-
"""The principles booklet, written for a bright 11-13 year old.
Short sentences. Every number shown. A picture before every rule."""

SECTIONS = [
dict(num="1", title="AND means multiply, OR means add",
     sub="The two golden rules. Everything else in this book is built on them.",
     blocks=[
      ("p",
        "You have 2 shirts and 3 pairs of trousers. How many different outfits can you "
        "wear? You pick a shirt AND trousers, so you multiply: 2 x 3 = 6. You do not add. "
        "Picture it as a table: each shirt is a row, each pair of trousers is a column, and "
        "every box in the table is one outfit - 2 rows x 3 columns = 6 boxes."),
      ("p",
        "Now your mum says: wear the red shirt OR the blue shirt. One choice, outfit "
        "finished. That is 1 + 1 = 2. Do not multiply here. You are choosing ONE finished "
        "outfit, not doing two steps."),
      ("rule",
        "AND (do this, then do that) -> MULTIPLY.     OR (this finished answer, or that "
        "one) -> ADD. Before you write any number, ask: 'is this one whole choice, or one "
        "step of a bigger choice?' Steps get multiplied. Whole finished choices get added."),
      ("p",
        "Here is the trap, in a question that looks easy. How many 3-digit numbers have "
        "three DIFFERENT digits and are even? The last digit must be 0, 2, 4, 6 or 8 - five "
        "choices. So you write 5 x 9 x 8 = 360 and feel clever. That 360 is wrong."),
      ("p",
        "Why? Because one choice can change how many choices another one has. The first "
        "digit is not allowed to be 0. So if the last digit is 0, the first digit has 9 "
        "choices left. If the last digit is 2, the first digit may still be 0, but one "
        "digit is already used, so the count changes. When that happens, split into cases "
        "and add the cases:"),
      ("tbl", [
               ['case', 'last digit', '1st digit', 'middle', 'ways'],
               ['A', '2, 4, 6 or 8', '8 left (not 0, not it)', '8 left', '4 x 8 x 8 = 256'],
               ['B', '0', '9 left (anything but 0)', '8 left', '1 x 9 x 8 = 72'],
               ['', 'TOTAL', '', '', '256 + 72 = 328']]),
      ("try",
        "Two girls and five boys stand in a line. How many lines have the girls NOT next to "
        "each other? Hint: glue the two girls into one block and count the lines where they "
        "ARE together. All lines 7! = 5040. Glued: 6! x 2 = 1440. Answer 5040 - 1440 = "
        "3600."),
      ("p",
        "Notice what that hint did: count everything, then take the bad ones away. That "
        "trick is so useful it gets its own section - section 3."),
     ]),
dict(num="2", title="The necklace problem: colouring a ring",
     sub="A line of boxes is easy. Bend it into a ring and the last box becomes a monster.",
     blocks=[
      ("p",
        "Take 6 boxes in a line and paint them with 4 colours so no two neighbours match. "
        "Box 1: any of 4. Box 2: any except box 1's colour - 3 left. Box 3: 3 left. Same "
        "for 4, 5 and 6. So 4 x 3 x 3 x 3 x 3 x 3 = 972. Easy, and nobody can fool you "
        "here."),
      ("fig", 'line', dict(n=6)),
      ("cap",
              "In a line, every box after the first just avoids the one before it. Straight "
              "multiply."),
      ("p",
        "Now bend that line into a ring - like the six triangles round the centre O in "
        "question C1. Suddenly the last box has TWO neighbours: the box before it AND box "
        "1. That extra rule is what breaks the easy multiply."),
      ("fig", 'ring', dict()),
      ("cap",
              "C1's real shape: T1 touches T2, T2 touches T3 ... and T6 touches T1. That "
              "last touch is the trouble."),
      ("p",
        "Why can't you just say 'the last box avoids two colours, so 2 choices'? Because "
        "sometimes box 5 already used box 1's colour, and sometimes it did not. If box 5 "
        "used box 1's colour, the last box avoids only one colour, so it has 3 choices. If "
        "box 5 did not, the last box avoids two colours, so it has 2. Those are two cases "
        "with two different answers, so count them apart. That is the whole trick:"),
      ("rule",
        "Go round the ring one box at a time, and keep TWO counts about the box you just "
        "painted. s = ways that end in the SAME colour as box 1. d = ways that end in a "
        "DIFFERENT colour. To add the next box:  new s = old d.   new d = 3 x old s + 2 x "
        "old d.  Why? From s, three new colours are allowed. From d, only two, because one "
        "of the three is the colour you are standing on. And why is new s just the old d? "
        "Because you can only finish the same as box 1 if the box before was different from "
        "box 1."),
      ("p",
        "Start at box 2. It must differ from box 1, so s = 0 and d = 3. Then just do the "
        "arithmetic one box at a time. In the exam, draw this little table - 30 seconds, "
        "very hard to get wrong:"),
      ("tbl", [
               ['box', 'new s  ( = old d )', 'new d  ( = 3 x old s + 2 x old d )'],
               ['2', 's = 0', 'd = 3    it must differ from box 1'],
               ['3', 's = 3', 'd = 3 x 0 + 2 x 3 = 6'],
               ['4', 's = 6', 'd = 3 x 3 + 2 x 6 = 21'],
               ['5', 's = 21', 'd = 3 x 6 + 2 x 21 = 60'],
               ['6', 's = 60', 'd = 3 x 21 + 2 x 60 = 183']]),
      ("p",
        "The ring only closes if box 6 differs from box 1, so keep the d number: 183. And "
        "box 1 could have been any of 4 colours, so 4 x 183 = 732. That is answer D in C1. "
        "Your teacher's board is the very same walk, written shorter: his last row has 60 "
        "next to three columns of 61, and 3 x 61 = 183."),
      ("note",
        "Here is a shortcut on top of this: a ring of n boxes with k colours has (k-1)^n + "
        "(-1)^n x (k-1) ways. For C1: 3^6 + 3 = 729 + 3 = 732. Identical answer. But only "
        "use the shortcut once you can rebuild it from the table. In an exam the table is "
        "the thing you can redo when your hand shakes."),
      ("try",
        "A round cake is cut into 5 pieces. Paint the pieces with 3 colours, neighbours "
        "different. Walk round with the table, then check with the shortcut: 2^5 - 2 = 30 "
        "ways."),
      ("trap",
        "Read C1's wrong answers as a map of mistakes. 84 is the ring of FOUR boxes (3^4 + "
        "3) - you lost a box. 324 = 4 x 3^4 is a straight CHAIN of five boxes - you forgot "
        "the ring closes AND lost a box. 240 is the ring of FIVE boxes with four colours "
        "(3^5 - 3). So when your answer is sitting there in the list A to E, do not smile "
        "yet: go and find which mistake makes it."),
     ]),
dict(num="3", title="Count the bad ones instead",
     sub="When the good ones look endless and the bad ones have a name, count the bad and take them away.",
     blocks=[
      ("p",
        "C3 asks: colour some squares of a 3 x 3 grid so that EVERY 2 x 2 corner block has "
        "at least one blank square. How many colourings? Try to list the good ones and you "
        "get lost, because a good colouring can look a thousand ways."),
      ("p",
        "But a bad colouring has a name: some block is completely filled. That you can "
        "grab. So count everything, then take the bad ones away."),
      ("fig", 'grid3', dict(pat=[[1, 1, 0], [1, 1, 0], [0, 0, 1]], block=(0, 0), note='this block is full - bad!')),
      ("cap",
              "9 squares, 2 choices each: 2^9 = 512 colourings in all. The red box shows "
              "one way of being bad."),
      ("p",
        "If a block is full, its 4 squares are decided and the other 5 are free: 2^5 = 32. "
        "There are 4 blocks (top left, top right, bottom left, bottom right), so take away "
        "4 x 32 = 128."),
      ("p",
        "Careful - we just threw something away TWICE. The colouring where BOTH the top- "
        "left block and the top-right block are full was counted once under top-left and "
        "once under top-right. So put those back."),
      ("rule",
        "INCLUSION-EXCLUSION. Take away the single bad blocks. PUT BACK the pairs (each was "
        "thrown away twice). Take away the triples (each was put back once too often). Put "
        "back the lot. The signs always march: minus, plus, minus, plus. Try it on "
        "something tiny first. On a 2 x 2 grid, say a full top row is not allowed and a "
        "full bottom row is not allowed: all 16, minus the 4 with a full top row, minus the "
        "4 with a full bottom row, plus back the 1 you threw away twice. 16 - 4 - 4 + 1 = "
        "9. Colour them in and count: 9."),
      ("p",
        "For each group ask one question: how many squares are forced? Call that number u. "
        "Then the group has 2^(9-u) colourings, because the other 9-u squares stay free. "
        "Sort the groups by shape - the shape decides u. You may sort by shape only if "
        "every group of that shape forces the same number of squares. If one forces a "
        "different number, count it alone."),
      ("tbl", [
               ['group', 'squares forced', 'how many groups', 'add or take'],
               ['nothing bad', '0', '1', '+ 2^9 = +512'],
               ['one block full', '4', '4', '- 4 x 2^5 = -128'],
               ['two blocks, side by side', '6', '4', '+ 4 x 2^3 = +32'],
               ['two blocks, corner to corner', '7', '2', '+ 2 x 2^2 = +8'],
               ['three blocks', '8', '4', '- 4 x 2^1 = -8'],
               ['all four blocks', '9', '1', '+ 2^0 = +1'],
               ['', '', 'TOTAL', '417']]),
      ("p",
        "So 417 colourings have no full block. But C3 also says at least one square IS "
        "coloured - and the empty board, with nothing coloured at all, is hiding inside "
        "those 417. Take it out: 417 - 1 = 416."),
      ("trap",
        "That last step is the whole difference between 417 and 416, and 417 is printed "
        "right there in the options as C. Whenever a question says 'at least one', the "
        "completely-empty answer is a separate item. Write 'at least one = take away the "
        "empty one' at the top of your rough paper in every test."),
      ("try",
        "A 2 x 2 grid. Colour at least one square, but you may not fill the whole 2 x 2. "
        "How many ways? All 2^4 = 16, take the empty one (1), take the full one (1). Answer "
        "14. Same rhythm, tiny numbers - do it until minus-then-plus feels automatic."),
      ("p",
        "One more thing these counts assume: the board does not move, and square 1 is "
        "always the top-left one. Sometimes a question says two boards count as the SAME "
        "board if one is a turned copy of the other. That is a harder question. You would "
        "have to merge the turned copies together, and you may only divide by 4 or 8 when "
        "no picture looks the same after a turn. For C3's 416 boards the merge gives 114 "
        "groups - worked out with patience and a computer, not something to attempt in an "
        "exam. Ask which kind the question wants before you count."),
     ]),
dict(num="4", title="Build it a column at a time",
     sub="Keep only the information the rule can use. That one idea solves a whole family of puzzles.",
     blocks=[
      ("p",
        "There is a second way to do C3, and it is the way your teacher's board tried. "
        "Build the grid one column at a time, and each time you add a column ask only one "
        "thing: does it fit the column I already have?"),
      ("p",
        "Now the important part. Two columns side by side break the rule when some 2 x 2 "
        "between them is full - and that means two NEXT-DOOR rows are coloured in BOTH "
        "columns. So a column is judged ONLY by which of its rows are coloured, when two "
        "coloured rows sit next to each other. Nothing else about it matters. A column of 3 "
        "squares has 2 x 2 x 2 = 8 possibilities, and those eight are the entire memory you "
        "need to carry."),
      ("fig", 'grid3', dict(pat=[[1, 0, 1], [1, 1, 0], [0, 1, 1]], cols=['col 1', 'col 2', 'col 3'])),
      ("cap",
              "Read a column as a 3-letter word: B = coloured, W = blank. The left column "
              "above reads BBW."),
      ("p",
        "So write the eight words and, under each one, count how many of the eight fit "
        "beside it. Do it by hand - about ten seconds of looking:"),
      ("tbl", [
               ['column', 'what the rule forbids in its neighbour', 'fits beside'],
               ['BBB', 'no BB in rows 1-2, and no BB in rows 2-3', '5'],
               ['BBW', 'no BB in rows 1-2', '6'],
               ['WBB', 'no BB in rows 2-3', '6'],
               ['BWB', 'nothing - its middle square is blank', '8'],
               ['WBW', 'nothing - one square cannot be half a pair', '8'],
               ['WWB', 'nothing - same reason', '8'],
               ['BWW', 'nothing - same reason', '8'],
               ['WWW', 'nothing at all', '8']]),
      ("p",
        "Now build a 3-column grid. Choose the MIDDLE column. The left column is then "
        "chosen freely from the ones that fit it, and the right column is chosen freely "
        "from the ones that fit it, and the left choice does not care what the right one "
        "did. So a middle column gives (fits beside) x (fits beside) - its number times "
        "itself. Add the eight:"),
      ("tbl", [
               ['middle', 'BBB', 'BBW', 'BWB', 'WBB', 'WWB', 'WBW', 'BWW', 'WWW', 'total'],
               ['squared', '25', '36', '64', '36', '64', '64', '64', '64', '417']]),
      ("p",
        "417, minus the empty board, is 416 - the same answer section 3 reached by a "
        "completely different road. When two different roads give the same number, you can "
        "stop worrying: that number is right."),
      ("trap",
        "This is also exactly where the teacher's board went wrong. His table has 6, 6 and "
        "5 for the last three columns instead of 8, 8 and 8, so his total lands on 322. "
        "What he forgot: when a column is empty, or holds only one coloured square, the "
        "rule cannot be broken at all - you cannot build a 2 x 2 out of nothing. Fixing "
        "those three squares adds exactly 95, which is 417 - 322 to the unit. The lesson is "
        "bigger than the arithmetic: whenever part of your picture is empty, ask out loud "
        "'can the rule even be broken here?'"),
      ("note",
        "A caution about trusting people who check your work - including me, and including "
        "a computer. While this book was being written, a computer model insisted that only "
        "5 columns fit beside BWB. It is wrong. It looked for two coloured squares next to "
        "each other in the NEIGHBOUR, and forgot that BWB itself has a blank middle square "
        "- so every 2 x 2 crossing that boundary hits a blank. The answer is 8, and you can "
        "write all eight out in ten seconds to see it for yourself. Never copy a correction "
        "you have not re-earned."),
     ]),
dict(num="5", title="Turn the number rule into a picture",
     sub="'The sum must be a prime' sounds like arithmetic. It is really a chessboard.",
     blocks=[
      ("p",
        "C4: fill a 4 x 4 grid with the numbers 1 to 4. Two squares sharing a SIDE must add "
        "to a prime. Two squares touching at a CORNER must hold different numbers. How many "
        "ways to fill it?"),
      ("p",
        "Do not try to fill it square by square: that is 4 to the power of 16, which is 4 "
        "billion, and nobody counts that in an exam. Attack the RULE instead. There are "
        "only six pairs of different numbers, so write them all down once:"),
      ("tbl", [
               ['pair', 'sum', 'allowed?'],
               ['1 and 2', '3', 'yes - prime'],
               ['1 and 3', '4', 'NO'],
               ['1 and 4', '5', 'yes'],
               ['2 and 3', '5', 'yes'],
               ['2 and 4', '6', 'NO'],
               ['3 and 4', '7', 'yes']]),
      ("p",
        "Now stare at the two forbidden pairs: {1,3} and {2,4}. Now look at those two "
        "forbidden pairs again. They are exactly the pairs where both numbers are odd, or "
        "both are even. Why does that matter? Odd + odd is even, and even + even is even. "
        "The only even prime is 2, and two different numbers from 1 to 4 can never make 2. "
        "So those pairs can never sit side by side. The 'prime' rule was never really about "
        "primes. Stripped bare it says: an ODD must always touch an EVEN. That is a shape, "
        "not a sum."),
      ("fig", 'grid4', dict(nums=[[1, 2, 1, 2], [4, 3, 4, 3], [1, 2, 1, 2], [4, 3, 4, 3]], parity=True)),
      ("cap",
              "Odd numbers live on one colour of the chessboard, even numbers on the other. "
              "Two ways to place that: dark for the odds, or light for the odds."),
      ("p",
        "Next, the corner rule. Two squares that touch at a corner are always the SAME "
        "chessboard colour (try it on paper, it is a five-second experiment). So the corner "
        "rule only talks to the odd squares among themselves: inside them, 1 and 3 must "
        "differ across every corner contact. The even squares do the same with 2 and 4."),
      ("p",
        "Now draw the 8 odd squares and join with a line every pair that touches at a "
        "corner. You get one single connected net - no square is cut off from any other:"),
      ("fig", 'ladder', dict(vals=[1, 1, 3, 3, 1, 1, 3, 3])),
      ("cap",
              "The net is connected, so one choice feeds the next and the next. Pick any "
              "one square's number and the WHOLE net is forced. 2 ways, not 2 to the power "
              "of 8."),
      ("rule",
        "If a net of squares is CONNECTED (you can walk along the lines from any square to "
        "any other) and has no odd loop in it, then filling it with 2 values so that joined "
        "squares differ has exactly 2 ways - choose one square and everything else follows. "
        "So C4 = 2 (which colour takes the odds) x 2 (odd net) x 2 (even net) = 8."),
      ("trap",
        "The words 'connected' and 'no odd loop' are not decoration. Force a ring of 5 "
        "squares to alternate 1, 3, 1, 3, ... and the last one meets a 1: 0 ways, not 2. "
        "Two nets that never touch: each has its own 2 ways, so you multiply and get 4. "
        "Always work out which case you are in - 2 ways, 2 x 2 ways, or impossible."),
      ("try",
        "Fill a 2 x 3 grid with 1 and 2 so that joined squares differ. How many ways? It is "
        "one connected net again, so 2 - draw both of them on paper and see that they are "
        "truly the only two."),
     ]),
dict(num="6", title="Can one side be 1?",
     sub="The sneaky flat box. This is the question almost everybody gets wrong - including you, last time.",
     blocks=[
      ("p",
        "C2: a box with whole-number sides is painted red and cut into 1-cm cubes. Exactly "
        "12 of the little cubes have two red faces. What is the biggest the box could "
        "possibly be?"),
      ("p",
        "The famous formula: cubes with two painted faces live on the EDGES but not at the "
        "corners, so there are 4[(a-2)+(b-2)+(c-2)] of them. Set that to 12 and you get a + "
        "b + c = 9. Among whole numbers that add to 9, the biggest product is 3 x 3 x 3 = "
        "27. Done? No. That 27 is the bait."),
      ("p",
        "Look at the formula for one more second. It uses (a-2). If a side were 1, then a-2 "
        "= -1, and you cannot have minus one cubes. The formula assumed, without telling "
        "you, that every side is at least 2. So ask the question this whole problem was "
        "built to ask: CAN A SIDE BE 1?"),
      ("fig", 'cuboid', dict(wide=5, tall=3, deep=3, title='every side 2 or more. The tinted squares are the fronts of the cubes with EXACTLY two red faces - they sit on an edge but are not corners. Count them: 4[(5-2)+(3-2)+(3-2)] = 28.')),
      ("fig", 'cuboid', dict(wide=6, tall=3, deep=1, rim_is_two=False, title='one side = 1: a flat PLATE. Now every cube owns a red top and a red bottom, so the exactly-two family is the INNER block (the tinted part), and the rim picks up extra red: 3 faces, or 4 at the corners.')),
      ("p",
        "If one side is 1 the box is a flat plate, and every cube already owns a red top "
        "and a red bottom - two red faces, straight away. Which cubes then have EXACTLY "
        "two? Only the ones inside the plate. The ones on the rim pick up extra red on "
        "their sides, so they get 3, and the four corner cubes of the plate get 4. So for a "
        "plate:"),
      ("rule",
        "Plate 1 x b x c: cubes with exactly two red faces = (b-2) x (c-2), the inner "
        "block. Set that to 12 and try every way of making 12:  (b-2, c-2) = (1,12) gives "
        "volume 3 x 14 = 42;  (2,6) gives 4 x 8 = 32;  (3,4) gives 5 x 6 = 30. The biggest "
        "is 42."),
      ("p",
        "So the answer is 42, not 27. Notice the flat box beats the cube by a long way."),
      ("note",
        "Why does making the sides UNEQUAL win here? Open the bracket: (x+2)(y+2) = xy + "
        "2(x+y) + 4. The xy part is stuck at 12, so the only part that can move is x+y - "
        "and when a product is fixed, the sum is biggest when the two numbers are far apart "
        "(1 + 12 = 13, but 3 + 4 = 7). Far apart wins. Compare with the cube case, where "
        "the SUM was fixed at 9 - then the product is biggest when the numbers are close "
        "together (3 x 3 x 3 = 27 beats 1 x 1x 7 = 7)."),
      ("rule",
        "Fixed SUM -> push the numbers TOGETHER for the biggest product. Fixed PRODUCT, "
        "with an extra 2 added to each -> push them APART."),
      ("trap",
        "Two habits to keep. (1) Before using any formula containing (n-2), say out loud: "
        "this needs every side to be 2 or more. (2) For a painted box, learn where each "
        "family lives. Three red faces: the 8 corners, always. Two red: the edges, "
        "4[(a-2)+(b-2)+(c-2)]. One red: the middles of the faces, "
        "2[(a-2)(b-2)+(a-2)(c-2)+(b-2)(c-2)]. No red: the inner core, (a-2)(b-2)(c-2). All "
        "four lines need every side at least 2 - learn them as a set of four. Then, on a "
        "plate, throw away the last two and use the inner block instead. After that, let "
        "the question tell you which family has 12 members."),
      ("try",
        "A 1 x 5 x 9 plate is painted and cut. How many cubes have exactly two red faces? "
        "The inner block: (5-2) x (9-2) = 21. How many have four? The four corners of the "
        "plate."),
     ]),
dict(num="7", title="The gap game: at least two boys between the girls",
     sub="Seat the fussy people first as empty slots, then pour the others into the gaps.",
     blocks=[
      ("p",
        "P1: 3 girls and 6 boys in a line, with at least 2 boys between any two girls. How "
        "many lines?"),
      ("p",
        "Do it as two jobs. Job 1: decide how many boys go into each gap. Job 2: put the "
        "actual children in. Almost every mark lost in this family of questions belongs to "
        "someone who forgot job 2."),
      ("p",
        "Job 1. Put the three girls down with their gaps around them. The two middle gaps "
        "are fussy - each must hold at least 2 boys. So hand out those 4 boys FIRST, "
        "because they are compulsory. Now 6 - 4 = 2 boys are left, and nothing restricts "
        "them at all."),
      ("fig", 'gaps', dict(g=3, forced=2, free=2)),
      ("cap",
              "Park the 4 compulsory boys first. The other 2 may go anywhere in the 4 gaps "
              "- even both into one gap."),
      ("p",
        "So: in how many ways can 2 identical spare boys be shared between 4 named gaps? "
        "Lay the 2 boys in a row and drop 3 divider sticks anywhere among them. Wherever "
        "the sticks land, they cut the row into 4 parts, and each cut is one sharing. There "
        "are 2 + 3 = 5 positions in the row and you choose 3 of them for sticks:"),
      ("fig", 'stars', dict(n=2, k=4)),
      ("rule",
        "SHARING (stars and bars): n identical things into k named boxes, empty boxes "
        "allowed, is C(n+k-1, k-1). Here n = 2 spare boys, k = 4 gaps, so C(2+4-1, 4-1) = "
        "C(5,3) = 10. If a box must NOT be empty, park one thing in each of those boxes "
        "first and share only what is left - exactly what we did with the 4 compulsory "
        "boys."),
      ("p",
        "Job 2. The children are not identical - any two of them are different people. The "
        "3 girls can be arranged in 3! = 6 ways and the 6 boys in 6! = 720 ways. So the "
        "answer is 10 x 6 x 720 = 43200."),
      ("trap",
        "If you stopped at 10, you only did job 1. If you wrote 43200 you did both. "
        "Choosing slots is never the end of the story - always ask: do I still have to "
        "arrange the actual people?"),
      ("try",
        "2 girls and 5 boys, at least 1 boy between the girls. Park the 1 compulsory boy, "
        "then share 5 - 1 = 4 spare boys between 3 gaps: C(4+3-1, 3-1) = C(6,2) = 15. Then "
        "the people: 2! x 5! = 2 x 120 = 240. Total 15 x 240 = 3600. Check the 15 a second "
        "way: the girls' two seats in a line of 7 must be at least 2 apart - count those "
        "pairs by hand and you get 15 as well."),
     ]),
dict(num="8", title="The fussy children get their seats first",
     sub="Three ways to do one question. Learn all three, because they check each other.",
     blocks=[
      ("p",
        "P2: eight children A, B, C, D, E, F, G, H in a line. A refuses the 3 seats on the "
        "left. B refuses the 3 on the right. C refuses both ends. How many lines?"),
      ("fig", 'axis', dict(n=8, bands=[('A', {4, 5, 6, 7, 8}, (0.86, 0.92, 1.0)), ('B', {1, 2, 3, 4, 5}, (0.99, 0.92, 0.86)), ('C', {2, 3, 4, 5, 6, 7}, (0.9, 0.97, 0.91))])),
      ("cap",
              "Read the bars: A may take seats 4-8, B seats 1-5, C seats 2-7. Notice they "
              "overlap in the middle."),
      ("p",
        "Only A, B and C have rules, so give them their SEAT NUMBERS first and multiply by "
        "5! = 120 for the other five children. Counting seat numbers, three different ways:"),
      ("p",
        "ROUTE A - multiply, then clean up. A has 5 seats, B has 5, C has 6: 5 x 5 x 6 = "
        "150. But that product is cheating - it can hand two children the SAME seat. Take "
        "those impossible ones out. A and B can only clash on seats they both have, which "
        "are 4 and 5: 2 clashes, and C still has 6 seats, so 2 x 6 = 12. A and C share 4 "
        "seats (4, 5, 6, 7), and B has 5: 4 x 5 = 20. B and C share 4 seats (2, 3, 4, 5), "
        "and A has 5: 20. All three on the one same seat: 2 ways (seat 4 or 5) - and we "
        "have now removed those three times each, so give them back once. Bad ones = 12 + "
        "20 + 20 - 2 - 2 - 2 + 2 = 48. Good = 150 - 48 = 102."),
      ("p",
        "ROUTE C - hand the seats out one child at a time, so a clash can never happen. "
        "Seat A first. Then B picks from its own list MINUS A's seat. Then C picks from its "
        "list minus both taken seats:"),
      ("tbl", [
               ['A sits on', "B's choices", "C's choices, added up"],
               ['4', '4 seats', '17'],
               ['5', '4 seats', '17'],
               ['6', '5 seats', '21'],
               ['7', '5 seats', '21'],
               ['8', '5 seats', '26'],
               ['', 'TOTAL', '102']]),
      ("p",
        "Route C needs no tidying up at all, because you can never hand a child a seat that "
        "is taken. It is the safest route in an exam, and it is the one I would use first."),
      ("p",
        "ROUTE B - forget the rules for a moment, then take away what is wrong. All lines: "
        "8! = 40320. A in the left 3: 3 x 7! = 15120. B in the right 3: 15120. C on an end: "
        "2 x 7! = 10080. Those add to 40320. Now put back the children who were punished "
        "twice. A in the left 3 AND B in the right 3: 3 x 3 = 9 seats for them, the other 6 "
        "anywhere: 9 x 6! = 6480. A in the left 3 AND C on an end: careful - if C takes "
        "seat 1 then A has only 2 seats left, and if C takes seat 8 then A has 3, so 5 ways "
        "to seat those two, then the other 6 anywhere: 5 x 6! = 3600. B and C the same way: "
        "another 3600. That is 13680 put back. Now all three wrong: seat A, B and C first - "
        "with C on seat 1 there are 2 seats for A and 3 for B (6 ways), with C on seat 8 "
        "there are 3 for A and 2 for B (6 ways) - 12 ways, and 5! for the rest: 12 x 120 = "
        "1440. So 40320 - 40320 + 13680 - 1440 = 12240."),
      ("rule",
        "Route A: 102 x 120 = 12240. Route C: 102 x 120 = 12240. Route B: 12240 straight "
        "off. Three roads, one number - that is what real confidence feels like, and in an "
        "exam you usually have time to run a second road on the back of the paper."),
      ("trap",
        "The one idea worth keeping: whenever two children are allowed to take the same "
        "seat, a plain multiply LIES. Either hand the seats out one at a time and shrink "
        "the list as you go (Route C), or subtract and put back (Routes A and B). Never "
        "multiply choices that can clash."),
      ("try",
        "4 children in a line, A not first and B not last. Route B: 24 - 6 - 6 + 2 = 14. "
        "Route C: A has 3 seats, then B has 3 or 2 - make the little table and you get 14 "
        "too. Both roads, same number."),
     ]),
dict(num="9", title="Count by one number: how many were swapped?",
     sub="When a question tells you a story, find the one number that survives the story.",
     blocks=[
      ("p",
        "P3: 11 players on the pitch and 7 on the bench. At most 3 substitutions are "
        "allowed. A player taken off cannot come back. Nobody is sent off. How many "
        "different teams of 11 could be on the pitch at the end?"),
      ("p",
        "The story is long. The counting is short. A finished team is decided by ONE "
        "number: how many players got swapped. Call it k. Once k is fixed, you choose k of "
        "the 11 to leave and k of the 7 to come on, and that is the whole team - nothing "
        "else is free."),
      ("fig", 'subs', dict(k=2)),
      ("cap",
              "k = 2: pick the 2 who leave in C(11,2) = 55 ways, pick the 2 who come on in "
              "C(7,2) = 21 ways, so 55 x 21 = 1155 teams from this one case."),
      ("p",
        "Why add these four lines instead of multiplying? Because one finished team comes "
        "from exactly ONE value of k. You cannot have 1 swap and 2 swaps in the same team. "
        "One case OR another case means ADD:"),
      ("tbl", [
               ['k', 'choose who leaves', 'choose who comes on', 'ways'],
               ['0', 'C(11,0) = 1', 'C(7,0) = 1', '1'],
               ['1', 'C(11,1) = 11', 'C(7,1) = 7', '77'],
               ['2', 'C(11,2) = 55', 'C(7,2) = 21', '1155'],
               ['3', 'C(11,3) = 165', 'C(7,3) = 35', '5775'],
               ['', 'TOTAL', '', '7008']]),
      ("trap",
        "Option C is 7007, which is 7008 minus 1 - the mark you lose by forgetting k = 0, "
        "the case where the coach never used a single substitution. 'At most 3' always "
        "includes 'none at all'."),
      ("rule",
        "Two habits. (1) When a question describes a process, find the number that survives "
        "it (here 'how many were replaced') and split the count on that number. Then check "
        "that each answer can be made exactly one way - a finished eleven here comes from "
        "one pair of choices only, so nothing is counted twice. (2) Learn to spot C(n,k) x "
        "C(m,k) added over k. If k were allowed to run all the way to 7, the total would be "
        "exactly C(18,7) = 31824 - because choosing 7 people out of 18 by taking k from one "
        "group and the rest from the other is the same as just choosing 7. Our answer uses "
        "only the first four lines, so that shortcut is not ours to use. But you CAN use it "
        "as a size check: 7008 should be a small piece of 31824, and it is."),
      ("p",
        "And one thing people mix up. This question counts the FINAL TEAM - a group of 11 "
        "people, where the order does not matter. If a question instead asked 'in how many "
        "ways could the substitutions be carried out - who replaced whom, and in which "
        "minute', then order starts to matter and you would multiply by k! for the pairing, "
        "and again for the timing. Work out which of the two it wants before you write a "
        "single bracket."),
      ("fig", 'pascal', dict(rows=12)),
      ("cap",
              "Pascal's triangle: each number is the two above it added. Row 11 holds "
              "C(11,2) = 55 and C(11,3) = 165. Memorise up to row 12 - recomputing these "
              "while the clock runs is where silly slips come from."),
      ("try",
        "A coach may make at most 2 substitutions. How many final teams? k = 0: 1. k = 1: "
        "11 x 7 = 77. k = 2: 55 x 21 = 1155. Total 1233 - which is option B of P3. The "
        "setter put the 'at most 2' answer on the list as well."),
     ]),
dict(num="10", title="Six questions to ask before you hand the paper in",
     sub="Learn these as questions you ask yourself, not as a paragraph you read.",
     blocks=[
      ("p",
        "Every question in this pack was lost on one of these six. Not on hard maths - on a "
        "check that was never run. Read them once now, then use them when you redo the "
        "seven questions."),
      ("tbl", [
               ['ask yourself', 'the question it would have caught', 'the wrong answer it gives'],
               ["1. Did they say 'at least one'?", 'C3 - the empty board is still in my count', '417 not 416'],
               ['2. Can a side or a gap be 1 or 0?', 'C2 - the flat plate', '27 not 42'],
               ['3. Is the shape a ring?', 'C1 - the last box has two neighbours', '324, 240 or 84'],
               ['4. Can two choices want the same thing?', 'P2 - two children, one seat', '150 not 102'],
               ['5. Did I arrange the actual people?', 'P1 - slots are only half the job', '10 not 43200'],
               ['6. Does my method work on a tiny version?', 'any of them - 2 x 2 grid, 4 children', 'everything']]),
      ("p",
        "Number 6 is the strongest and the one nobody bothers with. Shrink the question "
        "until you can count it on your fingers: C3 on a 2 x 2 grid, P1 with 2 children, C1 "
        "with 4 boxes and 3 colours. Do the tiny one by hand, then run your formula on it. "
        "If the two disagree, your formula is wrong - and you still have 2 minutes to fix "
        "it, which is plenty."),
      ("rule",
        "Also read the wrong options as a diary of mistakes. C1: 84 = a ring of four boxes, "
        "240 = a ring of five, 324 = a chain of five, 732 = correct. C3: 417 = you kept the "
        "empty board, 416 = correct. P3: 1233 = you read 'at most 2', 7007 = you forgot "
        "'nobody substituted'. The setter's wrong answers are not random. When you find "
        "your own number in the list, go and name the mistake that made it."),
      ("try",
        "Do this now, with a pencil, on purpose: re-solve C1 pretending the ring has 5 "
        "triangles instead of 6. You get 3^5 - 3 = 240, which is option B of C1. That is "
        "how close 'nearly right' comes to a printed answer."),
      ("p",
        "That is the last section. Go and redo the seven questions, with the six checks "
        "written at the top of your rough paper. If one still goes wrong, find which "
        "section it belongs to - each section names its own question - and redo that "
        "section's 'you try it' first."),
     ]),
]
