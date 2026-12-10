import json, os, re, sys, glob
sys.path.insert(0, "/tmp/drill")
from eqx import eq_of

def nums(t):
    out = set()
    for m in re.finditer(r"\d+(?:\.\d+)?", t):
        try: out.add(float(m.group()))
        except ValueError: pass
    return out

def keyval(key):
    m = re.search(r"(\d+(?:[.,]\d+)?)", str(key).replace(",", ""))
    return float(m.group(1)) if m else None

def chain_ok(eqs, key):
    """挑出的等式要接得上：最后一步必须出现答案值，且它用到的数至少六成在前面出现过。"""
    if not eqs:
        return False
    kv = keyval(key)
    last = nums(eqs[-1])
    if kv is not None and kv not in last:
        return False
    gave = set()
    for e in eqs[:-1]:
        gave |= nums(e)
    need = last - ({kv} if kv is not None else set())
    if not need:
        return True
    return len(need & gave) >= max(1, int(len(need) * 0.6))

NARR = re.compile(r"\b(saved|deposit|withdrawal|spent|bought|sold|price|cost|profit|age|father|mother|"
                  r"brother|sister|son|daughter|fills|tank|pool|speed|distance|leaves|meets|arrives|"
                  r"travels|rides|tickets|earns|salary|discount|weighs)\b", re.I)
PEOPLE = set("Alan Ben Chris Mary Tom John Anna Lisa Peter Kate Amy Mark Sam Jane David Emma Ryan "
             "Wei Li Ming Mei Ling Hui Xiao".split())

def eqs_of(steps, prefer=None):
    out = []
    for i, s in enumerate(steps):
        if s.lower().startswith("so the answer"):
            continue
        e = eq_of(s, prefer)
        if e:
            out.append((i, e))
    return out

def pick(eqs, key="", k=5):
    """挑 k 行：开头 1~2 行列式 + 出答案那行（必须在）+ 中间关键一步 + 收尾一行。
    出答案那行被挤掉是最伤的，之前就是这么把 3 x 6 / 2 = 9 弄丢的。"""
    if len(eqs) <= k:
        return eqs[:]
    kv = keyval(key)
    hit = [p for p in eqs if kv is not None and kv in nums(p[1])]
    ai = hit[-1][0] if hit else eqs[-1][0]
    take = [eqs[0]]
    if eqs[1][0] != ai:
        take.append(eqs[1])
    mid = [p for p in eqs[2:-1] if p[0] != ai]
    # 中间补几步时按"等号多＝链条长"排，补足到 k 行。早先这里只塞一条，
    # 于是 CAF = 180 - 90 = 90 这种关键角度步被挤掉，答案册上有、网页上没有。
    mid.sort(key=lambda p: (p[1].count("="), len(p[1])), reverse=True)
    take.extend(mid[:max(0, k - 3)])
    if not any(p[0] == ai for p in take):
        take.append([x for x in eqs if x[0] == ai][0])
    take.append(eqs[-1])
    seen, out = set(), []
    for p in sorted(set(map(tuple, take)), key=lambda q: q[0]):
        if p[0] not in seen:
            seen.add(p[0]); out.append(p)
    return out[:k]

def load():
    RAW = json.load(open("/tmp/drill/packs.json"))
    ITEMS = {}
    for lst in RAW.values():
        for it in lst:
            ITEMS[it["ref"]] = it
    S = {}
    for f in glob.glob("/tmp/drill/solved/*.json"):
        d = json.load(open(f, encoding="utf-8"))
        S[d["ref"]] = d
    import kid_answers
    C2R = {q["code"]: q["ref"] for q in json.load(open("/tmp/drill/seven.json"))}
    for a in kid_answers.ANSWERS:
        r = C2R.get(a["code"])
        if r and r not in S:
            st, trap = [], ""
            for b in a["blocks"]:
                if b[0] in ("p", "para", "bullet"):
                    st += [x.strip() for x in re.split(r"(?<=[.!?])\s+", b[1]) if x.strip()]
                elif b[0] == "trap":
                    trap = b[1]
            S[r] = {"steps": st, "key": a["key"], "trap": trap,
                    "board_method": "", "board_readable": True, "key_matched": True,
                    "confident": True, "verification": "", "concern": "", "idx": -1}
    return ITEMS, S

# 推理为先的模块：靠表格、枚举、约束讲道理，光给五行等式会把思路丢掉，走整句版。
# 纯计算的模块（整除、比例面积、裂项、圆与割补、周期余数、角度……）走算式版。
LOGIC_MODULES = {
    "染色计数", "排列组合与插空", "枚举与插空", "抽屉与最不利", "操作与博弈",
    "容斥", "三视图数面", "数阵图", "操作与不变量", "坐标与规律", "极值构造",
    # Day 8 补：数位与数字谜原先不在表里，Q24 被当成纯计算题，五行等式抠出来是
    # "need 19 x (...)" "hold 16 x 25 + ..." 这种从句子中间截的渣，孩子读不通。
    "数位与数字谜", "数谜与数字谜", "完全平方数", "最不利构造",
}

