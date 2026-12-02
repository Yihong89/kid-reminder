#!/usr/bin/env python3
"""
奥数错题裁图：把扫描版奥数卷里的每一道题单独裁成图片。

为什么不 OCR：这些卷子只有照片（没有文字层），分数的排布、几何图形、选项的
A./B./C. 认下来错得多；直接裁图，孩子看到的和卷面一模一样。答案图用同一块
坐标从 Solution 那份裁出来，老师的红笔过程原样保留。

题块怎么分：题目之间有很大的空白（≥40pt 的整行空白），按空白行切块最稳；
左侧那种绿色实心圆（题号）只拿来交叉核对块数对不对，不当切分依据。
题号本身靠 --first-number 顺推 —— 裁出来的图自带题号圆点，人工一看就能验。

用法：
  # 第一步：报告每页切出几块、绿色题号几个（先看数对不对）
  python3 crop_questions.py --blank blank.pdf --probe

  # 第二步：确认卷子第一题是第几题后正式裁
  python3 crop_questions.py --blank blank.pdf --sol sol.pdf \
      --first-number 3 --only 5,7,9,11,16,17,19,20,21,23 \
      --prefix decamp2026d1 --outdir crops --images-dir ~/kidreminder/math-images
"""
import argparse, json, os, sys

import numpy as np
import pymupdf


def render(page, dpi, rect=None):
    pm = page.get_pixmap(dpi=dpi, clip=rect) if rect else page.get_pixmap(dpi=dpi)
    a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width, pm.n)
    return pm, a[:, :, :3].astype(np.int16)


def badge_rows(page, dpi=150):
    """左侧页边的绿色题号圆点 -> 自上而下的 y（PDF 点）。只用于核对块数。"""
    pm, a = render(page, dpi, pymupdf.Rect(0, 0, 110, page.rect.height))
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    mask = (g > 110) & (g > r + 8) & (g > b + 30)
    rows = np.flatnonzero(mask.sum(axis=1) >= 8)
    scale = page.rect.height / pm.height
    out, cur = [], []
    for y in rows:
        if cur and y - cur[-1] > 10:
            out.append(cur); cur = []
        cur.append(y)
    if cur:
        out.append(cur)
    return [round(float(g[0]) * scale, 1) for g in out]


def badge_box(page, dpi=150):
    """左边那栏绿色题号圆点的 x 范围（PDF 点），整份卷子版式一致，取第一页就行。

    老师在每题题号**左边**那一栏里手写正确选项的字母（Day 2 的 Q9 是个大红「D」）。
    知道这个栏的右边界，才能在搜「本题最后一行手写」时把下一题那个字母剔掉。
    """
    clip = pymupdf.Rect(0, 0, 230, page.rect.height)
    pm, a = render(page, dpi, clip)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    mask = (g > 110) & (g > r + 8) & (g > b + 30)
    # 用的是裁出来那条窄片的宽度，不是整页宽 —— 用整页宽会把每块绿的尺寸放大
    # 两倍多，题号圆点就落不进下面 12~34pt 那个筛里了
    sx = clip.width / pm.width
    # 页眉那个 logo 也是绿的（最右能到 200pt 开外），不能简单取绿色像素的最右列。
    # 题号圆点是固定在页边的一小坨：按行分段之后，只留宽度在 12~34pt 的连续段，
    # 那是圆点的尺寸；logo 的绿块宽窄不一，多数会被这条筛掉。
    runs = []
    for y0, y1 in _row_bands(mask):
        cols = np.flatnonzero(mask[y0:y1 + 1].sum(axis=0) >= 2)
        if not len(cols):
            continue
        for seg in _contig(cols):
            w = (seg[-1] - seg[0] + 1) * sx
            if 12 <= w <= 34:
                runs.append((seg[0], seg[-1]))
    if not runs:
        return None
    x0 = min(a_ for a_, _ in runs); x1 = max(b_ for _, b_ in runs)
    return (round(float(x0) * sx, 1), round(float(x1) * sx, 1))


