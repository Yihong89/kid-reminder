# -*- coding: utf-8 -*-
# 从 decamp2026-census.csv 算统计：正确率按天、按知识点、按模块。
# 口径（家长定过，别再改口）：错题的模块按老师板书主干定，做对的题只有题干、
# 模块按措辞推 —— 所以「做对的」那部分标签可信度低一档，别拿单个 2~3 题的格子说趋势。
import csv, collections, os
rows=list(csv.DictReader(open(os.path.join(os.path.dirname(__file__),"..","decamp2026-census.csv"),encoding="utf-8")))
def agg(key):
    d=collections.defaultdict(lambda:[0,0])
    for r in rows:
        k=key(r); d[k][0]+=1; d[k][1]+= (r["结果"]=="对")
    return d
tot=len(rows); right=sum(r["结果"]=="对" for r in rows)
print(f"总计 {tot} 题，对 {right}，错 {tot-right}，正确率 {right/tot:.0%}")
print("\n按天：")
for k,(n,ok) in sorted(agg(lambda r:r["天"]).items()):
    print(f"  {k}  {n} 题  对 {ok}  错 {n-ok}  {ok/n:.0%}")
print("\n按知识点：")
for k,(n,ok) in sorted(agg(lambda r:r["知识点"]).items(), key=lambda x:(x[1][1]/x[1][0], -x[1][0])):
    print(f"  {k:<6s} {n:>3} 题  对 {ok:>2}  {ok/n:>4.0%}  错 {n-ok}")
print("\n按模块（错的至少出现过一次的）：")
for k,(n,ok) in sorted(agg(lambda r:r["模块"]).items(), key=lambda x:(x[1][1]/x[1][0], -x[1][0])):
    if n-ok:
        bad="、".join(f"{r['天']}Q{r['题号']}" for r in rows if r["模块"]==k and r["结果"]=="错")
        flag="  ← 从没对过" if ok==0 else ""
        print(f"  {k:<14s} {n:>2} 题  对 {ok}  {ok/n:>4.0%}  错在：{bad}{flag}")
print("\n按题型：")
for k,(n,ok) in sorted(agg(lambda r:r["题型"]).items()):
    print(f"  {k:<5s} {n:>3} 题  对 {ok}  {ok/n:>4.0%}")

# ── 显著性 ────────────────────────────────────────────────────────
# 只有这一份实现（chi2.py）。以前临时脚本另写了一套，把同一批数据报成 p=0.0005，
# 实际是 0.011 —— 结论方向没变，但显著性被夸过，别再各写各的。
from chi2 import chi2_p, z2p
CANON={"染色计数":"计数","图形计数":"计数"}
for r in rows: r["n"]=int(r["题号"]); r["w"]=r["结果"]=="错"; r["k2"]=CANON.get(r["模块"],r["知识点"])
N=len(rows); NW=sum(1 for r in rows if r["结果"]=="错"); E=NW/N  # E = 每题错率；某段期望 = 段长 × E
print("\n卷面位置（五段，df=4）：")
obs=[];exp=[]
for lo,hi in [(1,5),(6,10),(11,15),(16,20),(21,25)]:
    g=[r for r in rows if lo<=r["n"]<=hi]; w=sum(r["w"] for r in g)
    obs.append(w); exp.append(len(g)*E); print(f"  第{lo:>2}-{hi:>2}题：错 {w}/{len(g)} = {w/len(g):.0%}")
X,P=chi2_p(obs,exp,4); print(f"  卡方 {X:.2f}  p={P:.5f}")
last=[r for r in rows if r["n"]>=21]; first=[r for r in rows if r["n"]<=10]
z,p=z2p(sum(r["w"] for r in last),len(last),sum(r["w"] for r in first),len(first))
print(f"  末5题 vs 前10题：z={z:.2f} p={p:.4f}")
print(f"  每天末5题错数：" + " ".join(f"{d}:{sum(r['w'] for r in rows if r['天']==d and r['n']>=21)}/5" for d in sorted({r['天'] for r in rows})))
for ty in ("选择题","填空题"):
    line=[]
    for lo,hi in ([(1,5),(6,10)] if ty=="选择题" else [(11,15),(16,20),(21,25)]):
        g=[r for r in rows if r["题型"]==ty and lo<=r["n"]<=hi]
        line.append(f"{lo}-{hi} {sum(r['w'] for r in g)}/{len(g)}={sum(r['w'] for r in g)/len(g):.0%}")
    print(f"  {ty}内部：" + "  ".join(line))
ks=sorted({r["k2"] for r in rows})
o=[sum(r["w"] for r in rows if r["k2"]==k) for k in ks]; e=[sum(1 for r in rows if r["k2"]==k)*E for k in ks]
X,P=chi2_p(o,e,len(ks)-1)
print(f"知识点（模块归一后，df={len(ks)-1}）：卡方 {X:.2f} p={P:.3f}" + ("　← 没过显著线，只当方向" if P>0.05 else ""))
for k in sorted(ks, key=lambda k:-sum(r["w"] for r in rows if r["k2"]==k)/sum(1 for r in rows if r["k2"]==k)):
    c=sum(1 for r in rows if r["k2"]==k); w=sum(r["w"] for r in rows if r["k2"]==k)
    print(f"  {k:<6}{c:>4} 题  错 {w:>3}  {w/c:.0%}")
a=[sum(r["w"] for r in rows if r["题型"]==t) for t in ("选择题","填空题")]
n=[sum(1 for r in rows if r["题型"]==t) for t in ("选择题","填空题")]
z,p=z2p(a[0],n[0],a[1],n[1]); print(f"题型：选择 {a[0]}/{n[0]}={a[0]/n[0]:.0%} vs 填空 {a[1]}/{n[1]}={a[1]/n[1]:.0%}  z={z:.2f} p={p:.2f}（注：题型和卷面位置绑死，分不开）")
