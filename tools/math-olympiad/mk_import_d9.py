# -*- coding: utf-8 -*-
"""Day 9 入库 JSON 的装配脚本。

题面（prompt/options）是逐张看过 crops-d9 里的图抄下来的，一个字母都没猜：
选择题（Q1-10，卷面横幅 Multiple Choices）把五个选项全录；填空题（Q11-25，横幅
Short-Answer Questions）没有选项，答案空是卷面上那条下划线。

correctAnswer 不在这里手写——从 /tmp/drill/solved/NN.json 的 key 取，那是照老师板书
定的，两处写难免漂移。explanation 也是从 solved 里拼：老师的路线（board_method）+
她栽的那一步（trap），都是英文册子之外给家长看的那一栏，用中文。

跑之前先把 solved 补齐，缺哪个就报哪个，不会写出半截的 JSON。
"""
import io, json, os, sys

DR = os.path.expanduser("~/kidreminder/tools/math-olympiad")
WRONG = [3, 4, 6, 7, 10, 20, 21, 23, 24, 25]
SOLVED = {3: 74, 4: 75, 6: 76, 7: 77, 10: 78, 20: 79, 21: 80, 23: 81, 24: 82, 25: 83}

# 题面逐字抄自裁图；options 里保持卷面上的原文和顺序
Q = {
 3: dict(type="mcq",
    prompt=("At a gathering of 50 people, there are 20 people who all know each other and 30 "
            "people who know no one. People who know each other hug, and people who do not know "
            "each other exchange gifts. How many gifts are sent out within the group?"),
    options=["A. 1030", "B. 1035", "C. 1040", "D. 2060", "E. None of above is correct"]),
 4: dict(type="mcq",
    prompt=("There are three circles of area S placed on the table, the area of the table covered "
            "by the circles is 2S + 4 and the two overlapping pieces are of equal area, the "
            "straight line a passes through the centres of the two circles A and B, if the area "
            "of the area covered by the circles below the straight line a is 18, find the value "
            "of the area of the circle S."),
    options=["A. 8", "B. 12", "C. 16", "D. 20", "E. None of above is correct"]),
 6: dict(type="mcq",
    prompt=("Amy and Belinda walked from locations A and B, respectively, heading towards each "
            "other, and meet at location C. If Amy departs 2 hours earlier, they will meet at "
            "location D. If Belinda departs 6 hours earlier, they will meet at location E. If Amy "
            "starts from location B and Belinda starts from location A at the same time, they will "
            "also meet at location E. If both of them start from location A at the same time, by "
            "the time Amy reaches location B, Belinda just reaches location D. How long does it "
            "take for Belinda to run the entire distance in hours?"),
    options=["A. 16", "B. 18", "C. 20", "D. 22", "E. None of above is. correct"]),
 7: dict(type="mcq",
    prompt=("In a certain country, primary school classes start at 8:00 a.m. and end when the "
            "hour hand and the minute hand first overlap. The next class starts at the next exact "
            "hour and ends when the hands overlap again, and so on. School is over at 4:00 p.m. "
            "How many hours a day does a primary school student in this country have to attend "
            "classes?"),
    options=["A. 4", "B. 5", "C. 6", "D. 7", "E. None of above is correct"]),
 10: dict(type="mcq",
    prompt=("Take some numbers from natural numbers 1 to 50, with each of the chosen numbers is "
            "not a multiple of any other chosen numbers. At most how many number can be chosen?"),
    options=["A. 15", "B. 25", "C. 27", "D. 28", "E. None of above"]),
 # 卷面两处印错（老师在卷上用红笔补了 %，我们重敲的题面按补全的读，图里仍是原样）：
 #   "Beta's speed is 50 faster"      —— 漏了百分号；按 50% 算才有 V_B = 1.5 V_A，
 #                                      与老师板书 S = 54 完全吻合（按字面「快 50」无解）
 #   "When Alpha passes hrough"       —— 漏了 t
 20: dict(type="fill_blank",
    prompt=("During a space exploration mission, the interstellar spaceships Alpha and Beta depart "
            "from planet X at the same time, travel at a constant speed towards planet Y, and then "
            "return. Beta's speed is 50% faster than Alpha's. There is a mysterious barrier located "
            "6 light-years away from planet Y. Each time a spaceship passes through the barrier, "
            "its speed is halved. When Alpha passes through the barrier, it meets Beta head-on, who "
            "has already reached planet Y and immediately turned back. So, when Beta returns to "
            "planet X for the first time, how far away is Alpha from planet X in light-years?"),
    options=[]),
 21: dict(type="fill_blank",
    prompt=("For a five-digit number composed of non-repeating digits from 1 to 5, if its first "
            "digit isn't 1, we can perform a one-time permutation operation: if we denote first "
            "digit as k, then swap this digit k with the digit in the position k. For example, "
            "24513 can be transformed twice: 24513 -> 42513 -> 12543. How many such five-digit "
            "numbers can be transformed four times?"),
    options=[]),
 23: dict(type="fill_blank",
    prompt=("There are natural numbers 1, 2, 3, 4, 5, each appearing once. How many natural "
            "numbers can be formed by selecting some of these numbers that are divisible by 15?"),
    options=[]),
 24: dict(type="fill_blank",
    prompt=("Given the figure, E is a point on side BC of parallelogram ABCD. AE intersects BD at "
            "point F, and CF intersects DE at point G. The areas of triangles BEF, ECG, and AFG "
            "are 19, 45, and 48 respectively (i.e., the shaded areas in the figure). Find the "
            "area of parallelogram ABCD."),
    options=[]),
 25: dict(type="fill_blank",
    prompt=("888 students stand in a circle. If, in any consecutive group of 32 students, there "
            "are at most 9 males, what is the maximum number of male students possible?"),
    options=[]),
}

