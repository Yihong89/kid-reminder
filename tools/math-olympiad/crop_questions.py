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
from PIL import Image          # 跨页拼接要贴图，pymupdf 自己不会拼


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
    ptx = 110.0 / pm.width            # 横向每像素等于多少 PDF 点（裁的就是 0~110pt 这条）
    bands, cur = [], []
    for y in rows:
        if cur and y - cur[-1] > 10:
            bands.append(cur); cur = []
        cur.append(y)
    if cur:
        bands.append(cur)
    # 绿像素成了行，不等于那是题号。Day 9 解答卷上老师用【绿色】笔在左边题号栏里
    # 写算式（"Total = 2u"、"x = 15"、线段图上的 "Amy x u"），一行绿墨十几像素宽，
    # 照样过上面那道闸：25 题的卷子认出 31 个"题号"，第 7 题的答案窗口只剩 16pt，
    # 裁出来的"答案图"其实是上一题的选项行，而且从假圆点之后整本按序号错 6 位。
    # 题号圆点是印上去的实心圆盘：宽高都是 12~34pt、盘内几乎全绿（圆盘填充率≈0.78）、
    # 里面嵌着白色数字。手写笔画填不满一个盘，也没有白字，两条一起就分得开。
    keep = []
    for grp in bands:
        y0, y1 = grp[0], grp[-1]
        best, best_y = 0.0, y0
        for h in (24, 30, 36, 44):                  # 候选圆盘高度（像素）
            if y1 - y0 + 1 < h:
                h = y1 - y0 + 1                     # 带比盘还窄（圆点被切成两段）时按带的宽来试
            if h < 8:
                continue
            for yy in range(y0, y1 - h + 2):
                win = mask[yy:yy + h]
                cols = np.flatnonzero(win.any(axis=0))
                if cols.size == 0:
                    continue
                wpt = (cols[-1] - cols[0] + 1) * ptx
                hpt = h * scale
                if not (12 <= wpt <= 34 and 12 <= hpt <= 34):
                    continue
                fill = float(win[:, cols[0]:cols[-1] + 1].mean())
                if fill < 0.60:
                    continue
                sub = a[yy:yy + h, cols[0]:cols[-1] + 1]
                white = float(((sub[:, :, 0] > 190) & (sub[:, :, 1] > 190) &
                               (sub[:, :, 2] > 190)).mean())
                if white < 0.05:
                    continue
                if fill > best:
                    best, best_y = fill, yy
        if best:
            keep.append(round(float(best_y) * scale, 1))
    return keep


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


def hand_rows_alone(sol_doc, pno, dpi=110):
    """空白卷和解答卷【排版不同】时的逐行手写检测：只能看解答卷自己。

    hand_rows 靠「解答有、学生版没有」相减，两份版面一样才成立。Day 6 的空白卷排得松
    （10 页），解答卷排得紧（7 页），同一页上两本印的根本不是同一批题，相减等于乱减。
    这里改成按颜色认：老师的笔是红/蓝/紫/洋红，印刷体是黑的，两个要排掉的彩色是
    绿色题号圆点（g>r+8 且 g>b+30）和淡蓝分区条（≈212,235,254）—— 排完剩下的彩色
    基本都是手写。返回和 hand_rows 一样的三元组，answer_bottom 不用改。
    """
    pm = sol_doc[pno].get_pixmap(dpi=dpi)
    a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width, pm.n)[:, :, :3].astype(np.int16)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    mx, mn = a.max(axis=2), a.min(axis=2)
    coloured = (mx - mn) > 45
    green = (g > 110) & (g > r + 8) & (g > b + 30)          # 题号圆点（两份都有）
    banner = (r > 185) & (g > 210) & (b > 230)              # 淡蓝分区条
    hand = coloured & ~green & ~banner
    return hand.sum(axis=1), hand, sol_doc[pno].rect.height / pm.height