def _row_bands(mask, min_px=8, gap=10):
    """绿色像素成段的行号区间（和 badge_rows 同一套分段）。"""
    rows = np.flatnonzero(mask.sum(axis=1) >= min_px)
    out, cur = [], []
    for y in rows:
        if cur and y - cur[-1] > gap:
            out.append((cur[0], cur[-1])); cur = []
        cur.append(y)
    if cur:
        out.append((cur[0], cur[-1]))
    return out


def _contig(idx):
    """把有序的像素下标切成连续段。"""
    seg, out = [], []
    for v in idx:
        if seg and v - seg[-1] > 2:
            out.append(seg); seg = []
        seg.append(v)
    if seg:
        out.append(seg)
    return out


def hand_rows(doc, sol_doc, pno, dpi=110):
    """逐行算「老师多写出来的彩色墨」有多少。

    老师的笔是蓝/红/紫，印刷体是黑的 —— 同一行里两份 PDF 的彩色像素相减，
    正的就是手写的，噪声（扫描件抖动、绿色题号圆点的抗锯齿）都落在 ±8 以内。
    有了这条曲线，答案裁图的下界就能卡在「最后一行手写」上，而不是靠一个
    固定的尾巴往下多带几十 pt（那样会把下一题的印刷题干也框进来，家长
    2026-12-01 指出：别的题目答案混进来了）。
    返回 (逐行手写像素数, 逐像素手写掩码, 每像素对应的 pt 数)。掩码留着
    answer_bottom 挖题号栏用。
    """
    def colour(d):
        pm = d[pno].get_pixmap(dpi=dpi)
        a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width, pm.n)[:, :, :3].astype(np.int16)
        mx, mn = a.max(axis=2), a.min(axis=2)
        return ((mx - mn) > 45), pm.height
    sd, _ = colour(sol_doc)
    bd, h1 = colour(doc)
    # 两份 PDF 各自栅格化出来的宽度会差一个像素（同一页 910 / 909），按小的裁
    nr = min(sd.shape[0], bd.shape[0]); nc = min(sd.shape[1], bd.shape[1])
    hand = sd[:nr, :nc] & ~bd[:nr, :nc]          # 逐像素：解答版有、学生版没有的彩色
    return hand.sum(axis=1), hand, doc[pno].rect.height / h1


def answer_bottom(hand, scale, y_top, hard_cap, pad_pt=8, margin=10,
                  gutter=None, next_badge=None, dy=None):
    """答案裁图的下界 = 搜索窗里最后一行手写墨。

    窗口是 [本题题号, 下一题题号 + --ans-allow]，所以「最后一行」天然不会跑到
    下一题的解答里去；绿色题号圆点两份 PDF 都有，相减就抵消了，不会被当成手写。
    不要在这里加「遇到空白就收手」：老师常常把整段解答写在题干下面很远的空白处
    （Q17 的 5×5 表格、Q23 的竖式都是），中间隔着大段印刷题干，一收手就把
    最终答案切没了。

    越过下一题题号之后要换个判据：老师把每题的正确选项字母写在**它题号圆点左边**
    那一栏里（Day 2 的 Q9 是个大红「D」，量出来占 x 35~71pt、y 268~291pt，比圆点
    低半行），整栏求和会把这个字母当成上一题的最后一行，于是上一题的答案图把下一题
    的答案吞进去 —— 家长说的「把别的题目答案也混进去了」正是这一种。
    所以从下一题题号往上 dy 起，把 x < gutter 的列挖掉再数（那一行往下就是下一题的
    地盘，左栏的字天然不归本题）；正文里的解答照旧全算，因为老师正文也常从 x≈70pt
    起笔，不能整列砍掉，只能挖到圆点右边界为止。
    """
    rows, mask = (hand[0], hand[1]) if isinstance(hand, tuple) else (hand, None)
    top = int(y_top / scale)
    cap = min(int(hard_cap / scale), len(rows) - 1)
    if mask is not None and gutter is not None and next_badge is not None and dy is not None:
        r0 = max(0, int((next_badge - dy) / scale))
        c1 = int(gutter / scale)
        rows = rows.copy()
        rows[r0:] = mask[r0:, c1:].sum(axis=1)     # 这一段只认题号栏右边的墨
    last = None
    for r in range(top, cap + 1):
        if rows[r] > margin:
            last = r
    if last is None:
        return None
    return min((last + 1) * scale + pad_pt, hard_cap)


