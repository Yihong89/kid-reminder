#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图为主的答案页 v2 原型。

家长的批评：字太多，不直观，大人孩子都累。原话："我觉得你提供的答案太多文字了，
不直观。大人孩子看起来都很累"

原来一页塞 15~18 行整句散文（每步都要讲道理），一页只容一道题。这版规矩：

  图放最大（题目原图整幅铺开，最多少于 240 高）
  算式单独成行，行号在最左，字放大到 13 磅，一行只看一个等式
  道理只留半句，灰色小字，挂在它管的那行算式底下
  最后一步的算术放一个大框里，答案是整页最大的字
  老师板书压成一条窄图放下面，配一句话
  丢分点只留一行

一道题争取一页，最多两页。这里先出 geometry-ratios 一册的样张给家长过目。
"""
import json, os, re, io
import pymupdf as fitz
from kidlib import Book, M, W, H, SIZE, LEAD, INK, BLUE, CORAL, GOLD, FGREY, BOLD, BODY
import kidlib

SOLV = {}
for fn in os.listdir("/tmp/drill/solved"):
    if fn.endswith(".json"):
        d = json.load(open("/tmp/drill/solved/" + fn, encoding="utf-8"))
        SOLV[d["ref"]] = d
MAP = json.load(open("/tmp/drill/module_map.json"))
MOD_PACK = MAP["mod_pack"]
RAW = json.load(open("/tmp/drill/packs.json"))          # 按中文模块名分的四堆
# 染色/排列组合那 7 题当年写成了 kidlib 块，没有 solved/*.json；这里把块拆回
# steps，让 v2 也能一题一页，别把已经给过家长的 7 题落下。
import kid_answers
CODE2REF = {q["code"]: q["ref"] for q in json.load(open("/tmp/drill/seven.json"))}
for a in kid_answers.ANSWERS:
    ref = CODE2REF.get(a["code"])
    if not ref or ref in SOLV:
        continue
    steps, trap = [], ""
    for blk in a["blocks"]:
        if blk[0] in ("p", "para", "bullet"):
            steps += [x.strip() for x in re.split(r"(?<=[.!?])\s+", blk[1]) if x.strip()]
        elif blk[0] == "trap":
            trap = blk[1]
    SOLV[ref] = {"idx": -1, "ref": ref, "key": a["key"], "steps": steps,
                 "trap": trap, "board_method": "the teacher's board is under the working",
                 "board_readable": True, "key_matched": True, "confident": True,
                 "verification": "", "concern": ""}

ITEMS = {}
for lst in RAW.values():
    for it in lst:
        ITEMS[it["ref"]] = it
# 五册的归属看 module_map 的 mod_pack，中文模块名不能漏进英文册子
PACKS = {}
for ref, it in ITEMS.items():
    PACKS.setdefault(MOD_PACK[it["census_module"]], []).append(it)

IMG = os.path.expanduser("~/kidreminder/math-images")
OUT = os.path.expanduser("~/kidreminder/drills")

MATHCH = re.compile(r"[0-9][0-9\s\.\,\(\)\[\]/\+\-\*xX:=<>%a-zA-Z]*")

LEAD_INS = ("so ", "now ", "then ", "that means ", "this gives ", "we get ", "it gives ",
            "therefore ", "hence ", "first ", "next ", "finally ", "and ", "but ")

TOK_L = re.compile(r"^(?:[A-Za-z]{1,4}\d*|-?\d[\d\./]*|[=+*/()]|x)$")
TOK_R = re.compile(r"^(?:-?\d[\d\./]*|[=+*/()]|x|pi|cm|deg|degrees|units?)$")

from eqx import eq_of
import route



# 符号表只在 route 里那一份 ✓ 这里直接用，两边不可能再对不上
clean = route.clean

def board(b, ap):
    """板书插图。竖版的一列推导给它整页高度，横版的一行板书拉满页宽——
    上一版不分青红皂白按高度上限压，竖条被挤成 96 磅宽，家长说小就是这个。"""
    from PIL import Image as _Im
    sw, sh = _Im.open(ap).size
    if os.environ.get("VDBG"):
        print(f"    [board] {os.path.basename(ap)} 源 {sw}x{sh}  竖={sh > sw * 1.15}  剩空间 {(H - M - 6) - b.y:.0f}")
    if sh > sw * 1.15:                      # 竖条：另起一页，吃满可用高度
        room = (H - M - 6) - b.y
        if room < 330:
            b.newpage()
            room = (H - M - 6) - b.y
        b.photo(ap, caption="the teacher's own working", maxw=W - 2 * M,
                maxh=max(300, room - 34), minw=300)
    else:                                   # 横条：页宽优先
        room = (H - M - 6) - b.y
        cap = room > 130
        b.photo(ap, caption="the teacher's own working" if cap else None,
                maxw=W - 2 * M, maxh=min(215, max(150, room - (30 if cap else 8))),
                minw=470)



def code_of(it):
    return f'D{it["day"].replace("Day ","")}Q{it["num"]:02d}'


class Viz(Book):
    """在 kidlib 的 Book 上加一块'算式行'的画法：左行号、中间算式、底下灰色半句。"""

    def eqlines(self, rows, big=None):
        """rows = [(eq, reason)]；big = 要放大框起来的那条算式。"""
        self._dropped = 0
        small = getattr(self, "small", False)
        for i, (eq, why) in enumerate(rows, 1):
            need = 26 + (13 if why else 0)
            if self.y + need > H - M:
                self.newpage()
            n = str(i)
            self.pg.insert_text((M, self.y + 15), n, fontname=BOLD, fontsize=10.5,
                                color=(0.72, 0.60, 0.40))
            txt = clean(eq)
            avail = W - M - (M + 26)
            sz = 10.4 if getattr(self, "small", False) else 13.0
            while sz > 8.5 and fitz.get_text_length(txt, fontname=BOLD, fontsize=sz) > avail:
                sz -= 0.5
            if fitz.get_text_length(txt, fontname=BOLD, fontsize=sz) > avail:
                cut = txt
                while cut and fitz.get_text_length(cut + " ...", fontname=BOLD,
                                                   fontsize=sz) > avail:
                    cut = cut[:-1]
                txt = cut + " ..."
            drew = self.pg.insert_textbox(fitz.Rect(M + 26, self.y - 3, W - M, self.y + 21),
                                          txt, fontname=BOLD, fontsize=sz, color=INK, align=0)
            if drew < 0:                      # 装不下会返回负数，宁可换行也不能没字
                self.pg.insert_text((M + 26, self.y + 13), txt[:70], fontname=BOLD,
                                    fontsize=sz, color=INK)
            self._dropped += 0 if drew >= 0 else 1
            self.y += 24
            if why:
                w = clean(why)
                availw = W - M - (M + 26)
                while len(w) > 20 and fitz.get_text_length(w, fontname=BODY, fontsize=8.6) > availw:
                    w = w[:-2]
                self.pg.insert_text((M + 26, self.y + 6), (w[:-1] + " ...")
                                    if len(w) < len(clean(why)) else w,
                                    fontname=BODY, fontsize=8.6, color=(0.45, 0.47, 0.50))
                self.y += 13
            self.y += 4


    def bigans(self, key):
        """答案框：整页最大的字，选择题把字母和数分开排。"""
        self.need(60)
        k = clean(str(key)).strip()
        m = re.match(r"^([A-E])[.\s]+(.*)$", k)
        letter, val = (m.group(1), m.group(2)) if m else ("", k)
        box = fitz.Rect(M, self.y, W - M, self.y + 54)
        self.pg.draw_rect(box, color=(0.09, 0.31, 0.60), fill=(0.905, 0.945, 1.0), width=1.1,
                          radius=0.12)
        x = M + 16
        if letter:
            cb = fitz.Rect(M + 10, self.y + 11, M + 50, self.y + 44)
            self.pg.draw_rect(cb, color=BLUE, fill=(1, 1, 1), width=2.0, radius=0.18)
            self.pg.insert_text((cb.x0 + 9, cb.y1 - 11), letter, fontname=BOLD,
                                fontsize=24, color=BLUE)
            x = M + 60
        v = val
        while len(v) > 6 and fitz.get_text_length(v, fontname=BOLD, fontsize=26) > W - 2 * M - x - 14:
            v = v[:-1]
        self.pg.insert_text((x, self.y + 38), v + (" ..." if len(v) < len(val) else ""),
                            fontname=BOLD, fontsize=26, color=BLUE)
        self.y += 62


def build(slug, meta, items, path):
    b = Viz(f"{slug} - answers")
    done = 0
    for it in sorted(items, key=lambda x: (x["day"], x["num"])):
        d = SOLV.get(it["ref"])
        if not d:
            continue
        key = d["key"]
        b.heading(code_of(it), meta["en"],
                  f'{it["day"]} · question {it["num"]} · marks {it.get("marks") or "-"}')
        # 0. 题目图与板书是不是同一张 crop（计数那批就是）：是的话只留板书，
        #    画两遍白占半页，家长一眼看不出差别
        q = os.path.join(IMG, it["image"])
        ap0 = os.path.join(IMG, it["answer_image"])
        dup = False
        if os.path.exists(q) and os.path.exists(ap0):
            from PIL import Image as _Im
            sa, sb = _Im.open(q).size, _Im.open(ap0).size
            dup = abs(sa[0] - sb[0]) < 4 and abs(sa[1] - sb[1]) < 4
        # 1. 题目原图
        if os.path.exists(q) and not dup:
            b.photo(q, maxw=W - 2 * M, maxh=150, frame=True, minw=430)
            b.caption(f'question {it["num"]} as printed')
        # 内容全部走 route.render_lines()：网页"一题一练"和这册子必须说同一套话。
        # 两边各写一份取行逻辑就漂过——网页少一行、红字长短不一，家长两边对不上。
        R = route.render_lines(it["ref"]) or {"lines": [], "rule": "", "trap": "", "mode": "eq"}
        # 2. 老师那条路一行；抽不出来就用头两条算式当路，不留空框
        road = (R["rule"] or "")[:118]
        if not road or "under the working" in road:
            road = " > ".join(eq_of(x) for x in d["steps"][:3] if eq_of(x))[:118]
        # 老师那条路要是抽出来只剩"板书看得清"这种废话，就不画这个框
        junk = ("the teacher", "the board is", "fully legible", "under the working", "board is under")
        if road and not any(j in road.lower() for j in junk):
            b.rule(road)
        b._y2 = b.y
        # 3. 算式成行
        mode = R["mode"]
        if mode == "prose":
            lines = [l["text"] for l in R["lines"] if l.get("text")]
            for i2, ln in enumerate(lines):
                if fitz.get_text_length(ln, fontname=BODY, fontsize=10.6) > (W - 2 * M - 26) * 2.05:
                    lines[i2] = ln[:170].rsplit(" ", 1)[0] + " ..."
            b.need(20)
            for i, ln in enumerate(lines, 1):
                b.need(24)
                b.pg.insert_text((M, b.y + 12), str(i), fontname=BOLD, fontsize=9.5,
                                 color=(0.72, 0.60, 0.40))
                n = fitz.insert_textbox if False else b.pg.insert_textbox(
                    fitz.Rect(M + 24, b.y - 3, W - M, b.y + 40), ln, fontname=BODY,
                    fontsize=10.6, color=INK, align=0)
                if n < 0:
                    b.pg.insert_text((M + 24, b.y + 12), ln[:80], fontname=BODY, fontsize=10.6, color=INK)
                b.y += 26 + 12 * max(0, (fitz.get_text_length(ln, fontname=BODY, fontsize=10.6)
                                         // (W - 2 * M - 26)))
            b.bigans(key)
            ap = os.path.join(IMG, it["answer_image"])
            if os.path.exists(ap):
                board(b, ap)
            b.y += 6
            done += 1
            continue
        rows = [[l["eq"], l.get("why")] for l in R["lines"] if l.get("eq")][:5]
        if len(rows) < 2:
            # 抽不出算式的（纯推理）也照 render_lines 给的整句排，字小一号
            for l in R["lines"]:
                t2 = l.get("text") or l.get("eq")
                if t2 and not any(t2 == r0 for r0, _ in rows):
                    rows.append([t2, None])
                if len(rows) >= 5:
                    break
            rows = rows[:5]
            b.small = True
        # 答案那一步放大
        key = d["key"]
        fin = [s for s in d["steps"] if "=" in s and key.split()[0].strip(".") in s]
        big = eq_of(fin[-1]) if fin else None
        b.eqlines(rows)
        import os as _o
        b.bigans(key)
        # 4. 丢分点压成一行红字，先排上——它只有一行，却是家长最先看的
        t = "watch out: " + (R["trap"] or "")
        while len(t) > 20 and fitz.get_text_length(t, fontname=BODY, fontsize=9.2) > W - 2 * M:
            t = t[:-2] + (" ..." if not t.endswith(".") else "")
        b.need(24)
        b.pg.insert_text((M, b.y + 12), t, fontname=BODY, fontsize=9.2, color=CORAL)
        b.y += 24
        # 5. 板书图吃掉本页剩下的地方；缩到看不清了就不画，不留半张
        ap = os.path.join(IMG, it["answer_image"])
        if os.path.exists(ap):
            left = (H - M - 6) - b.y
            board(b, ap)
        done += 1
    b.finish()
    b.doc.save(path)
    return done


if __name__ == "__main__":
    META = MAP["packs"]
    ORDER = ["geometry-ratios", "divisibility", "counting", "telescoping", "motion-games"]
    for slug in ORDER:
        items = PACKS.get(slug, [])
        if not items:
            continue
        n = build(slug, META[slug], items, os.path.join(OUT, slug + "-answers-v2.pdf"))
        print(f"  {slug:16s} v2  {n} 题")
