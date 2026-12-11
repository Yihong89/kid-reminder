# -*- coding: utf-8 -*-
"""生成错题下载站的索引页 ~/kidreminder/drills/index.html。

数据全部现算：普查表 decamp2026-census.csv 给对错与模块，packs.json 给每册装了哪些题，
PDF 是否存在、多大，直接看文件 —— 所以重跑一次页面就和新册子对齐，不会出现"页面写着有、
点开是 404"。
"""
import os, csv, json, collections, time, html, shutil
import ui_parts as UI   # 一题一练 / 问 Qwen 两块界面

HOME = os.path.expanduser("~")
TOOLSDIR = f"{HOME}/kidreminder/tools/math-olympiad"
DRILLS = f"{HOME}/kidreminder/drills"
CENSUS = f"{TOOLSDIR}/decamp2026-census.csv"
PACKS = "/tmp/drill/packs.json"

# 册子顺序就是给孩子的建议顺序：错的密度高的先做。
MAP = json.load(open("/tmp/drill/module_map.json", encoding="utf-8"))
MOD_PACK, META = MAP["mod_pack"], MAP["packs"]
ORDER = ["geometry-ratios", "divisibility", "counting", "telescoping", "motion-games"]

def census_stats():
    rows = list(csv.DictReader(open(CENSUS, encoding="utf-8")))
    wrong = [r for r in rows if r["结果"] == "错"]
    by_day = collections.defaultdict(lambda: [0, 0])
    by_mod = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        d = by_day[r["天"]]; m = by_mod[r["模块"]]
        d[1] += 1; m[1] += 1
        if r["结果"] == "错":
            d[0] += 1; m[0] += 1
    # 归类规则与 census/chart.py 的 CANON 同一条：染色/图形计数按「计数」算，
    # 否则网页这张表和那张图会对不上（图上计数 52 题、表里 50 题，家长一问就露馅）。
    CANON = {"染色计数": "计数", "图形计数": "计数"}
    by_cat = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        c = CANON.get(r["模块"], r["知识点"])
        by_cat[c][1] += 1
        if r["结果"] == "错":
            by_cat[c][0] += 1
    # 卷面位置五段（每段 5 题 x 天数），图上第二条用的就是它
    band = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        k = (int(r["题号"]) - 1) // 5 + 1
        band[k][1] += 1
        if r["结果"] == "错":
            band[k][0] += 1
    return rows, wrong, by_day, by_mod, by_cat, band

