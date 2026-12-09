# -*- coding: utf-8 -*-
"""The principles booklet, written for a bright 11-13 year old.
Short sentences. Every number shown. A picture before every rule."""

SECTIONS = [
dict(num="1", title='AND means multiply, OR means add',
     sub='The two golden rules. Everything else in this book is built on them.',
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
dict(num="2", title='The necklace problem: colouring a ring',
     sub='A line of boxes is easy. Bend it into a ring and the last box becomes a monster.',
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
              "C1's real shape: T1 touches T2, T2 touches T3 ... and T6 touches T1.. On the "
              "paper the hexagon is lettered A to F round the centre O, so T1 = triangle "
              "OAB, T2 = OBC, T3 = OCD, T4 = ODE, T5 = OEF, T6 = OFA. Going once round - "
              "which is why T6 touches T1."),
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
dict(num="3", title='Count the bad ones instead',
     sub='When the good ones look endless and the bad ones have a name, count the bad and take them away.',
     blocks=[
      ("p",
        "C3 asks: colour squares of a 3 x 3 grid so that EVERY 2 x 2 corner block has at "
        "least one blank square AND at least one coloured square. Read that twice - it is "
        "two rules standing in one sentence. A block that is completely coloured is wrong. "
        "A block that is completely blank is wrong too."),
      ("p",
        "Good colourings come in a thousand shapes, so do not try to list them. Bad "
        "colourings have names: a full block, or an empty block. Count those and take them "
        "away."),
      ("fig", 'grid3', dict(pat=[[1, 1, 0], [1, 1, 0], [0, 0, 1]], block=(0, 0), note='full - breaks rule one')),
      ("cap",
              "Nine squares, two choices each: 2^9 = 512 boards in total. The red box is a "
              "board that breaks rule one."),
      ("fig", 'grid3', dict(pat=[[0, 0, 1], [0, 0, 1], [1, 1, 1]], block=(0, 0), note='all blank - breaks rule two')),
      ("cap",
              "The red box here is completely blank. It breaks rule two, and it is the half "
              "of this question people skip."),
      ("p",
        "Start with rule one. If a block is full, its 4 squares are decided and the other 5 "
        "are free: 2^5 = 32 boards. There are 4 blocks, so you might take away 4 x 32 = "
        "128. Careful - a board with two full blocks has just been thrown away twice, so "
        "put those back, then fix the triples, then the lot."),
      ("rule",
        "INCLUSION-EXCLUSION. Take away the single bad blocks. PUT BACK the pairs (each was "
        "thrown twice). Take away the triples (each was put back once too often). Put back "
        "the lot. The signs always march: minus, plus, minus, plus. For each group ask one "
        "question: how many squares are forced? Call that number u. Then the group has "
        "2^(9-u) boards. Sort the groups by shape, because the shape decides u - but only "
        "if every group of that shape forces the same number of squares. If one forces a "
        "different number, count it alone."),
      ("p",
        "Do it tiny first, so the signs feel normal. Take a 2 x 2 grid and forbid a full "
        "top row and a full bottom row. All 16, minus the 4 with a full top row, minus the "
        "4 with a full bottom row, plus back the 1 you threw twice: 16 - 4 - 4 + 1 = 9. "
        "Colour them in and count. Nine."),
      ("p",
        "Now the real grid, ruling out full blocks:"),
      ("tbl", [
               ['group', 'squares forced', 'how many groups', 'add or take'],
               ['nothing bad', '0', '1', '+ 2^9 = +512'],
               ['one block full', '4', '4', '- 4 x 2^5 = -128'],
               ['two blocks side by side', '6', '4', '+ 4 x 2^3 = +32'],
               ['two blocks corner to corner', '7', '2', '+ 2 x 2^2 = +8'],
               ['three blocks', '8', '4', '- 4 x 2^1 = -8'],
               ['all four blocks', '9', '1', '+ 2^0 = +1'],
               ['', '', 'TOTAL', '417']]),
      ("p",
        "So 417 boards obey rule one. Rule two is not done yet: from those 417 you must "
        "throw away every board that hides a completely blank block, and that takes out 95 "
        "more. 417 - 95 = 322."),
      ("note",
        "You can check that 95 from the other end. Swap the words coloured and blank - the "
        "grid does not care which name you give the two states. So the number of boards "
        "obeying rule two alone is 417 as well, and the leftover on that side is the same "
        "95 seen in a mirror. Run the subtraction from both ends and they agree, which is a "
        "strong sign that nothing was double-counted."),
      ("trap",
        "Look at the options again: C is 417 and D is 416. Those are the two answers you "
        "get from reading half the rule - 417 is rule one only, and 416 is rule one with "
        "the empty board also removed. The setter put both traps on the shelf, and the "
        "right answer, 322, is not on it at all - so it is E. When a rule has two halves, "
        "underline both of them on the paper and tick each one off as you finish it."),
      ("try",
        "Tiny version of the real question: one 2 x 2 square, and that single block must be "
        "neither full nor empty. How many colourings? 16 boards, take away the all-coloured "
        "one and the all-blank one: 16 - 2 = 14."),
      ("p",
        "One more thing these counts assume: the board does not move, and the top-left "
        "square stays the top-left square. If a question says two boards count as the same "
        "when one is a turned copy of the other, you have to merge turned and flipped "
        "copies together, and you may only divide by 4 or 8 when no picture looks the same "
        "after a turn. For C3's 322 boards the merge leaves 66 groups - a patience job with "
        "a computer, not something to attempt at 10 past ten. Ask which kind the question "
        "wants before you count."),
     ]),
dict(num="4", title='Build it a column at a time',
     sub='Test the rule on BOTH halves. That is exactly where this question bites.',
     blocks=[
      ("p",
        "Here is the second road through C3, and it is the one on your teacher's board. "
        "Build the grid one column at a time, and each time you add a column ask one thing: "
        "does it fit the column I already have?"),
      ("p",
        "The important part first. Two columns side by side make two 2 x 2 blocks, and each "
        "of those blocks must be neither full nor empty. So a column is judged ONLY by "
        "which of its rows are coloured. Nothing else about it matters. A column of 3 "
        "squares has 2 x 2 x 2 = 8 possibilities, and those eight are the entire memory you "
        "need to carry."),
      ("fig", 'grid3', dict(pat=[[1, 0, 1], [1, 1, 0], [0, 1, 1]], cols=['col 1', 'col 2', 'col 3'])),
      ("cap",
              "Read a column as a 3-letter word: B = coloured, W = blank. The left column "
              "above reads BBW."),
      ("p",
        "Write the eight words and count how many of the eight can stand next to each one. "
        "Test both halves every time. Do it slowly for two of them:"),
      ("p",
        "Column BBB, three coloured squares. Its neighbour's TOP block is made of the "
        "neighbour's rows 1 and 2 next to two coloured squares, so that block is full "
        "exactly when the neighbour colours rows 1 and 2 too - that bans BBW and BBB. The "
        "BOTTOM block is full when the neighbour colours rows 2 and 3 - that bans WBB and "
        "BBB. Together the banned words are BBW, BBB, WBB: three of eight, so 5 fit. Rule "
        "two costs nothing here, because this column has no blank square, so no block "
        "touching it can ever be completely blank."),
      ("p",
        "Column WWW, three blanks. Now nothing can be full, because this column contributes "
        "no colour. Instead the top block goes blank exactly when the neighbour's top two "
        "squares are blank - banning WWB and WWW - and the bottom block goes blank when the "
        "neighbour's rows 2 and 3 are blank - banning BWW and WWW. Union: WWB, WWW, BWW - "
        "three banned, so again 5 fit. Rule two is the only rule that can bite here."),
      ("tbl", [
               ['column', 'BBB', 'BBW', 'BWB', 'WBB', 'WWB', 'WBW', 'BWW', 'WWW'],
               ['fits beside', '5', '6', '8', '6', '6', '8', '6', '5'],
               ['squared', '25', '36', '64', '36', '36', '64', '36', '25']]),
      ("p",
        "Now choose the MIDDLE column freely. The left column is then any word that fits "
        "beside it, and the right column is any word that fits beside it, and the left "
        "choice does not restrict the right one. So a middle column gives its number times "
        "itself, and the eight results add to 25 + 36 + 64 + 36 + 36 + 64 + 36 + 25 = 322. "
        "Counting all 512 boards by machine gives 322 as well, so this road is right."),
      ("trap",
        "Now see what a half-rule costs. If you test only 'not full' and forget 'not "
        "blank', the pale columns look free - WWB, BWW and WWW jump from 6, 6, 5 up to 8, "
        "8, 8 - and your total becomes 417, a perfectly tidy number that is printed as "
        "option C. The arithmetic never broke. What broke was reading only half the "
        "sentence. That is why this section's advice is not 'be careful with sums'; it is "
        "'underline every half of the rule and test each one'."),
      ("note",
        "The eight-word trick generalises: whenever a rule only looks at neighbours, write "
        "down the small pieces, count which pieces can touch which, and build up one piece "
        "at a time. It also tells you when you have been sloppy - if your row of counts "
        "does not match your teacher's, walk back through the words pair by pair instead of "
        "re-doing the total. And never copy a number you have not re-earned, including a "
        "number printed in this book."),
     ]),
dict(num="5", title='Turn the number rule into a picture',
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
dict(num="6", title='Can one side be 1?',
     sub='The sneaky flat box. This is the question almost everybody gets wrong - including you, last time.',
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
dict(num="7", title='The gap game: at least two boys between the girls',
     sub='Seat the fussy people first as empty slots, then pour the others into the gaps.',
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
dict(num="8", title='The fussy children get their seats first',
     sub='Three ways to do one question. Learn all three, because they check each other.',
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
dict(num="9", title='Count by one number: how many were swapped?',
     sub='When a question tells you a story, find the one number that survives the story.',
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
dict(num="10", title='Six questions to ask before you hand the paper in',
     sub='Learn these as questions you ask yourself, not as a paragraph you read.',
     blocks=[
      ("p",
        "Every question in this pack was lost on one of these six. Not on hard maths - on a "
        "check that was never run. Read them once now, then use them when you redo the "
        "seven questions."),
      ("tbl", [
               ['ask yourself', 'the question it would have caught', 'the wrong answer it gives'],
               ['1. Does the rule have two halves?', 'C3 - each block needs a blank AND a coloured square', '417 or 416, not 322'],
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
        "240 = a ring of five, 324 = a chain of five, 732 = correct. C3: 417 = you read "
        "only the first half of the rule, 416 = that plus dropping the empty board, 322 = "
        "correct. P3: 1233 = you read 'at most 2', 7007 = you forgot 'nobody substituted'. "
        "The setter's wrong answers are not random. When you find your own number in the "
        "list, go and name the mistake that made it."),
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