def split_blocks(page, dpi=110, gap_pt=40):
    """按整行空白切题块，返回 [(y0, y1)]（PDF 点）。"""
    pm, a = render(page, dpi)
    ink = (a.sum(axis=2) < 660)[:, 40:]            # 左边 40pt 不要，页码/装订那边不算
    rows = ink.sum(axis=1)
    blank = rows <= 1
    scale = page.rect.height / pm.height
    gap = max(2, int(round(gap_pt / scale)))
    blocks, start = [], None
    run = 0
    for i, is_blank in enumerate(blank):
        if is_blank:
            run += 1
            if run >= gap and start is not None:
                blocks.append((start * scale, (i - run + 1) * scale))
                start = None
        else:
            if start is None:
                start = i
            run = 0
    if start is not None:
        blocks.append((start * scale, len(blank) * scale))
    return [(round(float(y0), 1), round(float(y1), 1)) for y0, y1 in blocks]


def trim_save(page, rect, dpi, out):
    """按 rect 渲染后把四周空白剪掉，只留内容（留 pad 的点边距）。"""
    pm, a = render(page, dpi, rect)
    ink = a.sum(axis=2) < 660
    cols = np.flatnonzero(ink.any(axis=0)); rows = np.flatnonzero(ink.any(axis=1))
    if not len(cols) or not len(rows):
        return None
    sx, sy = rect.width / pm.width, rect.height / pm.height
    # pad 只在 rect 里面留，绝不长出 rect 外 —— 长出去就会把上一题写在页边空白里的
    # 解答又拽回来（Q16 顶上那行 "x = 0.6 ∴ 40% off" 其实是 Q15 的答案）。
    pad = 10
    box = pymupdf.Rect(
        max(rect.x0 + float(cols[0]) * sx - pad, rect.x0),
        max(rect.y0 + float(rows[0]) * sy - pad, rect.y0),
        min(rect.x0 + float(cols[-1]) * sx + pad, rect.x1),
        min(rect.y0 + float(rows[-1]) * sy + pad, rect.y1),
    )
    pm = page.get_pixmap(dpi=dpi, clip=box)
    pm.save(out)
    return {"file": os.path.basename(out), "w": pm.width, "h": pm.height}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blank", required=True, help="没答案的卷子 PDF")
    ap.add_argument("--sol", help="答案卷 PDF（同一套排版，用来裁答案图）")
    ap.add_argument("--first-number", type=int, default=1, help="卷子第一题的题号")
    ap.add_argument("--only", help="只裁这些题号（默认全裁），如 5,7,9")
    ap.add_argument("--prefix", default="math")
    ap.add_argument("--outdir", default="crops")
    ap.add_argument("--images-dir", help="裁好的图另外拷一份到服务器读图的目录")
    ap.add_argument("--dpi", type=int, default=200)
    ap.add_argument("--gap", type=float, default=40, help="多大的整行空白算题块分界（pt）")
    ap.add_argument("--ans-allow", dest="ans_allow", type=float, default=30,
                    help="答案裁图最多越过下一题题号多少 pt（默认 30，约两行）。"
                         "为什么是两行：老师把最终答案挤在下一题题号那一行上是常态"
                         "（Q23 的 =2602 就是），得留位置；但下一题自己的解答一律写在"
                         "它题干下面 60pt 开外，越过题号 30pt 绝对够不着，所以这道"
                         "闸能保证裁图里不会出现别的题的【答案】—— 家长 2026-12-01 "
                         "要求的就是这个。真被切掉的解答用 --ans-force 单独放宽。")
    ap.add_argument("--badge-dy", dest="badge_dy", type=float, default=16,
                    help="下一题题号上下多少 pt 内要挖掉题号栏（默认 16，约一行字高）")
    ap.add_argument("--hand-margin", dest="hand_margin", type=int, default=10,
                    help="一行里「彩色墨比空白卷多多少个像素」才算老师的手写（默认 10）")
    ap.add_argument("--ans-force", dest="ans_force", default="",
                    help="手工指定某题答案裁图的下界（PDF 点），如 q17=520,q23=415；"
                         "自动切得不满意时用这个，重跑不会丢")
    ap.add_argument("--probe", action="store_true", help="只报告切块情况，不裁图")
    args = ap.parse_args()

    doc = pymupdf.open(args.blank)
    sol = pymupdf.open(args.sol) if args.sol else None
    if sol and sol.page_count != doc.page_count:
        sys.exit(f"两份 PDF 页数不一样（{doc.page_count} vs {sol.page_count}），没法按同一坐标裁答案图")

    blocks = []
    for pno in range(doc.page_count):
        page = doc[pno]
        bl = split_blocks(page, gap_pt=args.gap)
        badges = badge_rows(page)
        flag = "" if len(bl) == len(badges) else "   ⚠ 题块数和题号数不一致，人工看一眼"
        print(f"  p{pno+1}: 切出 {len(bl)} 块 / 绿色题号 {len(badges)} 个{flag}")
        for i, (y0, y1) in enumerate(bl):
            # 块的上沿常常包含页眉（还有上一题写到空白处的解答）。落在本块里的
            # 第一个绿色题号才是这道题真正的开头，从它上面 10pt 开始裁。
            # 下界取下一道题的题号圆点：往上 6pt 不带出下一题，答案图反过来多带
            # --ans-tail —— 老师常把最后一行（Q23 的 "=2602"）压到下一题题号那一行
            # 上，按题号切就把最终答案切掉了；答案图多露一点下一题的开头没关系，
            # 少一个最终答案才是真问题。
            own = [b for b in badges if y0 - 4 <= b <= y1]
            badge = own[0] if own else y0
            after = [b for b in badges if b > badge + 30]
            # 上沿卡在绿色圆点顶边再往下 1pt：圆点往下长，往下 1pt 一点都看不出来，
            # 但上一题那行的下伸部分（g/p/y 的尾巴、老师写在空白里的解答）就被
            # 切干净了 —— 留 -1pt 时 Q16 开头还挂着上一题 "40% off" 的一点紫边。
            blocks.append({"page": pno + 1, "y_top": badge + 1,
                           "y_end": after[0] - 6 if after else page.rect.height - 4,
                           "y_ans_cap": (after[0] + args.ans_allow) if after else page.rect.height - 4,
                           "next_badge": after[0] if after else None,
                           "badge": badge})
    print(f"共 {len(blocks)} 块，题号 {args.first_number}..{args.first_number + len(blocks) - 1}，{doc.page_count} 页")
    if args.probe:
        return

    only = {int(x) for x in args.only.split(",")} if args.only else None
    # 手工指定的下界（"q17=520,q23=415"），自动切得不满意时用它，重跑不丢
    forced = {}
    for part in (args.ans_force or "").split(","):
        part = part.strip()
        if part:
            k, v = part.split("=")
            forced[int(k.strip().lstrip("qQ"))] = float(v)
    hand_cache = {}
    gutter = badge_box(doc[0])
    gutter = round(gutter[1] + 6, 1) if gutter else None      # 圆点右边界再让 6pt
    print(f"题号栏 x < {gutter}pt：越过下一题题号时，这一栏里的手写字母不算本题答案")
    os.makedirs(args.outdir, exist_ok=True)
    if args.images_dir:
        os.makedirs(args.images_dir, exist_ok=True)
    out = []
    for num, blk in zip(range(args.first_number, args.first_number + len(blocks)), blocks):
        if only and num not in only:
            continue
        page = doc[blk["page"] - 1]
        # 答案裁图的下界：卡在「最后一行手写」上。搜到下一题题号 + --ans-allow
        # 为止（只给压在题号那一行上的最终答案留位置），连续小空白就收手；
        # 整块里没有手写（只写了个选项字母）时退回题目块本身的墨底。
        if sol and blk["page"] - 1 not in hand_cache:
            hand_cache[blk["page"] - 1] = hand_rows(doc, sol, blk["page"] - 1, dpi=110)
        if sol:
            bottom = answer_bottom(hand_cache[blk["page"] - 1][0:2], hand_cache[blk["page"] - 1][2],
                                   blk["y_top"], blk["y_ans_cap"], margin=args.hand_margin,
                                   gutter=gutter, next_badge=blk["next_badge"], dy=args.badge_dy)
        else:
            bottom = None
        if num in forced:
            # 手工指定的值【突破】自动窗口硬顶，这才是它存在的意义：那个上界本来就是
            # 猜的（下一题题号 + 两行），老师的解答写到更下面时只能人工放行。
            # 早先这里写的是 min(…, y_ans_cap)，结果 --ans-force q17=430 被默默夹回
            # 硬顶，改了参数裁图却没变 —— 参数被吃掉这件事本身没有任何提示。
            page_bottom = doc[blk["page"] - 1].rect.height - 4
            bottom = min(forced[num], page_bottom)
            extra = f"（自动硬顶 {blk['y_ans_cap']:.0f}pt，已放行）" if forced[num] > blk["y_ans_cap"] else ""
            print(f"  q{num} 答案下界用手工指定的 {bottom:.0f}pt{extra}")
        elif bottom is not None and bottom >= blk["y_ans_cap"] - 0.5:
            # 手写一直写到窗口硬顶 = 下面很可能还有，只是被闸住了。不吭声的话最终
            # 答案被切掉也看不出来，所以这里一定喊一句。
            print(f"  ⚠ q{num} 手写一直写到窗口硬顶 {blk['y_ans_cap']:.0f}pt，"
                  f"答案可能被切 —— 看过图后用 --ans-force q{num}=<pt> 放宽")
        blk["y_end_ans"] = bottom if bottom is not None else blk["y_end"]
        # x 从 52 起：把左侧的题号圆点带进图里，孩子知道自己在做第几题。
        rect = pymupdf.Rect(52, blk["y_top"], page.rect.width - 4, blk["y_end"])
        q = trim_save(page, rect, args.dpi, os.path.join(args.outdir, f"{args.prefix}-q{num:02d}.png"))
        if not q:
            print(f"  Q{num}: 空白，跳过"); continue
        rec = {"number": num, "page": blk["page"], "image": q["file"], "px": [q["w"], q["h"]]}
        if sol:
            spage = sol[blk["page"] - 1]
            srect = pymupdf.Rect(2, blk["y_top"], spage.rect.width - 2, blk["y_end_ans"])
            a = trim_save(spage, srect, args.dpi, os.path.join(args.outdir, f"{args.prefix}-q{num:02d}-ans.png"))
            if a:
                rec["answer_image"] = a["file"]; rec["answer_px"] = [a["w"], a["h"]]
        out.append(rec)
        for key in ("image", "answer_image"):
            if args.images_dir and rec.get(key):
                src = os.path.join(args.outdir, rec[key])
                dst = os.path.join(args.images_dir, rec[key])
                if os.path.abspath(src) != os.path.abspath(dst):
                    open(dst, "wb").write(open(src, "rb").read())
        print(f"  Q{num:2d} p{blk['page']:2d}  {rec['image']} {rec['px']}"
              + (f"  答案 {rec['answer_image']} {rec['answer_px']}" if rec.get("answer_image") else ""))

    man = os.path.join(args.outdir, f"{args.prefix}-manifest.json")
    old = json.load(open(man)).get("questions", {}) if os.path.exists(man) else {}
    old.update({str(r["number"]): r for r in out})
    json.dump({"prefix": args.prefix, "blank_pdf": os.path.basename(args.blank),
               "sol_pdf": os.path.basename(args.sol) if args.sol else None,
               "first_number": args.first_number, "questions": old},
              open(man, "w"), ensure_ascii=False, indent=2)
    print(f"\n裁好 {len(out)} 道题 -> {args.outdir}/   清单 {os.path.basename(man)}")
    if args.images_dir:
        print(f"图已拷到 {args.images_dir}（app 里 /math-images/… 直接能取）")


if __name__ == "__main__":
    main()
