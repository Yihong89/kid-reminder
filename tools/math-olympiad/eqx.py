import re
STOP = set("""the a an and or but so for yet to of in on at as is are was were be been it its this that
then than thus each more less two three five nine one zero take takes taking give gives give say says see
use used check fits pass yes not no can may must will would could should have has had with from about
into over under again once here there both same such very own most only just also still now first next
try done gets got make makes made put puts call called lets let want needs might too also either neither every any some such quite rather really just quite about above below""".split())
RIGHT_OK = set("base height times pi cm deg degrees units total area answer half twice".split())
# ^ 必须在里面：全库的幂都写 ^（7^2015、3^2、2^3 x 3^2），漏了它 "3^2" 两头都不匹配，
# 分解素因数那种长链就停在 "= 2 x" 这种读不通的地方。
NUMOP = re.compile(r"^[-+*/()=.^\d]+$")
SHORTID = re.compile(r"^[A-Za-z]{1,4}'?$")

def tokens(s):
    return s.split()

def eq_of(line, prefer=None):
    """从一句分步里只抠算式：找一个等号，向左只吃短记号（AE / CAF / 数字 / 运算符），
    向右只吃数字、运算符和少数单位词。句子里的废话进不来，减号也不会被当分隔符砍掉。
    没有等式就返回空串——家长要五行算式，不要五行句子。"""
    s = line.strip()
    s = re.sub(r"[“”‘’]", "'", s)
    low = s.lower()
    for p in ("so ", "now ", "then ", "that means ", "this gives ", "we get ", "and ", "but "):
        if low.startswith(p):
            s = s[len(p):].strip(); low = s.lower()
    s = s.replace(" - ", " - ").replace(",", " ,")
    toks = tokens(s)
    best = ""
    cands = []
    for k, t in enumerate(toks):
        core = t.strip(".,;:!?")
        if core != "=":
            continue
        a = k
        while a > 0:
            raw = toks[a - 1]
            w = raw.strip(".,;:!?")
            if not w or w == "," or raw[-1] in ".:;":
                break
            if (NUMOP.match(w) or w.lower() in RIGHT_OK
                    or (SHORTID.match(w) and (not w.islower() or w not in STOP))):
                a -= 1
            else:
                break
        b = k + 1
        while b < len(toks):
            raw = toks[b]
            # 省略号是乘法链里的「一直到」(1/2 x 2/3 x ... x 9/10)，正是首尾相消那句
            # 的要点，不能当句子结束。得看没剥之前的 raw —— 剥完就成空串了。
            # 只认点号，把 "," 也算进来会吞掉逗号。
            if raw and set(raw) <= set(".\u2026"):
                b += 1
                continue
            w = raw.strip(".,;:!?")
            if not w or w == ",":
                break
            # "(x" "x)" "64)" 这种括号粘在记号上的，剥掉括号再认 SHORTID；
            # 不剥就匹配不上，分式吃到一半停下，印出来是 "19 /" 这种断尾。
            wcore = w.strip("()")
            # 停用词只拦全小写的散文词：线段 BE / DO / IT / AS 撞上了表里的
            # be do it as，按 lower() 判就被当废话吃掉，整条比被啃成半截。
            okw = (NUMOP.match(w) or w.lower() in RIGHT_OK
                   or (SHORTID.match(wcore) and (not wcore.islower() or wcore not in STOP)))
            if not okw:
                break
            b += 1
            # 句尾数字带着句号（"40 + 20 = 60."）：这个词收下，但句子到头就停
            if raw[-1] in ".:;":
                break
        cand = " ".join(toks[a:b]).replace(" ,", ",").strip(" .,;:")
        cand = re.sub(r"\s*([=+*/])\s*", r" \1 ", cand)
        cand = re.sub(r"\s{2,}", " ", cand).strip(" =")
        # 右括号不能无脑剃：左边还张着 "(" 时剃掉就成 "(x + 64" 这种残式，
        # 只有确实多出来（多半粘在句尾句号上）才剃。
        while cand.endswith(")") and cand.count(")") > cand.count("("):
            cand = cand[:-1].rstrip()
        # 末尾挂着运算符 = 这一式被砍断了，宁可去掉那个符号，不印读不通的一行
        while cand and cand[-1] in "+-*/=( ":
            cand = cand[:-1].rstrip()
        if "=" in cand and any(c.isdigit() for c in cand) and len(cand) <= 78:
            cands.append(cand)
    if not cands:
        return ""
    def score(c):
        # 真算式 = 至少两个数在算，而不只是 "X = 9" 这种结果句 ✓ 早先按"最短即干净"
        # 挑，结果把 27.637 - 18.637 = 9.000 换成了 triangle IFC = 9.000 ✓ 恰好丢掉
        # 了唯一那条能给小孩看的推导 ✓
        nums = len(re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])", c))
        ops = len(re.findall(r"[+\-*/^]", c))
        return (nums >= 2, ops, nums, len(c))

    if prefer:
        # 含答案值的那段优先 ✓ 其中挑算得最多的那条
        hits = [c for c in cands if re.search(r"(?<![\d.])" + re.escape(prefer) + r"(?![\d])", c)]
        if hits:
            return max(hits, key=score)
    return max(cands, key=len)