def answer_bottom(hand, scale, y_top, hard_cap, pad_pt=8, margin=10,
                  gutter=None, next_badge=None, dy=None):
    """答案裁图的下界 = 搜索窗里最后一行手写墨。

    窗口是 [本题题号, 下一题题号 + --ans-allow]；绿色题号圆点两份 PDF 都有，相减就
    抵消了，不会被当成手写。不要在这里加「遇到空白就收手」：老师常常把整段解答写在
    题干下面很远的空白处（Q17 的 5×5 表格、Q23 的竖式都是），中间隔着大段印刷题干，
    一收手就把最终答案切没了。

    --ans-allow 的默认值现在是 0（曾经放行 30pt）：Day 4 量出来「下一题的解答在题干
    下面 60pt 开外」这个假设是错的 —— 填空题的答案就写在**它自己题号那一行的横线上**
    （Q22 圆点 657.6pt，答案 495 写在 658.1pt），所以放行 30pt 会把下一题的最终答案
    整颗吸进上一题的图里（Q21 的图里冒出 495、Q5 的图里冒出 Q6 的红 D）。改成不越过
    圆点之后：漏答案这件事变成「宁可切、切了就喊」—— 手写顶到窗口硬顶一定打印 ⚠，
    再用 --ans-force 单独放宽（Day 4 的 q9 表尾、q24 的 ⑱ 合计就是这么救回来的）。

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


def tail_top(page, next_badge, logo_bottom=56.0, xskip=240.0):
    """跨页下来的正文从哪一行开始（页眉那个 logo 要跳过）。

    Day 3 是一路流水排版的：每页开头都是上一页最后一题的尾巴（选项、图形、半行题干），
    题号圆点之间根本没有整页级的空白可切。所以续页的起点只能取「logo 之下第一行有墨」。

    logo 只占左上角一块（x<240pt、y<56pt），所以右边那半页不管多高都算正文：
    Day 5 的 Q24 跨到第 7 页，老师把 「circle: … = 49」 整块写在页顶右边的空白处
    （y 12~73pt），而空白卷在那儿一个像素都没有 —— 只按「logo 之下」就把它当页眉
    跳掉了，答案图上根本没有 49。所以这里右边放宽到页顶，左边仍要等 logo 之下。
    """
    pm, a = render(page, 110, pymupdf.Rect(0, 0, page.rect.width, next_badge))
    # 比例尺必须按 clip 那一段的高度算：带 clip 渲染时 pm.height 只对应 0~next_badge
    # 这一段，拿整页高（842）去除会把 y 放大近 5 倍 —— 于是续段的起点被推到
    # 页顶内容下面，老师写在页顶的那块直接丢掉（Day 5 Q24 的「circle: … = 49」就是这样
    # 没进答案图的，而这张卷子的跨页题从 Day 1 起就一直受影响）。
    sc = next_badge / pm.height
    mean = a.mean(axis=2)
    ink = (mean < 200).sum(axis=1)
    xs = max(1, min(pm.width - 1, int(xskip / page.rect.width * pm.width)))
    ink_right = (mean[:, xs:] < 200).sum(axis=1)
    for r in range(pm.height):
        if (r * sc > logo_bottom and ink[r] > 2) or ink_right[r] > 2:
            return round(max(0.0, r * sc - 4), 1)
    return logo_bottom


def badge_spans(doc, first_number=1, ans_allow=0.0, sol=None):
    """按绿色题号圆点切题；一道题跨页时把两段接在一起。

    为什么不能只靠空白切：Day 3 题与题之间只空 38.6pt，比默认闸（40pt）小，而题内部的
    插图、公式上下反倒能空到 34pt 以上 —— 拿一个阈值去卡，25 题的卷子 7 页没有一页能
    对齐（gap=34 切出 33 块，gap=40 只切出 8 块）。题号圆点是印在每题开头的，25 个圆点
    就是 25 道题，比空白可靠得多，所以这里直接拿圆点当块边界。
    返回 [{number, page, y_top, segs:[(页码, y0, y1)], next_badge, ans_windows, badge}]，
    segs 按顺序拼成一道题的完整图（跨页的两段之间会画一条分隔线，让小孩看得出是接起来的）。
    """
    per = {i: badge_rows(doc[i]) for i in range(doc.page_count)}
    flat = [(i, y) for i in sorted(per) for y in per[i]]
    if not flat:
        return []
    out = []
    for k, (p, y) in enumerate(flat):
        nxt = flat[k + 1] if k + 1 < len(flat) else None
        bottom = doc[p].rect.height - 4
        segs, wins = [], []
        if nxt and nxt[0] == p:                     # 同页有下一题：本题到此为止
            segs.append((p, y + 1, nxt[1] - 6))
            wins.append((p, y + 1, min(nxt[1] + ans_allow, bottom), nxt[1]))
            nb = nxt[1]
        else:                                        # 本题一直到页底
            segs.append((p, y + 1, bottom))
            if nxt:                                  # 跨页：续页页顶到下一题号是本题的尾巴
                t = tail_top(doc[nxt[0]], nxt[1])
                segs.append((nxt[0], t, nxt[1] - 6))
                nb = nxt[1]
                cap2 = min(nxt[1] + ans_allow, doc[nxt[0]].rect.height - 4)
                # 答案窗口的起点可以更早：解答卷上有老师的手写而空白卷是空的地方，
                # 题面图不需要（空白卷在那儿本来没东西），答案图必须包进来。
                t_ans = t
                if sol is not None and nxt[0] < sol.page_count:
                    ts = tail_top(sol[nxt[0]], nxt[1])
                    if ts < t:
                        print(f"  续页 p{nxt[0] + 1} 答案起点按解答卷提前 {t:.1f}→{ts:.1f}pt"
                              f"（老师写在页顶空白处，空白卷在那儿没墨）")
                        t_ans = ts
                wins = [(p, y + 1, bottom, None), (nxt[0], t_ans, cap2, nb)]
            else:                                    # 全卷最后一题
                nb = None
                wins = [(p, y + 1, bottom, None)]
        out.append({"number": first_number + k, "page": p + 1, "y_top": y + 1,
                    "segs": segs, "next_badge": nb, "ans_windows": wins, "badge": y,
                    "spans_pages": len(segs) > 1})
    return out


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


def banner_info(pdf, pno, dpi=110):
    """找出印在题与题之间的淡蓝分区条（「Short-Answer Questions」那种）。

    Q10 是选择题的最后一题，它和 Q11 之间印着这条分区条，正好落在按下一题题号算出来的
    下界之内，于是题面和答案两张图底下都挂着一条「Short-Answer Questions」，小孩看着
    以为少了一题。它的颜色是淡蓝底 RGB≈(212,235,254) 加蓝字，跟绿色题号圆点、跟老师的
    红/紫/深蓝笔都不撞，可以安全认出来。返回 (淡蓝条 y 区间列表, 每行多少 pt, 渲染图)。
    """
    page = pdf[pno]
    pm, a = render(page, dpi)
    r = a[:, :, 0].astype(int); b = a[:, :, 2].astype(int)
    blue = (b > r + 12) & (b > 200) & (r > 150)
    cnt = blue.sum(axis=1)
    sc = page.rect.height / pm.height          # 每像素多少 pt
    bands, s = [], None
    for i in range(pm.height):
        if cnt[i] > 60 and s is None:
            s = i
        if cnt[i] <= 60 and s is not None:
            if (i - s) * sc > 4:
                bands.append((round(s * sc, 1), round((i + 1) * sc, 1)))
            s = None
    return bands, sc, a


def band_has_pen(a, sc, y0, y1):
    """淡蓝条上老师压着笔没有 —— 压着就不能当版面噪声裁掉。

    老师的笔是红/紫（红分量明显高于蓝）或者很暗；分区条自己是淡蓝底加蓝字，红比蓝低。
    """
    sub = a[int(y0 / sc):int(y1 / sc)].astype(int)
    if not sub.size:
        return True                            # 取不到就当作有笔，宁可留着
    return bool(((sub[:, :, 0] - sub[:, :, 2] > 25) | (sub.max(axis=2) < 90)).any())


def wipe_white(im, box, dpi, rects):
    """把渲染出来的图上、页面坐标落在 rects=[(y0,y1,x0,x1)] 里的方块涂白。"""
    k = dpi / 72.0
    for (y0, y1, x0, x1) in rects:
        a0 = max(0, int((y0 - box.y0) * k)); a1 = min(im.height, int((y1 - box.y0) * k) + 1)
        b0 = max(0, int((x0 - box.x0) * k)); b1 = min(im.width, int((x1 - box.x0) * k) + 1)
        if a1 > a0 and b1 > b0:
            im.paste((255, 255, 255), (b0, a0, b1, a1))
    return im


def trim_save(page, rect, dpi, out, drop_bands=(), wipe=()):
    """按 rect 渲染后把四周空白剪掉，只留内容（留 pad 的点边距）。

    drop_bands 是【整页坐标】下的淡蓝分区条 y 区间，算上下边界时把它们当成空白：
    印刷的版面装饰不该进孩子的题卡，但条上真有老师的笔时调用处不会传进来。
    wipe 见 wipe_white；页面坐标，只在渲染出来的范围内生效。
    """
    pm, a = render(page, dpi, rect)
    ink = a.sum(axis=2) < 660
    if drop_bands:
        sy = rect.height / pm.height
        for (y0, y1) in drop_bands:
            if y1 <= rect.y0 or y0 >= rect.y1:
                continue
            i0 = max(0, int((y0 - rect.y0) / sy)); i1 = min(pm.height, int((y1 - rect.y0) / sy) + 1)
            ink[i0:i1] = False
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
    im = wipe_white(Image.frombytes("RGB", [pm.width, pm.height], pm.samples), box, dpi, wipe)
    im.save(out, optimize=True)
    return {"file": os.path.basename(out), "w": im.width, "h": im.height}


def bands_for_page(pdf, pno, cache, check_pen):
    """这一页该从裁图上下边界里排除的淡蓝分区条。

    check_pen=True 留给答案图：条上压着老师笔的那几条要留着，宁可让题卡里多一条蓝带，
    也不能把写在上面的算式裁掉。
    """
    if pno not in cache:
        cache[pno] = banner_info(pdf, pno)
    bands, sc, a = cache[pno]
    if not check_pen:
        return list(bands)
    return [bd for bd in bands if not band_has_pen(a, sc, bd[0], bd[1])]


def stitch_save(pdf, segs, x0, dpi, out, pad=10, band_map=None, wipe=()):
    """一道题跨了几页时，把每页那几段分别渲染、裁掉四周空白，再竖着拼成一张。

    列方向取各段的【公共】范围：两段各自裁完左右会错开，拼起来文字对不齐，看着像
    两道不相干的题。行方向各段自己裁，该留多少留多少。段与段之间画一条浅灰分隔线，
    让孩子看得出这题是从下一页接过来的，不是排版出了毛病。

    wipe=[(页, y0, y1, x0, x1)]：把这些区间涂白。答案图被 --ans-force 放到下一题
    圆点以下时，圆点左边那一栏里的红字母是【下一题】的答案（Day 4 的 Q10 字母就压在
    765–780pt），跟本题正文里老师的 "=732" 同框，两个红字母并排孩子认不出哪个是
    自己的 —— 涂白只碰那一栏，正文一个像素都不动（检测时 x<gutter 本来就已经不算了）。
    """
    band_map = band_map or {}
    if len(segs) == 1:
        p, y0, y1 = segs[0]
        return trim_save(pdf[p], pymupdf.Rect(x0, y0, pdf[p].rect.width - 4, y1), dpi, out,
                         drop_bands=band_map.get(p, ()),
                         wipe=[r[1:] for r in wipe if r[0] == p])
    parts = []
    for (p, y0, y1) in segs:
        page = pdf[p]
        rect = pymupdf.Rect(x0, y0, page.rect.width - 4, y1)
        pm, a = render(page, dpi, rect)
        ink = a.sum(axis=2) < 660
        drop_bands = band_map.get(p, ())
        if drop_bands:
            sy = rect.height / pm.height
            for (by0, by1) in drop_bands:
                if by1 <= rect.y0 or by0 >= rect.y1:
                    continue
                i0 = max(0, int((by0 - rect.y0) / sy)); i1 = min(pm.height, int((by1 - rect.y0) / sy) + 1)
                ink[i0:i1] = False
        rows = np.flatnonzero(ink.any(axis=1)); cols = np.flatnonzero(ink.any(axis=0))
        if not len(rows) or not len(cols):
            continue                                # 这一段除了页眉 logo 没别的东西
        parts.append({"p": p, "rect": rect, "w": pm.width, "h": pm.height,
                      "rows": (int(rows[0]), int(rows[-1])), "cols": (int(cols[0]), int(cols[-1]))})
    if not parts:
        return None
    if any(q["w"] != parts[0]["w"] for q in parts):
        sys.exit("跨页拼接：各段渲染宽度不一样，对不齐；先确认 x0 和 dpi 是同一个")
    c0 = min(q["cols"][0] for q in parts); c1 = max(q["cols"][-1] for q in parts)
    imgs = []
    for q in parts:
        rect, w, h = q["rect"], q["w"], q["h"]
        sx, sy = rect.width / w, rect.height / h
        padpx = max(1, int(pad / sx))
        px0 = max(0, c0 - padpx); px1 = min(w - 1, c1 + padpx)
        py0 = max(0, q["rows"][0] - padpx); py1 = min(h - 1, q["rows"][-1] + padpx)
        box = pymupdf.Rect(rect.x0 + px0 * sx, rect.y0 + py0 * sy,
                           rect.x0 + (px1 + 1) * sx, rect.y0 + (py1 + 1) * sy)
        pm = pdf[q["p"]].get_pixmap(dpi=dpi, clip=box)
        im = Image.frombytes("RGB", [pm.width, pm.height], pm.samples)
        imgs.append(wipe_white(im, box, dpi, [r[1:] for r in wipe if r[0] == q["p"]]))
    gap = 6
    W = max(im.width for im in imgs)
    H = sum(im.height for im in imgs) + gap * (len(imgs) - 1)
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    y = 0
    for i, im in enumerate(imgs):
        if i:
            canvas.paste((190, 190, 190), (0, y, W, y + 3))
            y += gap
        canvas.paste(im, (0, y)); y += im.height
    canvas.save(out, optimize=True)
    return {"file": os.path.basename(out), "w": W, "h": H}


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
    ap.add_argument("--ans-allow", dest="ans_allow", type=float, default=0,
                    help="答案裁图最多越过下一题题号多少 pt（默认 0 = 不越过圆点）。"
                         "家长 2026-12-01 要求裁图里不能出现别的题的答案，而 Day 4 "
                         "量出填空题的答案就写在它自己题号那一行的横线上（Q22 圆点 "
                         "657.6pt、答案 495 在 658.1pt），所以早先放行的 30pt 恰好把"
                         "下一题的答案吸进上一题。默认改成 0 之后，代价是老师把解答"
                         "压着圆点行写时会切掉一点 —— 那种一定打印 ⚠，看见了再用 "
                         "--ans-force 单独放宽，不吭声的情况才是不能接受的。")
    ap.add_argument("--by-badge", dest="by_badge", action="store_true",
                    help="按绿色题号圆点切题（题与题之间的空白比题内部还小的卷子必须用这个），"
                         "一道题跨页时自动把两段拼成一张")
    ap.add_argument("--matched", dest="matched", action="store_true",
                   help="两份版面对得上、只是解答【末尾多出页】时强制走老路子（Day 3、Day 7 这种）。"
                        "不加的话页数不等就自动按题号配对，那会把多出那页直接忽略掉 —— "
                        "多出来的页要靠 --sol-extra 交代（有字的 q几=页码，空白夹页 none=页码），"
                        "按题号配对的模式不认它。"
                        "跟 --pair-by-number 互斥。")
    ap.add_argument("--pair-by-number", dest="pair_by_number", action="store_true",
                    help="两份 PDF 排版不同（空白卷页数比解答卷多、或题号 y 对不上）时按题号序号配对："
                         "题面图按空白卷圆点裁，答案图按解答卷自己的圆点裁")
    ap.add_argument("--sol-extra", dest="sol_extra",
                    help='解答比学生版多出来的页归给哪一题，如 "q24=8"（可逗号并列）。'
                         '老师在解版上多写一页时（页顶会写「Q 24:」）必须用这个，否则那一页的解答直接丢掉。'
                         '另一种情况也用它：解答没多页、但老师在【共用页】的别处另起一段写某题（页顶同样写'
                         '「Q 22:」），这时必须带 y 区间 "q22=7:500-838"（PDF 点），'
                         '因为那一页上还压着别的题的答案，整页给一题就是混')
    ap.add_argument("--badge-dy", dest="badge_dy", type=float, default=16,
                    help="下一题题号上下多少 pt 内要挖掉题号栏（默认 16，约一行字高）")
    ap.add_argument("--hand-margin", dest="hand_margin", type=int, default=10,
                    help="一行里「彩色墨比空白卷多多少个像素」才算老师的手写（默认 10）")
    ap.add_argument("--ans-force", dest="ans_force", default="",
                    help="手工指定某题答案裁图的下界（PDF 点），如 q17=520,q23=415；"
                         "自动切得不满意时用这个，重跑不会丢")
    ap.add_argument("--ans-top", dest="ans_top", default="",
                    help="把答案裁图往【上】接一段，如 q6=3:30-74（解答卷第 3 页 "
                         "y30~74pt，可逗号并列）。老师写不下时把最后几行写到题号圆点"
                         "的【上方】，那儿按版式属于上一页的窗口，按圆点裁一定切掉："
                         "Day 9 的 Q6 结论 T_B = 12+6 = 18 就是这么丢的。")
    ap.add_argument("--ans-wipe", dest="ans_wipe", default="",
                    help='把答案图里混进来的【别题笔迹】涂白，如 "q8=205-256:470-595"'
                         '（PDF 点，可逗号并列，同一题能写多条；跨页的题可加页码 "q10@p3=486-506:438-492"）。'
                         '老师常把上一题的结论写到下一题的窗口里 —— 光靠题号硬顶分不开，必须手工点掉，'
                         '否则小孩在 Q8 的答案图里看到 250 250/2001 会以为是这题的答案')
    ap.add_argument("--probe", action="store_true", help="只报告切块情况，不裁图")
    args = ap.parse_args()
    paired = False   # 只有给了 --sol 才会去算；不给 --sol 时 --probe 也要读它，先给个底

    doc = pymupdf.open(args.blank)
    sol = pymupdf.open(args.sol) if args.sol else None
    # 解答比学生版多一页是有的：老师写不下就在后面加一张（Day 3 的 Q24 余数表整张在 p8，
    # 页顶写着「Q 24: Reminder:」）。这种页必须用 --sol-extra 指名归给谁，不许默默丢，
    # 也不许靠猜 —— 猜错就是把上一题的表接到下一题的答案后面。
    sol_extra = {}
    sol_extra_rng = {}          # 题号 -> (页内 y0, y1)；只有带 y 区间的才有
    sol_blank = set()           # --sol-extra none=9 ：多出来的页是【整张空白】（扫描件夹页）
    for part in (args.sol_extra or "").split(","):
        part = part.strip()
        if part:
            k, v = part.split("=")
            v = v.strip()
            rng = None
            if ":" in v:
                v, rr = v.split(":", 1)
                a, b = rr.split("-")
                rng = (float(a), float(b))
            if k.strip().lower() in ("none", "blank"):
                sol_blank.add(int(v) - 1)      # 空白夹页不接给任何题，硬塞会给答案图拖一张白尾巴
                continue
            num = int(k.strip().lstrip("qQ"))
            sol_extra[num] = int(v) - 1
            if rng:
                sol_extra_rng[num] = rng
    if sol:
        # Day 6：空白卷 10 页、解答卷 7 页 —— 不是解答多出页，是两本【排版不一样】
        # （空白卷每题留的作答空间大，分页落在不同题号上）。这时拿空白卷的题号 y 去
        # 解答卷上量答案窗口，全是错的。唯一还成立的对应关系是【题号序号】：两边都按
        # 顺序印 1..25 个圆点，第 k 个圆点就是第 k 题，所以各量各的、再按序号配对。
        if args.matched and args.pair_by_number:
            sys.exit("--matched 和 --pair-by-number 是两条相反的路，不能同时给："
                     "前者是『版面对得上、解答末尾多几张纸』，后者是『两本排版根本不一样』")
        paired = args.pair_by_number or (sol.page_count != doc.page_count and not args.matched)
        if args.matched and sol.page_count < doc.page_count:
            sys.exit(f"--matched 说版面对得上，可解答只有 {sol.page_count} 页、学生版 {doc.page_count} 页 —— "
                     f"解答比学生版还少页，对不上的不是『多几页』，是排版不一样，用 --pair-by-number")
        named = set(v for q, v in sol_extra.items() if q not in sol_extra_rng)
        if paired:
            # 具体配对挪到下面 blocks 算出来之后（这里还没有题号可对）
            extra = []
        else:
            extra = list(range(doc.page_count, sol.page_count))
            for q, (y0, y1) in sorted(sol_extra_rng.items()):
                pg = sol_extra[q]
                if not 0 <= pg < sol.page_count:
                    sys.exit(f"--sol-extra q{q} 指到第 {pg + 1} 页，解答一共才 {sol.page_count} 页")
                if not 0 <= y0 < y1 <= sol[pg].rect.height:
                    sys.exit(f"--sol-extra q{q} 的 y 区间 {y0}-{y1} 不在第 {pg + 1} 页里"
                             f"（该页高 {sol[pg].rect.height:.1f}pt）")
            # 空白夹页（none=9）也算【已交代】，但机器要替家长验一遍它真是空白的 ——
            # 随手写个 none 就把有字的页丢掉，丢的是孩子缺的那半页解法，没人发现得了。
            for i2 in extra:
                if i2 not in sol_blank:
                    continue
                pm = sol[i2].get_pixmap(dpi=90)
                a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width, pm.n)[:, :, :3].astype(int)
                ink = int(((a.max(axis=2) - a.min(axis=2)) > 25).sum() + (a.sum(axis=2) < 520).sum())
                if ink > 60:
                    sys.exit(f"--sol-extra none={i2 + 1} 说第 {i2 + 1} 页是空白，可它上有 {ink}px 笔迹/印刷体 —— "
                             f"那是有内容的页，得写成 q几={i2 + 1} 归给某题，别用 none 把它丢了")
                print(f"  解答第 {i2 + 1} 页确认整张空白（{ink}px）→ 不接给任何题 ✅")
            if set(extra) != named | sol_blank:
                sys.exit(f"解答多出第 {[i2 + 1 for i2 in extra]} 页，--sol-extra 说的是 {sorted(v + 1 for v in named)}，"
                         f"两边对不上：多出来的页每一页都得交代 —— 有字的写成 q几=页码 归给某题"
                         f"（页顶老师写了「Q 几:」），整张空白的夹页写成 none=页码。"
                         f"没商量的余地，别让它悄悄掉")
            # 共用的那些页要逐页核对题号对得上，防止多出来的页插在【中间】——插中间的话
            # 后面每一页都错位一格，裁出来的答案全是别的题的。
            worst = 0.0
            for i2 in range(doc.page_count):
                bb, sb = badge_rows(doc[i2]), badge_rows(sol[i2])
                for y in bb:
                    near = [abs(y - z) for z in sb]
                    if not near or min(near) > 4.0:
                        sys.exit(f"第 {i2 + 1} 页学生版题号 y={y:.1f} 在解答上找不到对应的（差 4pt 以内没有），"
                                 f"两份 PDF 版面对不上，八成是中间插了页 —— 加 --pair-by-number 按题号配对，"
                                 f"或者人工看一眼再裁")
                    worst = max(worst, min(near))
            print(f"题号对齐核对：共用 {doc.page_count} 页，题号最大偏移 {worst:.1f}pt ✅"
                  + (f"；解答多出第 {[i2 + 1 for i2 in extra]} 页 → " +
                     "、".join(f"q{q} 的答案接 p{v + 1}" for q, v in sorted(sol_extra.items())) if extra else ""))
        for q, v in sorted(sol_extra.items()):
            if q in sol_extra_rng:
                y0, y1 = sol_extra_rng[q]
                print(f"  ⚠ 请人工核对解答第 {v + 1} 页 {y0:.0f}-{y1:.0f}pt 那段开头写的题号是不是 Q{q}"
                      f"（那一页上还压着别的题的答案，只有这段归 q{q}）")
                seg = sol[v].get_pixmap(dpi=110, clip=pymupdf.Rect(0, y0, sol[v].rect.width, y1))
                a = np.frombuffer(seg.samples, dtype=np.uint8).reshape(seg.height, seg.width, seg.n)[:, :, :3].astype(int)
                hand = (((a.max(axis=2) - a.min(axis=2)) > 28) & (a.max(axis=2) < 235)).sum()
                if hand < 400:
                    print(f"    ⚠ 这一段只找到 {hand}px 彩色笔 —— y 区间可能写错了，"
                          f"裁出来会是张几乎空白的答案图")
                else:
                    print(f"    这一段有 {hand}px 彩色笔 ✓")
            else:
                print(f"  ⚠ 请人工核对解答第 {v + 1} 页页顶写的题号是不是 Q{q}（那张表整张归 q{q} 的答案）")

    # 手工涂白：qN=[pP:]y0-y1:x0-x1，按题号归堆（同一题可以好几条）
    ans_wipe = {}
    for part in (args.ans_wipe or "").split(","):
        part = part.strip()
        if not part:
            continue
        k, v = part.split("=")
        num = int(k.split("@")[0].strip().lstrip("qQ"))
        pg = None
        if "@" in k:
            pg = int(k.split("@")[1].strip().lstrip("pP")) - 1
        yy, xx = v.split(":")
        y0, y1 = (float(t) for t in yy.split("-"))
        x0, x1 = (float(t) for t in xx.split("-"))
        ans_wipe.setdefault(num, []).append((pg, y0, y1, x0, x1))

    blocks = []
    if args.by_badge:
        # 配对模式下别拿解答卷去提前空白卷的续页起点（两本页码不是同一张纸，比了也白比，
        # 而且答案窗口下面会用 sblocks 整个换掉，打印出来反而像已经处理过）
        blocks = badge_spans(doc, args.first_number, args.ans_allow, None if paired else sol)

        if sol and paired:
            # 解答卷按它【自己】的圆点切一套窗口，再按序号跟空白卷的题对上
            sblocks = badge_spans(sol, args.first_number, args.ans_allow)
            # 数量不等不一定是认错圆点：解答卷常在最后一题后面再附几道拓展题
            # （Day 9 学生版 25 题，解答卷一直印到 31）。以前这里直接退出，逼人工
            # 重裁；其实两边的圆点都读得到题号，按【题号】配对比按第几个圆点稳。
            bynum = {}
            for sb in sblocks:
                try:
                    bynum.setdefault(int(str(sb["number"]).strip()), sb)
                except (TypeError, ValueError):
                    pass
            want = [int(str(bl["number"]).strip()) for bl in blocks]
            missing = [n for n in want if n not in bynum]
            if missing:
                sys.exit(f"按题号配对不通：解答卷认不出这些题号 {missing}（空白卷认出 "
                         f"{len(blocks)} 个圆点，解答卷认出 {len(sblocks)} 个）。先把两张圆点"
                         f"拼图人工对一遍再裁，配错一题，裁出来的答案就是别人的")
            extra = sorted(k for k in bynum if k not in set(want))
            if extra:
                print(f"  解答卷多出第 {extra} 题：都在学生版最后一题之后，"
                      f"判为附的拓展题，不参与配对")
            for bl in blocks:
                sb = bynum[int(str(bl["number"]).strip())]
                bl["sol_windows"] = sb["ans_windows"]
                bl["sol_segs"] = sb["segs"]
                bl["sol_next_badge"] = sb["next_badge"]
            print(f"两份排版不同（空白 {doc.page_count} 页 / 解答 {sol.page_count} 页）→ 答案窗口按"
                  f"【解答卷自己的题号】量，题面图仍按空白卷；两边各认出 {len(blocks)} 个圆点，按序号一一对应")
            for q, v in sorted(sol_extra.items()):
                if q not in sol_extra_rng:
                    sys.exit(f"--sol-extra q{q} 只给了页码：两份排版不同时整页归一题多半会把别的题答案卷进来，"
                             f"得写明 y 区间（写法 q{q}={v + 1}:500-838）")
        per = {}
        for b in blocks:
            per.setdefault(b["page"], []).append(b["number"])
        for pno in sorted(per):                 # b["page"] 本来就是 1 起的页码，别再 +1
            print(f"  p{pno}: 题号 {per[pno]}")
        nspan = [b["number"] for b in blocks if b["spans_pages"]]
        print(f"按题号切出 {len(blocks)} 题，题号 {args.first_number}..{args.first_number + len(blocks) - 1}"
              + (f"；跨页拼接的题：{nspan}" if nspan else ""))
        if args.probe:
            return
    else:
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
                           "badge": badge, "spans_pages": False,
                           "segs": [(pno, badge + 1, after[0] - 6 if after else page.rect.height - 4)]})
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
            # 值写 drop / none：答案图【丢掉续页那一段】。用在「续页上那几行其实是下一题
            # 写在题干上面」的场合 —— Day 6 的 Q3 就是这样：解答卷 p2 页顶那行
            # = 2²×3³×7 是 Q4 在分解它的除数 756，不是 Q3 裂项的尾巴。
            forced[int(k.strip().lstrip("qQ"))] = v.strip().lower() if not v.strip()[:1].isdigit() else float(v)
    # 圆点上方那一段：页码:起-止（解答卷坐标），按题号归堆
    ans_top = {}
    for part in (args.ans_top or "").split(","):
        part = part.strip()
        if not part:
            continue
        k, v = part.split("=")
        num = int(k.strip().lstrip("qQ"))
        pg, yy = v.split(":")
        y0, y1 = (float(t) for t in yy.split("-"))
        ans_top[num] = (int(pg.strip()) - 1, y0, y1)

    hand_cache = {}
    qbann, sbann = {}, {}      # 淡蓝分区条按页缓存（题面 / 答案各一套）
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
        # 答案裁图的下界：卡在「最后一行手写」上。搜到下一题题号 + --ans-allow 为止
        # （只给压在题号那一行上的最终答案留位置）。跨页的题要【倒着】按窗口找：先看
        # 续页那一段（最终答案多半在那儿），一段都没有手写再退回上一页。
        adoc = sol if blk.get("sol_windows") else doc      # 配对模式：答案窗口在解答卷坐标上
        wins = blk.get("sol_windows") or blk.get("ans_windows") or \
            [(blk["page"] - 1, blk["y_top"], blk["y_ans_cap"], blk["next_badge"])]
        if num in ans_top:                    # 把圆点上方那段接到答案最前面
            tp, ty0, ty1 = ans_top[num]
            wins = [(tp, ty0, ty1, None)] + list(wins)
            print(f"  q{num} 答案向上接一段：解答卷 p{tp + 1} "
                  f"y{ty0:.0f}-{ty1:.0f}pt（老师把结论写在圆点上面了）")
        allwins = list(wins)     # 涂白要知道「下一个圆点在哪一页」，别被下面的裁剪骗了
        drop_tail = forced.get(num) in ("drop", "none")
        if drop_tail:
            wins = wins[:1]      # 只在第一段的窗口里找手写，续页那段整个不要
        bottom, wused = None, wins[-1]
        if sol:
            for win in reversed(wins):
                wp, wy0, wcap, wnb = win
                if wp not in hand_cache:
                    # 配对模式下 wp 是【解答卷】的页码；两份版面不同，不能两份相减，
                    # 只能按颜色认老师的手写（hand_rows_alone）
                    hand_cache[wp] = (hand_rows_alone(sol, wp, dpi=110) if adoc is sol
                                      else hand_rows(doc, sol, wp, dpi=110))
                bottom = answer_bottom(hand_cache[wp][0:2], hand_cache[wp][2], wy0, wcap,
                                       margin=args.hand_margin, gutter=gutter,
                                       next_badge=wnb, dy=args.badge_dy)
                if bottom is not None:
                    wused = win
                    break
        if drop_tail:
            print(f"  q{num} 答案图不带续页段（--ans-force q{num}=drop：续页上那几行是下一题的笔迹）")
        elif num in forced and forced[num] is not None:
            # 手工指定的值【突破】自动窗口硬顶，这才是它存在的意义：那个上界本来就是
            # 猜的（下一题题号 + 两行），老师的解答写到更下面时只能人工放行。
            # 早先这里写的是 min(…, y_ans_cap)，结果 --ans-force q17=430 被默默夹回
            # 硬顶，改了参数裁图却没变 —— 参数被吃掉这件事本身没有任何提示。
            bottom = min(forced[num], adoc[wused[0]].rect.height - 4)
            extra = f"（自动硬顶 {wused[2]:.0f}pt，已放行）" if forced[num] > wused[2] else ""
            print(f"  q{num} 答案下界用手工指定的 {bottom:.0f}pt{extra}")
        elif bottom is not None and bottom >= wused[2] - 0.5 and not drop_tail:
            # 手写一直写到窗口硬顶 = 下面很可能还有，只是被闸住了。不吭声的话最终
            # 答案被切掉也看不出来，所以这里一定喊一句。
            print(f"  ⚠ q{num} p{wused[0]+1} 手写一直写到窗口硬顶 {wused[2]:.0f}pt，"
                  f"答案可能被切 —— 看过图后用 --ans-force q{num}=<p页的pt> 放宽")
        ssegs = list(blk.get("sol_segs") or blk["segs"])
        if num in ans_top:
            tp, ty0, ty1 = ans_top[num]
            ssegs = [(tp, ty0, ty1)] + ssegs   # 与上面 wins 的接段一一对应        # 答案裁图的分段（配对模式下是解答卷的）
        blk["y_end_ans"] = bottom if bottom is not None else ssegs[-1][2]
        # x 从 52 起：把左侧的题号圆点带进图里，孩子知道自己在做第几题。
        segr = [(p_, a_, b_) for (p_, a_, b_) in blk["segs"]]
        # 淡蓝分区条：题面图上整条都不要（那是排版装饰，不是题目）；答案图上只排除
        # 老师没压笔的那些条。
        qbmap = {p_: bands_for_page(doc, p_, qbann, False) for (p_, _, _) in segr}
        q = stitch_save(doc, segr, 52, args.dpi, os.path.join(args.outdir, f"{args.prefix}-q{num:02d}.png"),
                        band_map=qbmap)
        if not q:
            print(f"  Q{num}: 空白，跳过"); continue
        rec = {"number": num, "page": blk["page"], "image": q["file"], "px": [q["w"], q["h"]]}
        if blk.get("spans_pages"):
            rec["spansPages"] = [[p_ + 1, round(a_, 1), round(b_, 1)] for (p_, a_, b_) in segr]
        if sol:
            # 拼到找到下界的那一段为止：倒着搜时下界可能落在前一段（老师全写在第一页上），
            # 后面那几段续页压根没有手写，留着只是白白把下一题的开头带进答案图。
            widx = wins.index(wused)
            aseg = list(ssegs[:widx + 1])
            if drop_tail:
                aseg = aseg[:1]
            if blk.get("sol_windows"):
                print(f"  Q{num} 题面在空白卷 p{blk['page']} y{blk['y_top']:.0f}；答案在解答卷 "
                      f"p{aseg[0][0] + 1} y{aseg[0][1]:.0f}（两本排版不同，按题号配对）")
            aseg[-1] = (aseg[-1][0], aseg[-1][1], blk["y_end_ans"])
            for ep in [p for q, p in sorted(sol_extra.items()) if q == num]:
                # 带 y 区间的只取那一段；没带的整张都归这一题，交给裁空白去剪
                y0, y1 = sol_extra_rng.get(num, (0.0, sol[ep].rect.height - 4))
                aseg.append((ep, y0, y1))
            abmap = {p_: bands_for_page(sol, p_, sbann, True) for (p_, _, _) in aseg}
            awipe = []
            base_pg = aseg[0][0]
            for pg, y0, y1, x0, x1 in ans_wipe.get(num, []):
                pg = base_pg if pg is None else pg
                awipe.append((pg, y0, y1, x0, x1))
                print(f"  q{num} 答案图按手工指定涂白 p{pg + 1} y{y0:.0f}-{y1:.0f} x{x0:.0f}-{x1:.0f}"
                      f"（那是别题写进这个窗口的笔迹）")
            nb = blk.get("sol_next_badge") if blk.get("sol_windows") else blk.get("next_badge")
            # 下一题的圆点在【哪一页】，只有裁到了那一页才需要涂左栏。
            # 以前不分页就涂：跨页的题（下一题圆点在续页）会把第一页左栏连着
            # 本题自己的答案字母一起抹掉 —— Day 6 Q3 的红色 A 就是这么没的。
            nb_pg = allwins[-1][0]
            if nb and wused[0] == nb_pg and (blk["y_end_ans"] or 0) > nb - args.badge_dy:
                # 答案图越过了下一题的圆点行：圆点左边那一栏的红字母是下一题的答案，
                # 和本题正文里的最终算式同框会让孩子认错，所以把那一栏涂白。
                # append，不是赋值 —— 这里以前是 awipe = [...]，会把 --ans-wipe 手工加的
                # 那几条悄悄冲掉（打印照打，图却没涂，看着就像涂了个寂寞）
                awipe.append((wused[0], nb - args.badge_dy, blk["y_end_ans"], 2, gutter))
                print(f"  q{num} 答案图越过题号 {nb:.0f}pt：左栏 x<{gutter:.0f}pt 涂白"
                      f"（那是下一题的答案字母，不是本题的）")
            a = stitch_save(sol, aseg, 2, args.dpi, os.path.join(args.outdir, f"{args.prefix}-q{num:02d}-ans.png"),
                            band_map=abmap, wipe=awipe)
            if a:
                rec["answer_image"] = a["file"]; rec["answer_px"] = [a["w"], a["h"]]
                if num in sol_extra:
                    rec["answerExtraPages"] = [sol_extra[num] + 1]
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
