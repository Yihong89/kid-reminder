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