# 内容级闸门：光看模块名不够，还得看这道题的解题步骤本身是不是整句话。
CONNECTORS = set("""need needs hold holds give gives giving so but and or which because since then while
when from with that this into onto has have had must can will would should says say tells tell makes make
getting taking putting leaving using asking wants want gets got there here every each other same about
after before during during""".split())

def narr_steps(steps):
    """（暂未启用）步骤本身都是长句子时的判据；solved 里的 steps 天生就是句子，
    所以这条不能当判流条件，留着只是备查。"""
    if not steps:
        return False
    long_ = sum(1 for x in steps if len(str(x).split()) >= 12)
    return long_ * 2 >= len(steps)

def junk_eq(sel):
    """算式行开头是英文虚词（need / hold / gives ...）= 从句子中间截断的，读不通。"""
    for e in sel:
        m = re.match(r"\s*([A-Za-z]{3,})\b", e or "")
        if m and m.group(1).lower() in CONNECTORS:
            return True
    return False

def modes():
    ITEMS, S = load()
    prose, eqm = [], []
    for ref, it in ITEMS.items():
        p = it.get("prompt") or ""
        narr = bool(NARR.search(p)) or any(w in PEOPLE for w in re.findall(r"\b[A-Z][a-z]{2,}\b", p))
        d = S.get(ref, {"steps": [], "key": ""})
        kv = keyval(d.get("key", ""))
        pref = None
        if kv is not None:
            pref = str(int(kv)) if float(kv).is_integer() else str(kv)
        eqs = eqs_of(d["steps"], pref)
        sel = [e for _, e in pick(eqs, d.get("key", ""))]
        # 走算式版的条件：没有故事背景、至少 3 行等式、且答案值确实在某行里出现过。
        # 三条任一不满足就走整句版——宁可多给两句整话，也不要一堆接不上的半截等式。
        # 答案值出现在解题过程里就行（等式抠漏了不算这道题不是算式题）
        has_ans = kv is None or bool(pref and re.search(r"(?<![\d.])" + re.escape(pref) + r"(?![\d])",
                                                        " ".join(d["steps"])))
        logic = it.get("census_module") in LOGIC_MODULES
        # 闸门：故事背景 / 推理型模块 / 等式行不足 3 行 / 答案值不在过程里 / 等式行开头是虚词渣。
        ok = ((not narr) and (not logic) and len(eqs) >= 3 and has_ans
              and not junk_eq(sel))
        (eqm if ok else prose).append(ref)
    return prose, eqm, ITEMS, S

if __name__ == "__main__":
    prose, eqm, ITEMS, S = modes()
    print(f"  算式版 {len(eqm)} 题   整句版 {len(prose)} 题")
    for ref in sorted(prose):
        it = ITEMS[ref]; d = S.get(ref, {})
        sel = [e for _, e in pick(eqs_of(d.get("steps", [])))]
        print(f"     {ref:20s} {it['census_module']:9s} 等式{len(sel)}行  末行:{(sel[-1] if sel else '(无)')[:30]:30s} 键={str(d.get('key'))[:10]}")
    json.dump(sorted(prose), open("/tmp/drill/prose_mode.json", "w"), ensure_ascii=False)
    print("  prose_mode.json 写好 ✓")


# ---- 答案内容的唯一出处 -------------------------------------------------
# 网页上的"一题一练"和 PDF 答案册必须说同一套话，所以取行逻辑只留这一份。
_CACHE = {}

def db_text():
    """题面、选项、分值以库里为准——裁图和题面本来就是导入时那一份。"""
    import sqlite3
    out = {}
    try:
        db = sqlite3.connect("file:" + os.path.expanduser("~/kidreminder/kidreminder.db") +
                            "?mode=ro", uri=True)
        for ref, prompt, opts, marks in db.execute(
                "SELECT source_ref, prompt, options, marks FROM math_questions "
                "WHERE source_ref LIKE 'decamp2026%'"):
            out[ref] = {"prompt": prompt or "", "options": opts or "", "marks": marks}
        db.close()
    except Exception:
        pass
    return out


def data():
    if "items" not in _CACHE:
        items, solv = load()
        for ref, extra in db_text().items():
            if ref in items:
                items[ref].update({k: v for k, v in extra.items() if v})
        _CACHE["items"], _CACHE["solv"] = items, solv
        _CACHE["prose"] = set(modes()[0])
    return _CACHE["items"], _CACHE["solv"], _CACHE["prose"]


def code_of(ref):
    """题号要和答案册上印的一模一样：D1Q07，不是 D1Q7。"""
    m = re.match(r"decamp2026d(\d+)-q(\d+)", ref)
    return f"D{m.group(1)}Q{m.group(2).zfill(2)}" if m else ref


