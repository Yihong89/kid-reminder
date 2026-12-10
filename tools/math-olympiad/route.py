import json, re, sys, glob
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
    if mid:
        take.append(max(mid, key=lambda p: p[1].count("=")))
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
}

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
        ok = (not narr) and (not logic) and len(eqs) >= 3 and has_ans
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
