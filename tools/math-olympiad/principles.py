# -*- coding: utf-8 -*-
"""
Part III of the drill pack: the principles behind the seven questions.
Kept in its own file so the text can be sent to DeepSeek for fact-checking
without touching the layout code."""

PRIN = [
 dict(head="1. Product vs sum: multiply for steps, add for cases",
      body=[
       "Every question in this pack is built from just two moves, and mixing them up is the most common way to "
       "lose a mark. If you do step A and THEN step B to finish one arrangement, multiply. If you can finish the "
       "job in situation A OR in situation B, and the two situations cannot both happen, add.",
       "For each choice you write down, ask one question: does this FINISH the job, or is it only one STEP of it? "
       "Multiply the steps; add the finished alternatives.",
       "On C3 that is why the bad-block cases are combined by inclusion-exclusion - subtract singles, add pairs, "
       "subtract triples, add the lot - while the squares pinned inside one group are multiplied together.",
       "Drill: how many 3-digit numbers with different digits are even? Steps: last digit 5 ways (0,2,4,6,8), then "
       "first digit depends on whether 0 is still free - so you must split on whether the LAST digit is 0: ending "
       "on a non-zero even digit 4 x 8 x 8 = 256 (hundreds: 9 digits less the last one; tens: 10 less those two), "
       "ending on 0 gives 1 x 9 x 8 = 72. Total 328. If you multiplied straight through you got it wrong, because "
       "one choice changed the size of the next one.",
      ]),
 dict(head="2. Colouring a ring: the 'same as the first one?' trick",
      body=[
       "In a straight line, colouring n cells with k colours so neighbours differ is easy: k (k-1)^(n-1), because "
       "every cell after the first simply avoids one colour.",
       "A ring is harder: the last cell must also avoid the FIRST cell's colour. You cannot just multiply by (k-1) "
       "again, because sometimes the cell before the last used up the first colour and sometimes it did not - and the number of colours still allowed for the last cell is different: k-2 in one case, k-1 in the other.",
       "Recipe for a ring of n cells with k colours (n at least 3 - a 2-cell ring is its own odd case):",
       "     step 1  fix the first cell's colour (k ways), then set s = 0 and d = k-1 for the second cell",
       "     step 2  s' = d  (to land on the first colour you must come from a different one, exactly 1 way)",
       "     step 3  d' = (k-1) s + (k-2) d  (from a different colour: k-1 fresh colours; from the same: k-2)",
       "     step 4  walk round the ring, then answer is k x d at the last cell - the ring closes only when the last",
       "             cell avoids the first colour",
       "The closed form is worth memorising once you can derive it: a ring of n cells, k colours, is",
       "     (k-1)^n + (-1)^n (k-1).",
       "Check: n=6, k=4 gives 3^6 + 3 = 732 (that is C1). n=4, k=4 gives 3^4 + 3 = 84. n=5, k=3 gives 2^5 - 2 = 30.",
       "Do not memorise the closed form blind - the four-step recipe above rebuilds it in a minute, and in an exam "
       "the recipe is what you can actually re-do under pressure.",
       "Now look at C1's wrong options again. A is 84, the ring of FOUR cells with four colours - one cell lost. C "
       "is 324 = 4 x 3^4, which is a straight CHAIN of five cells, so it comes from ignoring the ring closure AND "
       "losing a cell. The setter built the wrong options out of specific mistakes, so if your number is on the "
       "list, do not relax - go and find which mistake produces it.",
      ]),
 dict(head="3. Count the opposite, and pay for double counting (inclusion-exclusion)",
      body=[
       "When a rule says 'never let X happen', counting good objects directly is painful, because a good object can "
       "look a thousand ways. Counting bad objects is usually easy, because a bad object has a specific broken part "
       "you can grab. So count everything, then throw away the bad ones.",
       "But 'throw away' has a trap: a board can break rule 1 AND rule 2, and if you subtract once for each you "
       "have thrown it away twice. Inclusion-exclusion fixes that with a rhythm: subtract singles, add pairs, "
       "subtract triples, add quadruples.",
       "Recipe:",
       "     step 1  name the things that may go wrong (here: 4 blocks being fully coloured)",
       "     step 2  count 'everything' = 2^(number of free squares)",
       "     step 3  for each group of things gone wrong, ask only ONE question: how many squares are forced? If",
       "             that number is u, the group contributes 2^(9-u), with a minus sign for odd groups",
        "     step 4  group the bad cases by SHAPE, meaning by how many squares they force - legal only when every",
        "             group of that shape forces the same number; otherwise count the groups one by one. Adjacent",
        "             pairs force 6, diagonal pairs force 7, any triple forces 8, all four force 9. Four adjacent",
        "             pairs, two diagonal pairs, four triples, one quartet - that is the whole bookkeeping, and the",
        "             signs must alternate minus, plus, minus, plus.",
       "     step 5  read the question again for 'at least one coloured' and drop the blank board at the end",
       "For C3: 512 - 4x32 + (4x8 + 2x4) - 4x2 + 1 = 417, minus the blank = 416.",
       "Drill: a 2 x 2 grid, at least one square coloured, and the whole 2 x 2 may not be fully coloured. All boards "
       "16, minus blank 1, minus the one fully coloured board = 14. Same shape, tiny numbers - do it until the "
       "rhythm of subtract-add feels automatic.",
       "One thing every count here assumes: the board has a fixed position in space. If a question says two boards "
       "that differ only by a turn or a flip are the SAME, you must merge them, and dividing by 8 is only right when "
       "no picture looks the same after a turn. For C3's 416 boards, turning and flipping collapses them into 114 "
       "classes - a different question, and a mark lost either way.",
      ]),
 dict(head="4. Build a picture column by column: keep only what the rule can see",
      body=[
       "There is a second way to do C3, and it is the way the teacher's board tried to do it: build the grid one "
       "column at a time and ask, for each new column, which columns are allowed next to the one I have.",
       "The whole skill is choosing what to remember. A pair of neighbouring columns is legal unless some two "
       "ADJOINING rows are coloured in both columns - so the rule only ever looks at a column through its pairs of "
       "adjoining coloured rows, and which rows are coloured is the entire thing you must carry forward. A 3-high "
       "column has 2 x 2 x 2 = 8 possibilities; that list of eight is the whole state.",
       "Because the rule only compares neighbours, the count factorises: choose the middle column, then the left "
       "column and the right column are chosen independently, so that middle column contributes (ways left) x (ways "
       "right). Total = add that product over the eight middle columns.",
       "Count how many columns fit beside each kind (B = coloured, W = blank):",
       "     beside BBB  ->  5      (a column may not put colour in rows 1-2 nor 2-3)",
       "     beside BBW or WBB  ->  6",
       "     beside BWB, WBW, WWB, BWW or WWW  ->  8   (none of these five has coloured squares in two ADJOINING",
       "                                                 rows, so a 2 x 2 crossing the boundary always meets a blank",
       "                                                 square in that column - the rule has no teeth, anything fits)",
       "So each middle column contributes its number squared. Adding the eight columns:",
       "     25 + 36 + 64 + 36 + 64 + 64 + 64 + 64 = 417, minus the blank = 416.",
       "This is the same answer as section 3 reached by a different route - when two different methods agree, you can "
       "stop worrying. And it is exactly where the teacher's table went wrong: he wrote 6, 6, 5 for the last three "
       "columns instead of 8, 8, 8, forgetting that a nearly-empty column stops the rule from biting at all. That "
       "mistake is worth learning from: whenever a column or row is empty or almost empty, ask whether the rule can "
       "still be broken at all.",
       "A caution about trusting anyone, including a computer helper: when this pack was checked, one model insisted "
       "that only 5 columns fit beside BWB. It is wrong - it checked whether the NEIGHBOUR had two adjoining "
       "coloured squares and forgot that BWB itself has a blank middle square, which blocks every 2 x 2 crossing "
       "that boundary. The answer 8 is right, and you can prove it to yourself by writing out all eight in ten "
       "seconds. Never accept a checker's correction without re-deriving it.",
      ]),
 dict(head="5. Turn an arithmetic rule into a shape (C4, and it recurs everywhere)",
      body=[
       "C4 says two side-touching squares must add to a prime. Attacking that square by square is hopeless. Instead "
       "list what the rule allows ONCE, on the whole set of numbers you may use:",
       "     1+2=3 yes   1+3=4 no    1+4=5 yes",
       "     2+3=5 yes   2+4=6 no    3+4=7 yes",
       "Look at the two banned pairs: {1,3} and {2,4}. They are exactly the pairs of the SAME PARITY. So the rule "
       "was never really about primes - it says 'an odd must always touch an even'. That is a shape, not a "
       "calculation: the numbers sit on a chessboard, odds on one colour, evens on the other, 2 ways to place that.",
       "Then use the second rule (corner-touching must differ). Corner-touching squares are always on the same "
       "chessboard colour, so inside the odd squares the 1s and 3s must alternate across every corner contact. Draw "
       "the 8 odd squares and join the pairs that touch at a corner: you get one connected ladder. A connected "
       "ladder with 2 values has exactly 2 valid colourings - choose the top, the rest is forced. The two words that "
       "make that legal are CONNECTED and BIPARTITE: connected, so one choice fixes all the rest; bipartite (no odd "
       "loop), so you never meet a contradiction. A ring of 5 cells forced to alternate 1 and 3 would give 0 ways, "
       "not 2 - always check which of the three you are in: 2 ways, 1 way, or impossible.",
       "     total = 2 (which colour class takes the odds) x 2 (odd ladder) x 2 (even ladder) = 8.",
       "Two transferable ideas here: (a) a rule about numbers is usually really a rule about odd and even, or about "
       "remainders, so list the allowed pairs ONCE and stare at the pattern; (b) once a chain is connected and each "
       "link offers 2 options, the whole chain has 2 states, not 2 to the power of its length.",
      ]),
 dict(head="6. Ask 'can this dimension be 1?' - and how to maximise a product",
      body=[
       "C2 asks for the biggest volume when exactly 12 cubes have two red faces. Almost everyone writes "
       "4[(a-2)+(b-2)+(c-2)] = 12, gets a+b+c = 9, answers 3 x 3 x 3 = 27 - and loses the mark.",
       "The formula assumed every edge is at least 2, because it counts 'squares on an edge but not at a corner' and "
       "an edge of length 1 has no such square. In olympiad questions a dimension equal to 1 is not an oddity, it is "
       "a separate case that is deliberately waiting for you. For every box, rectangle or stepped shape, ask: can one of the side lengths be 1? can one of them be 0?",
       "If a = 1 the solid is a flat plate and every cube already owns a red top and a red bottom, so 'exactly two "
       "red faces' now means 'inside the plate, not on its rim': (b-2)(c-2) = 12.",
       "Now the maximising rule, which is the opposite of the one in Case 1:",
       "     fixed SUM      -> product is biggest when the factors are as EQUAL as possible   (9 -> 3,3,3 -> 27)",
       "     fixed PRODUCT  -> for the integer factor pairs, (x+2)(y+2) is biggest at the most UNEQUAL pair",
       "Why the flip: expanding (x+2)(y+2) = xy + 2(x+y) + 4, and with xy fixed, the sum x+y gets bigger the further apart the two factors are. Try all of them and see:  x y | (x+2)(y+2):   1 12 -> 42   2 6 -> 32   3 4 -> 30.",
       "Answer 42. The general habit to take away: with a painted solid, learn where each kind of cube lives - 3 red "
       "faces = the 8 corners, 2 red faces = the edges minus corners 4[(a-2)+(b-2)+(c-2)], 1 red face = the middle "
       "of each face 2[(a-2)(b-2)+(a-2)(c-2)+(b-2)(c-2)], no red face = the core (a-2)(b-2)(c-2). All four lines "
       "need every edge at least 2 - read them as a set, not one at a time. When a = 1 the solid is a plate: "
       "exactly-two-red becomes the plate's inner block (b-2)(c-2), the rim of the plate then carries 3 red faces "
       "and its four corner cubes carry 4, and the last two lines above stop applying. Then let the question tell "
       "you which count equals 12, and try each line - which is exactly the two-case split that got C2 right.",
      ]),
 dict(head="7. Gaps (the 'slots' method) and the compulsory ones parked first",
      body=[
       "'At least m between them' problems are always done the same way: seat the people WITHOUT the restriction "
       "first as slots, then hand out the others into the gaps.",
       "P1: three girls make four gaps   _ G _ G _ G _   and the two middle gaps demand at least 2 boys each. Park "
       "those 4 compulsory boys there first. Now nothing is restricted: 2 free boys into 4 gaps, any split - that is "
       "stars and bars: C(2+4-1, 4-1) = C(5,3) = 10.",
       "Stars and bars, in the form you should be able to redraw on the back of an envelope: n identical things into "
       "k labelled boxes, empty allowed, is C(n+k-1, k-1) - lay the n things in a row and put k-1 divider sticks in "
       "the gaps between and around them.",
       "If a gap must not be empty, park one item in each of those gaps first (that is what we did with the boys), "
       "and the rest becomes free.",
       "Last step, and never miss it: the people themselves are distinct. Multiply by 3! for the girls and 6! for "
       "the boys: 10 x 6 x 720 = 43200. Choosing the positions is only half the job - you must still arrange the "
       "actual people in them, and that is where most of the marks in this family of questions are left behind.",
       "Drill: 2 girls and 5 boys, at least 1 boy between the girls. Girls' positions in a line of 7 with a gap of "
       "at least 2: 15 ways; then 2! x 5! = 240, giving 15 x 240 = 3600. Check 15 by listing the pairs "
       "(1,3),(1,4),...,(6,7) or by the formula C(7-1, 2) = C(6,2) = 15.",
      ]),
 dict(head="8. Restricted positions: place the restricted people first, or subtract - but know which you are doing",
      body=[
       "P2 has three people with three different forbidden zones. Two clean routes:",
       "Route A (place the restricted ones first): count the ways to give A, B, C their position NUMBERS, then "
       "multiply by 5! for the free people. A has 5 allowed positions, B has 5, C has 6 - but those sets overlap, so "
       "the innocent-looking product 5 x 5 x 6 = 150 lists triples that are impossible, because two people can be "
       "handed the same seat. Throw those out. A and B can coincide only on the 2 positions they both have (then C "
       "has 6) = 12; A and C on 4 shared (B has 5) = 20; B and C on 4 shared (A has 5) = 20; all three on one of 2 "
       "positions, subtracted three times above and pair-counted three times, so +2 back: "
       "12+20+20-2-2-2+2 = 48 impossible, 150-48 = 102 real, and 102 x 120 = 12240.",
       "Route B (subtract): total 8! = 40320, then inclusion-exclusion on the three 'bad' events (A in the 3 leftmost, "
       "B in the 3 rightmost, C on an end): 40320 - (15120+15120+10080) + (6480+3600+3600) - 1440 = 12240.",
       "Both are the same arithmetic seen from two sides - notice that 102 x 120 and this line must agree, and use "
       "that as a free check in an exam. Route A takes one more step than Route B but each step is smaller; Route B "
       "is one long line of factorials. Pick one to do and always verify with the other.",
       "Route C (hand out the seats one person at a time and shrink the sets as you go) - the route that avoids the "
       "overlap trap without any inclusion-exclusion. Seat A, then B from its own set minus A's seat, then C from its "
       "set minus both taken seats:",
       "     A at 4 -> B has 4 seats, and C's choices over those add to 17     A at 5 -> 4 seats, 17",
       "     A at 6 -> B has 5 seats, add to 21     A at 7 -> 5 seats, 21     A at 8 -> 5 seats, 26",
       "     17 + 17 + 21 + 21 + 26 = 102, and again 102 x 5! = 12240.",
       "Three routes, one number - that is what real confidence looks like, and in an exam you usually have time to "
       "run a second one on the back of the paper.",
       "The general trap this question teaches: whenever two people are allowed to take the same seat, multiplying "
       "their counts gives a wrong answer. Either shrink the sets as you go (Route C) or use inclusion-exclusion "
       "(Route A's tidy-up).",
       "Drill: 4 people in a line, A not first and B not last. Route B: 24 - 6 - 6 + 2 = 14. Route A: place A and B "
       "first: 3 x 3 = 9 minus the pairs where they took the same seat (A=B=2 or 3, i.e. 2 of them) = 7, then 2! for "
       "the rest = 14. Both must land on 14.",
      ]),
 dict(head="9. Classify by ONE counter, and recognise the C(n,k) x C(m,k) pattern",
      body=[
       "P3 looks long-winded (a football match, substitutions, a 'peaceful' game). Strip it: a final eleven is decided "
       "by how many players were swapped, and nothing else. So pick one number - call it k, how many were taken off - "
       "and split the count by it. k = 0,1,2,3 covers everything, the cases cannot overlap, and inside a case you "
       "choose k of the 11 on the field and k of the 7 waiting: C(11,k) x C(7,k).",
       "     k=0  1 x 1 = 1     k=1  11 x 7 = 77     k=2  55 x 21 = 1155     k=3  165 x 35 = 5775",
       "     sum = 7008 -> D.   (C = 7007 is the trap for dropping k = 0, i.e. forgetting 'nobody was substituted'.)",
       "Two habits to take from this:",
       "     - when a question describes a process, do not follow the process. Find the quantity that survives it (here",
       "       'how many were replaced') and classify on that. Also check that each outcome is counted exactly once:",
       "       a given final eleven can only be made one way, so no dividing and no double counting.",
       "     - recognise C(n,k) x C(m,k) added over k. If k were allowed to run all the way to 7 the sum would be",
       "       C(18,7) = 31824 (that is Vandermonde's identity - picking 7 out of 18 by taking k from one group and",
       "       the rest from the other). The exam answer here is only the first four terms, so you cannot use the",
       "       shortcut, but you CAN use it to sanity check: written as C(7,k) = C(7,7-k), the full sum is",
       "       sum over k of C(11,k) C(7,7-k) = C(18,7) = 31824, and 7008 must be a small slice of it - it is.",
       "     - notice what is being counted: the final ELEVEN on the field, a set. If the question had asked for the",
       "       number of ways the substitutions could be carried out (who replaces whom, in which minute), order would",
       "       start to matter and you would multiply by k! for the pairing and more for the timing. Read which of",
       "       the two it wants before you write a single binomial.",
       "Memorise the binomials you will actually need - rows 2 to 12 of Pascal's triangle, e.g. C(11,2)=55, "
       "C(11,3)=165, C(7,2)=21, C(7,3)=35, C(9,4)=126, C(12,5)=792. Recomputing them under time pressure is where "
       "silly slips come from.",
      ]),
 dict(head="10. Six checks to run before you turn the paper over",
      body=[
       "1. Empty and full. Did the question say 'at least one'? Then the blank case is a separate item you must add "
       "or drop - C3 turns on exactly this (417 vs 416).",
       "2. Degenerate sizes. Can an edge, a gap, or a group be 1 or 0? C2 loses its mark here (27 vs 42).",
       "3. Ring closure. If the object is a ring, cycle, round table or closed path, the last choice is not free - "
       "use the s/d states. C1 (84 and 324 are both what you get by losing part of the ring).",
       "4. Overlap. Are two choices fighting for the same object? Then no plain product - shrink the sets or use "
       "inclusion-exclusion. P2 (150 vs 102).",
       "5. Positions vs people. Did I multiply by the arrangements of the actual people after choosing positions? "
       "P1 (10 vs 43200).",
       "6. Small case. Redo the question with a 2 x 2 grid, or 4 people, or a 4-cell ring, and count it by hand. If "
       "your formula cannot reproduce the tiny version, it is wrong, and you can still fix it in 2 minutes.",
       "Also read the options as a diary of mistakes: in C1, 84 = a ring of four cells, 324 = a straight chain of five cells, 732 = correct. In C3, 417 = forgetting the blank board, 416 = correct. The wrong answers are not "
       "random, and recognising yours is half the correction.",
      ]),
]

def plain():
    """flat text version, for sending to DeepSeek"""
    out = []
    for s in PRIN:
        out.append(s["head"])
        out.extend(s["body"])
    return "\n".join(out)

if __name__ == "__main__":
    print(plain())