# 卷子里是 unicode 数学符号（× ÷ − ∠ ∥ π）✓ 取算式之前一律换成 ASCII ✓
# 这张表和答案册用的是同一份——两边符号处理不一致，算式就会一边有一边没有。
# 下标 / 上标必须换：base-14 字体没有 ₁ ₂ 这些字形，PyMuPDF 直接画成 "?"，
# 答案册上就出现 O? O? —— 而这题整题就靠区分两个圆心 O₁ / O₂ 说话。
MUL = str.maketrans({"×": "x", "÷": "/", "−": "-", "²": "^2", "³": "^3",
                     "₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4", "₅": "5",
                     "₆": "6", "₇": "7", "₈": "8", "₉": "9",
                     "⁰": "^0", "¹": "^1", "⁴": "^4", "⁵": "^5", "⁶": "^6",
                     "⁷": "^7", "⁸": "^8", "⁹": "^9", "°": " deg",
                     "－": "-", "＝": "=", "，": ",", "：": ":", "（": "(", "）": ")",
                     "．": ".", "–": "-", "—": "-", "“": '"', "”": '"', "’": "'",
                     "′": "'", "√": "sqrt", "π": "pi", "△": "triangle ",
                     "∠": "angle ", "∥": "//", "≠": "!=", "≤": "<=", "≥": ">=",
                     "½": "1/2", "¼": "1/4", "·": ".", "\u2026": "..."})


def clean(s):
    # 下标记号并起来：V_J : V_T -> VJ : VT（PDF 早就是这样，网页之前漏洗）
    s = re.sub(r'([A-Za-z])_([A-Za-z0-9])', r'\1\2', s)
    s = re.sub(r'([A-Za-z])_([A-Za-z0-9])', r'\1\2', s)  # 二次，处理 V_J_T
    return str(s).translate(MUL)


def trap_line(t):
    """丢分点只留一句：先按句号切 ✓ 挑第一句够长的 ✓ 再按网页可读长度收尾 ✓
    家长反复说过"文字太多看着累"✓ 整段倒上去就没人读。"""
    t = clean(t or "").strip()
    cand = [x.strip() for x in re.split(r"(?<=[.!?])\s+", t) if len(x.strip()) > 40]
    t = cand[0] if cand else t
    if len(t) > 240:
        t = t[:240].rsplit(" ", 1)[0] + " …"
    return t


def _map():
    return json.load(open("/tmp/drill/module_map.json"))


def mod_en(cn):
    return _map()["mod_en"].get(cn, cn)


def pack_of(cn):
    """这题属于哪一册——网页上要给一个跳到答案册的链接。"""
    return _map()["mod_pack"].get(cn, "")


def road(board_method):
    """老师那条路压成一行，(1)(2)(3) 的分步用 > 连起来，和答案册同样处理。"""
    bm = re.sub(r"[“”‘’]", "'", board_method or "")
    for mark in ("Her road:", "His road:", "Road taken:", "her road:", "his road:"):
        if mark in bm:
            bm = bm.split(mark, 1)[1]
            break
    else:
        return ""
    bm = re.sub(r"\(\d+\)\s*", " > ", bm)
    bm = re.split(r"\.\s+[A-Z]", bm)[0].strip(" .>")
    while len(bm) > 150 and " > " in bm:
        bm = bm.rsplit(" > ", 1)[0]
    return bm


def render_lines(ref):
    """返回这题在答案页上该显示什么：算式版给 5 行真算式（带半句理由），
    整句版给最多 6 句完整话。PDF 和网页都从这里取，保证两边一致。"""
    ITEMS, S, PROSE = data()
    it = ITEMS.get(ref)
    d = S.get(ref)
    if not it or not d:
        return None
    key = str(d.get("key") or "")
    kv = keyval(key)
    pref = None
    if kv is not None:
        pref = str(int(kv)) if float(kv).is_integer() else str(kv)
    mode = "prose" if ref in PROSE else "eq"
    lines = []
    steps = [clean(s) for s in d["steps"]]
    if mode == "eq":
        eqs = eqs_of(steps, pref)
        why_at = {}
        for si, s in enumerate(steps):
            if s.lower().startswith("so the answer"):
                continue
            if not eq_of(s, pref) and eqs and si - 1 not in why_at:
                r = re.sub(r"[“”‘’]", "'", s).strip().rstrip(".")
                if 22 <= len(r) <= 58 and not any(c.isdigit() for c in r[:6]):
                    why_at[eqs[-1][0]] = r
        for si, e in pick(eqs, key):
            lines.append({"eq": e, "why": why_at.get(si)})
        lines = lines[:5]
    else:
        for s in steps:
            if s.lower().startswith("so the answer is"):
                continue
            t = s.strip()
            if len(t) < 30:
                continue
            lines.append({"text": t})
            if len(lines) >= 6:
                break
    return {"ref": ref, "code": code_of(ref), "mode": mode, "lines": lines,
            "rule": road(d.get("board_method")),
            "trap": trap_line(d.get("trap")),
            "key": key, "day": it["day"], "num": it["num"], "marks": it.get("marks"),
            "module_en": mod_en(it.get("census_module") or ""),
            "module_cn": it.get("census_module") or "",
            "pack": pack_of(it.get("census_module") or ""),
            "image": it.get("image"), "answer_image": it.get("answer_image"),
            "prompt": it.get("prompt") or "", "options": it.get("options") or "",
            "paper": it.get("paper") or ""}
