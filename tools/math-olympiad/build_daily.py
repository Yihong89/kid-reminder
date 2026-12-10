# -*- coding: utf-8 -*-
"""生成 ~/kidreminder/drills/daily.json —— 网页"一题一练"和"问 Qwen"的数据。

内容全部走 route.render_lines()，和答案册同一份取行逻辑：网页上看到的算式
和 PDF 上印的一致，不会出现两边说法不同。题面与选项以 kidreminder.db 为准。
"""
import json, os, sys, datetime
sys.path.insert(0, "/tmp/drill")
import route

OUT = os.path.expanduser("~/kidreminder/drills/daily.json")
ITEMS, SOLV, PROSE = route.data()

rows = []
for ref in sorted(ITEMS):
    r = route.render_lines(ref)
    if not r or not r["lines"]:
        continue
    opts = r["options"]
    if isinstance(opts, str) and opts.strip().startswith("["):
        try:
            opts = json.loads(opts)
        except Exception:
            opts = [x.strip() for x in opts.split("\n") if x.strip()]
    elif isinstance(opts, str) and opts.strip():
        opts = [x.strip() for x in opts.split("\n") if x.strip()]
    else:
        opts = []
    r["options"] = opts
    rows.append(r)

# 顺序按卷子日期+题号，网页按日期轮播时就是卷子的原始顺序
rows.sort(key=lambda r: (r["day"], r["num"]))
doc = {"generated": datetime.date.today().isoformat(),
       "count": len(rows), "items": rows}
json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
eq = sum(1 for r in rows if r["mode"] == "eq")
print(f"  写好 {OUT}")
print(f"  {len(rows)} 题（算式版 {eq} / 整句版 {len(rows) - eq}） "
      f"{os.path.getsize(OUT) / 1024:.0f} KB")
miss = [r["code"] for r in rows if not r["image"] or not r["answer_image"]]
print(f"  缺图: {miss or '无 ✓'}")
nopic = [r["code"] for r in rows if not os.path.exists(
    os.path.expanduser(f"~/kidreminder/math-images/{r['image']}"))]
print(f"  裁图文件不存在: {nopic or '无 ✓'}")