def main():
    rows, wrong, by_day, by_mod, by_cat, band = census_stats()
    raw = json.load(open(PACKS, encoding="utf-8"))
    packs = {s: [] for s in ORDER}
    for v in raw.values():
        for it in v:
            packs[MOD_PACK[it["census_module"]]].append(it)
    rate = round(100 * len(wrong) / len(rows))
    nday = len(by_day)
    b1 = round(100 * band[1][0] / band[1][1]) if band[1][1] else 0
    b5 = round(100 * band[5][0] / band[5][1]) if band[5][1] else 0
    chart = f"stats-{nday}days.png"
    if not os.path.exists(f"{DRILLS}/{chart}"):
        # chart.py 画在 census/ 下，网页要的是 drills/ 里那份；两边路径我都知道，
        # 就自己搬，别只喊一句让人去拷（第七、八天那两张都是手工拷的）。
        src = f"{TOOLSDIR}/census/{chart}"
        if os.path.exists(src):
            shutil.copyfile(src, f"{DRILLS}/{chart}")
            print(f"  清点图从 census/ 拷进 drills/：{chart}")
        else:
            print(f"  ⚠ 缺 {chart}（先跑 python3 census/chart.py），页面图会是碎图")
    print(f"  五段位置错率: " + "  ".join(f"{i*5-4}-{i*5}题 {band[i][0]}/{band[i][1]}" for i in range(1, 6)))
    print("  五类知识点: " + "  ".join(f"{k} {v[0]}/{v[1]}" for k, v in
          sorted(by_cat.items(), key=lambda kv: -kv[1][0] / kv[1][1])))
    titles = {k: v["cn"] for k, v in META.items()}
    blurbs = {k: v.get("blurb", "") for k, v in META.items()}

    cards = []
    for slug in ORDER:
        meta = META[slug]
        items = packs.get(slug, [])
        qf, af = f"{slug}-questions.pdf", f"{slug}-answers.pdf"
        qp, ap = f"{DRILLS}/{qf}", f"{DRILLS}/{af}"
        qok, aok = os.path.exists(qp), os.path.exists(ap)

        def btn(href, ok, label):
            if not ok:
                return f'<a class="btn wait" aria-disabled="true">{label} · 待生成</a>'
            kb = round(os.path.getsize(f"{DRILLS}/{href}") / 1024)
            return f'<a class="btn" href="/drills/{href}">{label}<span class="kb">{kb} KB</span></a>'

        mods = collections.Counter(i["census_module"] for i in items)
        chips = " ".join(f'<span class="chip">{html.escape(m)} {c}</span>'
                         for m, c in sorted(mods.items(), key=lambda kv: -kv[1]))
        nums = " ".join(f'<span class="n">D{i["day"].split()[1]}Q{i["num"]}</span>'
                        for i in sorted(items, key=lambda x: (x["day"], x["num"])))
        err = [sum(1 for i in items if False), len(items)]  # 占位，下面用普查表重算
        codes = {f'{i["day"].split()[1]}-{i["num"]}' for i in items}
        mod_cn = {k for k, v in MOD_PACK.items() if v == slug}
        tot_mod = sum(1 for r in rows if r["模块"] in mod_cn)
        wr_mod = sum(1 for r in rows if r["模块"] in mod_cn and r["结果"] == "错")
        pct = f'{round(100 * wr_mod / tot_mod)}%' if tot_mod else "—"
        err = (wr_mod, tot_mod)
        cards.append(f"""
  <section class="card">
    <div class="head">
      <h2>{html.escape(titles[slug])}</h2>
      <div class="stat"><b>{len(items)}</b> 题 · 这些模块合计错误率 <b class="{'hot' if err and err[0]/err[1] >= .5 else ''}">{pct}</b></div>
    </div>
    <p class="blurb">{html.escape(blurbs[slug])}</p>
    <div class="chips">{chips}</div>
    <div class="acts">{btn(qf, qok, "题目册")}{btn(af, aok, "答案册")}</div>
    <details><summary>装了哪些题（{len(items)} 题）</summary><div class="nums">{nums}</div></details>
  </section>""")

    days = "".join(
        f'<div class="d"><span>{d.replace("D","Day ")}</span><b class="{'' if w/l < .6 else 'hot'}">{round(100*(l-w)/l)}%</b>'
        f'<em>错 {w}/{l}</em></div>' for d, (w, l) in sorted(by_day.items()))

    css_extra, daily_html = UI.CSS_EXTRA, UI.DAILY_HTML
    ask_html, script = UI.ASK_HTML, UI.SCRIPT
    doc = f"""<!doctype html>
<html lang="zh"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>错题分册 · DEC Camp 2026</title>
<style>
:root {{ --ink:#1f2937; --red:#c0392b; --blue:#2b6cb0; --line:#e5e9ef; --bg:#f6f8fb; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink);
       font:15px/1.65 -apple-system,"PingFang SC","Hiragino Sans GB",system-ui,sans-serif; }}
.wrap {{ max-width:820px; margin:0 auto; padding:22px 16px 60px; }}
h1 {{ font-size:25px; margin:0 0 4px; }}
.sub {{ color:#5b6b7f; margin:0 0 18px; font-size:13.5px; }}
.top {{ background:#fff; border:1px solid var(--line); border-radius:14px; padding:16px 18px; margin-bottom:16px; }}
.days {{ display:flex; flex-wrap:wrap; gap:8px; margin-top:10px; }}
.d {{ background:#eef2f7; border-radius:9px; padding:6px 10px; font-size:12.5px; display:flex; gap:7px; align-items:baseline; }}
.d b {{ color:var(--blue); font-size:14px; }} .d b.hot {{ color:var(--red); }} .d em {{ color:#6b7a8d; font-style:normal; }}
.big {{ font-size:13.5px; color:#42536a; }} .big b {{ font-size:17px; color:var(--red); }}
.chart {{ display:block; width:100%; height:auto; border:1px solid var(--line); border-radius:10px; margin-top:12px; }}
.card {{ background:#fff; border:1px solid var(--line); border-radius:14px; padding:16px 18px; margin-bottom:14px; }}
.head {{ display:flex; justify-content:space-between; align-items:baseline; gap:10px; flex-wrap:wrap; }}
h2 {{ font-size:18px; margin:0; }}
.stat {{ font-size:12.5px; color:#6b7a8d; }} .stat b {{ color:var(--blue); }} .stat b.hot {{ color:var(--red); }}
.blurb {{ margin:7px 0 10px; font-size:13.5px; color:#42536a; }}
.chips {{ display:flex; flex-wrap:wrap; gap:6px; margin-bottom:12px; }}
.chip {{ background:#eef2f7; color:#41526a; border-radius:20px; padding:3px 10px; font-size:12px; }}
.acts {{ display:flex; gap:10px; flex-wrap:wrap; }}
.btn {{ display:inline-flex; gap:9px; align-items:baseline; background:var(--blue); color:#fff; text-decoration:none;
       padding:10px 16px; border-radius:9px; font-size:14.5px; font-weight:600; }}
.btn .kb {{ font-size:11.5px; opacity:.8; font-weight:400; }}
.btn.wait {{ background:#d6dde6; color:#7d8b9c; }}
details {{ margin-top:11px; font-size:13px; color:#5b6b7f; }}
.nums {{ display:flex; flex-wrap:wrap; gap:5px; margin-top:8px; }}
.n {{ background:#f2f5f9; border:1px solid var(--line); border-radius:6px; padding:2px 7px; font-size:11.5px;
     font-family:ui-monospace,Menlo,monospace; }}
.foot {{ color:#7c8a9c; font-size:12px; margin-top:22px; }}
{css_extra}
</style></head><body><div class="wrap">
<h1>错题分册 · 2026 DEC Camp</h1>
<p class="sub">卷子上真做错的 {len(wrong)} 题，按模块装订成册。每个模块两本：题目册（两题一页，高图独占一页，留了草稿区）和答案册一题一页：题目原图、老师那条路压成一行、五行算式（推理类的给整句）、大号答案、底下附老师板书原图。
下面两块可以直接在网页上用：<b>一题一练</b>每天给一道（答案和答案册同一份内容），<b>问 Qwen</b>把卷子上那张图直接发给本机模型问思路。</p>

{daily_html}
{ask_html}
<div class="top">
  <div class="big">{len(rows)} 题里错了 <b>{len(wrong)}</b> 题（{rate}%），越往后错得越多 —— 第 21–25 题错 {b5}%，第 1–5 题只错 {b1}%。</div>
  <div class="days">{days}</div>
  <a href="/drills/{chart}"><img class="chart" src="/drills/{chart}" alt="{nday} 天错题统计图"></a>
</div>
{''.join(cards)}
<p class="foot">数据源：decamp2026-census.csv（逐题对错，老师板书定模块）+ kidreminder.db（题面与答案裁图）。<br>
本页与 PDF 由 tools/math-olympiad 生成，{time.strftime("%Y-%m-%d %H:%M")}</p>
{script}
</div></body></html>"""

    os.makedirs(DRILLS, exist_ok=True)
    out = f"{DRILLS}/index.html"
    open(out, "w", encoding="utf-8").write(doc)
    have = sum(1 for slug in ORDER if os.path.exists(f"{DRILLS}/{slug}-questions.pdf"))
    print(f"  写好 {out}  {len(doc)/1024:.1f} KB  {len(ORDER)} 个模块共 {sum(len(v) for v in packs.values())} 题  PDF 已就位 {have}/{len(ORDER)}")

if __name__ == "__main__":
    main()
