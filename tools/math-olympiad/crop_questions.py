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
    pad = 10
    box = pymupdf.Rect(
        max(rect.x0 + float(cols[0]) * sx - pad, 0),
        max(rect.y0 + float(rows[0]) * sy - pad, 0),
        min(rect.x0 + float(cols[-1]) * sx + pad, page.rect.width),
        min(rect.y0 + float(rows[-1]) * sy + pad, page.rect.height),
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
    ap.add_argument("--ans-tail", dest="ans_tail", type=float, default=44,
                    help="答案裁图越过下一题题号再多取多少 pt（默认 44，约三行）")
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
            blocks.append({"page": pno + 1, "y_top": badge - 10,
                           "y_end": after[0] - 6 if after else page.rect.height - 4,
                           "y_end_ans": after[0] + args.ans_tail if after else page.rect.height - 4,
                           "badge": badge})
    print(f"共 {len(blocks)} 块，题号 {args.first_number}..{args.first_number + len(blocks) - 1}，{doc.page_count} 页")
    if args.probe:
        return

    only = {int(x) for x in args.only.split(",")} if args.only else None
    os.makedirs(args.outdir, exist_ok=True)
    if args.images_dir:
        os.makedirs(args.images_dir, exist_ok=True)
    out = []
    for num, blk in zip(range(args.first_number, args.first_number + len(blocks)), blocks):
        if only and num not in only:
            continue
        page = doc[blk["page"] - 1]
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
