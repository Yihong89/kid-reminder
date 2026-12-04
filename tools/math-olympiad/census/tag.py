# 75 题归类：错的 25 道按老师板书的解法归（已经和家长对过口径），对的 50 道只能按题干归
T = {
"D1": {1:"代数",2:"代数",3:"代数",4:"几何",5:"数论",6:"几何",7:"代数",8:"计数",9:"计数",10:"计数",
       11:"数论",12:"几何",13:"数论",14:"数论",15:"代数",16:"数论",17:"计数",18:"计数",19:"数论",20:"几何",
       21:"数论",22:"几何",23:"行程",24:"计数",25:"数论"},
"D2": {1:"代数",2:"数论",3:"代数",4:"代数",5:"计数",6:"几何",7:"数论",8:"数论",9:"行程",10:"计数",
       11:"数论",12:"数论",13:"代数",14:"代数",15:"计数",16:"数论",17:"计数",18:"计数",19:"计数",20:"代数",
       21:"几何",22:"计数",23:"计数",24:"数论",25:"计数"},
"D3": {1:"代数",2:"代数",3:"计数",4:"数论",5:"几何",6:"代数",7:"数论",8:"代数",9:"计数",10:"几何",
       11:"数论",12:"数论",13:"几何",14:"代数",15:"代数",16:"数论",17:"几何",18:"计数",19:"行程",20:"代数",
       21:"几何",22:"计数",23:"计数",24:"数论",25:"代数"},
}
WRONG = {"D1": {5,7,9,11,16,17,19,20,21,23}, "D2": {8,9,13,17,19,21,22,23}, "D3": {10,15,20,21,23,24,25}}
TOPICS = ["数论", "计数", "代数", "几何", "行程"]
def fmt(w, t): return f"{t-w}/{t} = {100*(t-w)/t:.0f}%" if t else "—"

print("① 按知识点（三天合计 75 题）")
tw = tt = 0
rows = []
for tp in TOPICS:
    t = sum(1 for d in T for n, v in T[d].items() if v == tp)
    w = sum(1 for d in T for n, v in T[d].items() if v == tp and n in WRONG[d])
    tw += w; tt += t; rows.append((tp, t, w))
for tp, t, w in sorted(rows, key=lambda r: -(r[1]-r[2])/r[1]):
    print(f"   {tp}：共 {t:>2} 题，对 {fmt(w,t)}")
print(f"   合计：共 {tt} 题，对 {fmt(tw,tt)}")

print("\n② 按题型（每卷 Q1–10 选择、Q11–25 填空，已用 None-of-above 硬标记核验）")
for lab, sel in (("选择题", lambda n: n <= 10), ("填空题", lambda n: n > 10)):
    t = sum(1 for d in T for n in T[d] if sel(n)); w = sum(1 for d in T for n in T[d] if sel(n) and n in WRONG[d])
    print(f"   {lab}：共 {t} 题，对 {fmt(w,t)}")

print("\n③ 逐日 × 题型")
for d in ("D1", "D2", "D3"):
    a = sum(1 for n in T[d] if n <= 10); aw = sum(1 for n in T[d] if n <= 10 and n in WRONG[d])
    b = sum(1 for n in T[d] if n > 10); bw = sum(1 for n in T[d] if n > 10 and n in WRONG[d])
    print(f"   {d}：选择 {fmt(aw,a)}   填空 {fmt(bw,b)}   整卷 {fmt(aw+bw,a+b)}")

print("\n④ 逐日 × 知识点（对/总数）")
print("   " + " " * 6 + "".join(f"{d:>12}" for d in ("D1", "D2", "D3")) + "     三天")
for tp in TOPICS:
    cells = []
    for d in ("D1", "D2", "D3"):
        t = sum(1 for n, v in T[d].items() if v == tp); w = sum(1 for n, v in T[d].items() if v == tp and n in WRONG[d])
        cells.append(f"{t-w}/{t}")
    t = sum(1 for d in T for n, v in T[d].items() if v == tp); w = sum(1 for d in T for n, v in T[d].items() if v == tp and n in WRONG[d])
    print(f"   {tp}      " + "".join(f"{c:>12}" for c in cells) + f"     {fmt(w,t)}")
print("\n   合并对照：数论+计数 " + fmt(sum(w for tp, t, w in rows if tp in ("数论","计数")), sum(t for tp, t, w in rows if tp in ("数论","计数")))
      + "   vs   代数+几何+行程 " + fmt(sum(w for tp, t, w in rows if tp not in ("数论","计数")), sum(t for tp, t, w in rows if tp not in ("数论","计数"))))