def load(n):
    p = f"/tmp/drill/solved/{SOLVED[n]}.json"
    if not os.path.exists(p):
        sys.exit(f"缺 {p}（第 {n} 题的推导），先补齐再装配")
    return json.load(io.open(p, encoding="utf-8"))

def main():
    # 知识点跟清点表同源，别在这儿另写一份
    import csv
    cen = {r["题号"]: r for r in csv.DictReader(
        io.open(os.path.join(DR, "decamp2026-census.csv"), encoding="utf-8")) if r["天"] == "D9"}
    items, notes = [], []
    for n in WRONG:
        d, q, c = load(n), Q[n], cen[str(n)]
        if not d.get("key_matched", True):
            notes.append(f"Q{n}: key_matched=false，看 concern")
        if q["type"] not in ("mcq", "fill_blank"):
            sys.exit(f'Q{n}: type={q["type"]!r}，后端只认 mcq / fill_blank，会被静默拒收')
        it = {
            "type": q["type"],
            "sourceRef": f"decamp2026d9-q{n:02d}",
            "topic": c["知识点"],
            "difficulty": 4,
            "marks": 4,
            "prompt": q["prompt"],
            "options": q["options"],
            "correctAnswer": str(d["key"]),
            "explanation": (d.get("board_method") or "").strip() + "  ⚠ " + (d.get("trap") or "").strip(),
            "image": f"decamp2026d9-q{n:02d}.png",
            "answerImage": f"decamp2026d9-q{n:02d}-ans.png",
            "source": "2026 DEC Camp Day 9",
        }
        items.append(it)
    out = {"_readme": (
        "2026 DEC Camp Day 9 错题 10 道（家长 2026-12-11 报名单：3,4,6,7,10,20,21,23,24,25）。"
        "题面图从空白卷裁（不带老师笔迹），答案图从解答卷裁，答案一律以老师板书为准，不复核。"
        "两份 PDF 每页题序一致，但解答卷第 3 页老师在左边题号栏里用【绿色】笔写算式，题号识别原本"
        "只数「这一行绿像素够不够 8 个」，把她的 25 行绿字当成了题号圆点：认出 31 个，第 7 题答案"
        "窗口只剩 16pt，裁出来是上一题的选项行，而且题号是按第几个圆点编的，从第一个假圆点起整本错 6 位。"
        "crop_questions.py 的 badge_rows 已改成认形状（12~34pt 实心圆盘 + 盘内有白字），两份都认回 25 题。"
        "两处人工处理：(1) Q6 老师写不下，把结论 Finally: T_B = 12+6 = 18 写在题号圆点【上方】"
        "（解答卷 p3 页顶），用新加的 --ans-top q6=3:4-74 接回答案图。"
        "(2) Q20 的收尾四行 B: 54-6-9=39 / A: 39x2/3=26 / 54-6-26 / =22 ly. 写在右边页边，"
        "位置已在 Q21 圆点之下，按题号硬顶装不进 Q20 的窗口。试过 --ans-force q20=435 放宽下界再 "
        "--ans-wipe 涂掉混进来的 Q21 印刷字，但老师的页边字从 x~392pt 起、Q21 的印刷字一直写到 "
        "x~495pt，两者 x 重叠，涂白只能留半截字母（ts first / digit as k / s can be 那种），"
        "所以退回圆点为界：Q20 答案图到 V_A':V_B'=2:3 为止（最终答案 22 就写在题末横线上，图里看得见），"
        "那四行收尾在紧邻的下一张图（Q21 答案图）顶部完整可见。"
        "卷面两处印错已在重敲的题面里按老师红笔补正读法：Q20 'Beta's speed is 50 faster' 漏了百分号"
        "（按 50% 算得 V_B=1.5V_A，与板书 S=54 吻合，按字面无解），'passes hrough' 漏了 t。"
        "裁图命令：python3 crop_questions.py --blank papers/decamp2026-d9-questions.pdf "
        "--sol papers/decamp2026-d9-solution.pdf --by-badge --pair-by-number "
        "--only 3,4,6,7,10,20,21,23,24,25 --prefix decamp2026d9 --outdir crops-d9 "
        "--images-dir ~/kidreminder/math-images --dpi 260 --ans-top q6=3:4-74"),
        "questions": items}
    p = os.path.join(DR, "import-decamp2026d9.json")
    io.open(p, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(f"  写了 {len(items)} 题 -> {p}")
    for it in items:
        print(f"    q{it['sourceRef'][-2:]} [{it['topic']:2s}] {it['type']:3s} 答 {it['correctAnswer']}")
    for t in notes:
        print("  ⚠ " + t)

if __name__ == "__main__":
    main()
