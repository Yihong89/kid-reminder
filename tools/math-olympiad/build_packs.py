#!/usr/bin/env python3
"""从三个真源重生成 packs.json（答案册和网页唯一的题目清单）。

三个真源各管一件事，谁也不抄谁：
  decamp2026-census.csv  —— 哪道题错了、归哪个模块（家长报名单 + 老师板书归类，唯一权威）
  kidreminder.db         —— 题面、选项、老师的标准答案、两张裁图的文件名
  module_map.json        —— 模块词 -> 哪个分册（词表没登记的模块直接报错，不静默丢题）

为什么要单独这么个脚本：早先 packs.json 是临时拼出来的，Day 8 想加进去只能手改 JSON，
手改就会漏（漏一道，网页少一题、册子也少一题，还都看不出来）。现在重跑一遍就对。
"""
import csv, json, os, re, sqlite3, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
DB    = os.path.expanduser("~/kidreminder/kidreminder.db")
CSV   = os.path.join(TOOLS, "decamp2026-census.csv")
MAP   = os.path.join(TOOLS, "module_map.json")
OUT   = "/tmp/drill/packs.json"


def main():
    mp  = json.load(open(MAP, encoding="utf-8"))
    mod_pack = mp["mod_pack"]
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    rows = con.execute("select * from math_questions where source_ref like 'decamp2026%'").fetchall()
    by_ref = {}
    for r in rows:
        m = re.match(r"decamp2026(d\d+)-q(\d+)", r["source_ref"])
        if not m:
            continue
        day = "Day " + m.group(1)[1:]
        by_ref[(day, int(m.group(2)))] = r

    wrong = []
    for c in csv.DictReader(open(CSV, encoding="utf-8")):
        if c["结果"].strip() != "错":
            continue
        day = "Day " + c["天"][1:]
        n   = int(c["题号"])
        r   = by_ref.get((day, n))
        if r is None:
            sys.exit(f"census 里 {c['天']}Q{n} 标了错，库里却没有这道题 —— 先导入，别硬出册子")
        pack = mod_pack.get(c["模块"])
        if not pack:
            sys.exit(f"{c['天']}Q{n} 的模块「{c['模块']}」没进 module_map.json，"
                     f"不知道归哪个分册，拒绝静默丢题")
        opts = r["options"]
        try:
            opts = json.loads(opts) if opts else []
        except Exception:
            opts = [x for x in re.split(r"\s{2,}|\|", opts) if x]
        wrong.append({
            "ref": r["source_ref"], "day": day, "num": n,
            "census_module": c["模块"], "know": c["知识点"],
            "type": r["type"], "difficulty": r["difficulty"],
            "prompt": r["prompt"] or "", "options": opts or [],
            "key": r["correct_answer"] or "",
            "image": r["image"] or "", "answer_image": r["answer_image"] or "",
            "marks": r["marks"],
        })

    # 分组只为了人看和分册脚本取用；route 自己按 mod_pack 决定进哪本册子，
    # 所以这里按 slug 分组最直白（分册名 = 网页模块卡的名字）
    packs = {}
    for it in wrong:
        slug = mod_pack[it["census_module"]]
        it["pack"] = slug
        packs.setdefault(slug, []).append(it)
    for k in packs:
        packs[k].sort(key=lambda x: (int(x["day"].split()[1]), x["num"]))
    out = {k: packs[k] for k in sorted(packs, key=lambda s: -len(packs[s]))}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tot = sum(len(v) for v in out.values())
    print(f"写好 {OUT}：{tot} 题，{len(out)} 个模块")
    for k, v in out.items():
        days = sorted({int(x['day'].split()[1]) for x in v})
        print(f"  {k:12s} {len(v):>3} 题   来自 Day {days}")
    miss = [f"{x['day']}Q{x['num']}" for x in wrong if not x["image"] or not x["answer_image"]]
    print("  缺图：" + (", ".join(miss) if miss else "无 ✓"))


if __name__ == "__main__":
    main()
