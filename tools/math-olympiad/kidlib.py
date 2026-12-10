# -*- coding: utf-8 -*-
"""Kid-friendly page builder for the drill pack: bigger type, picture-first, shaded
rule / trap / try-it boxes, auto pagination. Content files hand me blocks; I draw them."""
import fitz, os, math

W, H, M = 595, 842, 46
BODY, BOLD, ITAL = "helv", "hebo", "heit"
SIZE, LEAD = 11.5, 16.2
INK = (0.10, 0.13, 0.20)
BLUE = (0.09, 0.31, 0.60)
CORAL = (0.78, 0.24, 0.17)
GREEN = (0.11, 0.44, 0.28)
GOLD = (0.72, 0.50, 0.06)
FGREY = (0.55, 0.58, 0.64)
SAND = (1.0, 0.955, 0.855)
SKY = (0.905, 0.945, 1.0)
MINT = (0.910, 0.965, 0.925)
PALE = (0.975, 0.935, 0.925)


def wrap(text, font, size, maxw):
    out, line = [], ""
    for word in str(text).split():
        t = (line + " " + word).strip()
        if fitz.get_text_length(t, fontname=font, fontsize=size) <= maxw:
            line = t
        elif line:
            out.append(line); line = word
        else:
            out.append(word); line = ""
    if line.strip():
        out.append(line)
    return out or [""]


def lines_of(text, font, size, width):
    ind = (len(text) - len(text.lstrip())) * 3.9
    ws = wrap(text.strip(), font, size, width - ind)
    return [("", ind)] + [("x", ind) for _ in ws[1:]], ws


def clip(s, n, mark=" ..."):
    """按词边界截断。原先各处用 s[:80] 这种硬切，行尾会剩 "reading the" 这种半截话，
    孩子读起来像印坏了。这里退到最近一个空格，再加省略号。"""
    s = " ".join(str(s).split())
    if len(s) <= n:
        return s
    head = s[:n]
    # 先找标点：行尾停在 "so the" 这种冠词上，看着就像印刷坏了，
    # 所以宁可在上一个逗号/句号收口，读者拿到的是一个完整的短句。
    for sep in (". ", "; ", ", ", " — "):
        k = head.rfind(sep)
        if k >= int(n * 0.55):
            return tidy(head[:k + len(sep.rstrip())], "") + mark
    cut = head.rsplit(" ", 1)[0]
    if len(cut) < int(n * 0.5):      # 整段没有空格（超长单词/算式），才允许按字符切
        cut = s[:n - 1]
    # 收尾前把行尾悬空的冠词介词退掉（和 fit_text 同一套，两处不会说法不一致）
    return tidy(cut, "") + mark


MARK = " ..."   # base-14 字体没有「…」这个字形，量宽度时会退化成极慢的逐字回退，
                # 一整本册子量能卡住十分钟；所以截断标记一律用 ASCII 三点。
FUNCTION = set("""a an the of to in on at by for with and or but if so as that this which who whom whose
    then than there here it its is are was were be been being do does did have has had from into over under
    while when where how all any some such very more most other another each every both either neither""".split())


def tidy(s, mark=" ..."):
    """截断之后收拾行尾：把悬在行尾的冠词介词连词一路退掉，
    家长看到的最后一词总是有内容的，不是 'so the'、'reading the' 这种半截话。"""
    s = str(s).rstrip()
    words = s.split(" ")
    while words and words[-1].strip(".,;:!?\"'()’").lower() in FUNCTION:
        words.pop()
    s = " ".join(words).rstrip(" ,;:")
    return (s + mark) if s else mark.strip()


def fit_text(s, avail, fontname=None, fontsize=9.2, mark=" ..."):
    """把一句话压进 avail 磅宽：整词整词地退，最后只收尾一次省略号。
    原先各站点写的是 while 太宽: tidy(t[:-2])——tidy 每次都会补上 " ..."，
    删两个补四个，串越改越长（实测 249 字符涨到 8246），量宽量到天荒地老。"""
    fontname = fontname or BODY
    s = " ".join(str(s).split())
    if fitz.get_text_length(s, fontname=fontname, fontsize=fontsize) <= avail:
        return s
    words = s.split(" ")
    for k in range(len(words) - 1, 0, -1):
        head = " ".join(words[:k])
        if fitz.get_text_length(head + mark, fontname=fontname, fontsize=fontsize) <= avail:
            return tidy(head, "") + mark
    # 一个词都塞不下：按字符退，保证一定有出口
    for k in range(len(s), 3, -1):
        if fitz.get_text_length(s[:k] + mark, fontname=fontname, fontsize=fontsize) <= avail:
            return s[:k] + mark
    return mark


class Book:
    """blocks: (kind, payload...) - see render()"""

    def __init__(self, footer="page"):
        self.doc = fitz.open()
        self.pg = None
        self.y = 0
        self.header = ""
        self.footer = footer
        self.width = W - 2 * M

    # ---------- page plumbing ----------
    def newpage(self, header=None, top=None):
        self.pg = self.doc.new_page(width=W, height=H)
        self.y = top if top else M + 6
        if header:
            self.header = header
        if self.header:
            self.pg.draw_line((M, M - 13), (W - M, M - 13), color=(0.80, 0.83, 0.88), width=0.7)
            for i, ln in enumerate(wrap(self.header, BODY, 8.4, self.width - 90)[:1]):
                self.pg.insert_text((M, M - 21), ln, fontname=BODY, fontsize=8.4, color=FGREY)
        return self.pg

    def finish(self):
        n = self.doc.page_count
        for i, p in enumerate(self.doc):
            p.draw_line((M, H - M + 16), (W - M, H - M + 16), color=(0.86, 0.88, 0.92), width=0.6)
            p.insert_text((M, H - M + 28), f"{self.footer} {i+1} of {n}", fontname=BODY, fontsize=8.2, color=FGREY)
        return self.doc

    def need(self, h):
        if self.y + h > H - M - 6:
            self.newpage()

    # ---------- text blocks ----------
    def para(self, text, size=SIZE, lead=LEAD, font=BODY, color=INK, gap=7):
        ind = (len(text) - len(text.lstrip())) * 3.9
        ws = wrap(text.strip(), font, size, self.width - ind)
        h = len(ws) * lead + gap
        self.need(h)
        for ln in ws:
            self.pg.insert_text((M + ind, self.y + size * 0.82), ln, fontname=font, fontsize=size, color=color)
            self.y += lead
        self.y += gap

    def panel(self, tag, text, fill, edge, tagcolor):
        """shaded box with a small tab label; measures first so it never splits badly"""
        inner = self.width - 22
        size = SIZE
        ws = wrap(text, BODY, size, inner - 12)
        # tag line + body
        h = len(ws) * (LEAD - 0.7) + 34
        self.need(h + 4)
        r = fitz.Rect(M, self.y, W - M, self.y + h)
        self.pg.draw_rect(r, color=edge, fill=fill, width=0.9, radius=0.03)
        self.pg.insert_text((M + 9, self.y + 14), tag.upper(), fontname=BOLD, fontsize=8.4, color=tagcolor)
        yy = self.y + 30
        for ln in ws:
            self.pg.insert_text((M + 15, yy + size * 0.82), ln, fontname=BODY, fontsize=size, color=INK)
            yy += LEAD - 0.7
        self.y = r.y1 + 11

    def rule(self, text):  self.panel("the rule", text, SKY, (0.62, 0.72, 0.85), BLUE)
    def trap(self, text):  self.panel("watch out", text, PALE, (0.86, 0.66, 0.62), CORAL)
    def tryit(self, text): self.panel("you try it", text, MINT, (0.62, 0.79, 0.66), GREEN)
    def note(self, text):  self.panel("why it works", text, SAND, (0.84, 0.74, 0.52), GOLD)

    def heading(self, num, title, sub=None):
        """section opener: big number badge + title; starts a fresh page"""
        # 题头先算好再开页：newpage() 会把 self.header 画到页顶，原先在这里
        # 先 newpage 再赋值，结果每一页顶栏显示的都是上一道题（家长翻到板书页
        # 对不上号）。顺序反过来，续页沿用的也才是本题。
        hdr = f"{num}  \u00b7  {title}" + (f"  \u00b7  {sub}" if sub else "")
        self.newpage(header=hdr)
        # 徽章宽度跟着文字走：题号有 "D1Q5" 这种四个字符的，固定 34 宽会把字挤出蓝框
        bw = max(34, fitz.get_text_length(num, fontname=BOLD, fontsize=17) + 18)
        r = fitz.Rect(M, self.y, M + bw, self.y + 34)
        self.pg.draw_rect(r, color=BLUE, fill=BLUE, width=0, radius=0.18)
        self.pg.insert_text((r.x0 + (bw - fitz.get_text_length(num, fontname=BOLD, fontsize=17)) / 2, self.y + 24),
                           num, fontname=BOLD, fontsize=17, color=(1, 1, 1))
        self.pg.insert_text((M + bw + 10, self.y + 15), title, fontname=BOLD, fontsize=17, color=BLUE)
        self.y += 40
        if sub:
            self.y = self._line(sub, ITAL, 11.5, FGREY, 6)
        self.pg.draw_line((M, self.y - 2), (W - M, self.y - 2), color=(0.80, 0.83, 0.88), width=0.8)
        self.y += 8

    def _line(self, text, font, size, color, gap):
        ind = (len(text) - len(text.lstrip())) * 3.9
        ws = wrap(text.strip(), font, size, self.width - ind)
        h = len(ws) * (size * 1.4) + gap
        self.need(h)
        for ln in ws:
            self.pg.insert_text((M + ind, self.y + size * 0.82), ln, fontname=font, fontsize=size, color=color)
            self.y += size * 1.4
        self.y += gap
        return self.y

    def bullet(self, text, size=SIZE, lead=LEAD):
        self.para("  - -   " + text, size=size, lead=lead)

    def table(self, rows, colw=None, header=True, size=10.2, lead=14.5, color=BLUE):
        """rows: list of list of strings; monospace-ish alignment by measuring"""
        pad = 7
        ncol = max(len(r) for r in rows)
        if not colw:
            colw = []
            for c in range(ncol):
                w = max(fitz.get_text_length(str(r[c]) if c < len(r) else "", fontname=BODY, fontsize=size) for r in rows)
                colw.append(w + pad * 2)
            if sum(colw) > self.width:
                k = self.width / sum(colw)
                colw = [w * k for w in colw]
        hh = len(rows) * lead + (10 if header else 0) + 8
        self.need(hh)
        y = self.y
        for i, r in enumerate(rows):
            if header and i == 0:
                self.pg.draw_rect(fitz.Rect(M, y - lead + 4, M + sum(colw), y + 5), color=None, fill=(0.90, 0.93, 0.97))
            x = M + pad
            for c, cell in enumerate(r):
                f = BOLD if (header and i == 0) else BODY
                col = color if (header and i == 0) else INK
                self.pg.insert_text((x, y), str(cell), fontname=f, fontsize=size, color=col)
                x += colw[c] if c < len(colw) else 0
            if header and i == 0:
                self.pg.draw_line((M, y + 5), (M + sum(colw), y + 5), color=(0.7, 0.75, 0.85), width=0.7)
            y += lead
        self.y = y + 12

    def figure(self, name, **kw):
        f = FIGS[name]
        wreq = kw.pop("width", self.width)
        # measure on a throwaway page, otherwise the sizing stroke leaves half a
        # picture stranded at the foot of the previous page
        scratch = fitz.open()                    # a private page, in its own document,
        sp = scratch.new_page(width=W, height=H)  # so measuring cannot disturb our pages
        h = f(sp, M, M + 6, wreq, **kw)
        scratch.close()
        self.need(h + 6)
        f(self.pg, M, self.y, wreq, **kw)
        self.y += h + 11

    def answer(self, text):
        """the final answer, loud and green, never split across a page break"""
        self.need(46)
        y = self.y
        h = 34
        self.pg.draw_rect(fitz.Rect(M, y, W - M, y + h), color=(0.62, 0.79, 0.66), fill=MINT, width=1.1, radius=0.12)
        self.pg.insert_text((M + 12, y + 22), "answer", fontname=BOLD, fontsize=10.5, color=GREEN)
        # long answers must never be clipped by the panel edge - shrink until it fits
        size = 14.0
        avail = (W - M) - (M + 78) - 12
        while size > 9 and fitz.get_text_length(text, fontname=BOLD, fontsize=size) > avail:
            size -= 0.25
        self.pg.insert_text((M + 78, y + 9 + size, ), text, fontname=BOLD, fontsize=size, color=INK)
        self.y = y + h + 12

    def caption(self, text):
        self._line(text, ITAL, 9.6, FGREY, 10)


    # ------------------------------------------------------------ photo
    def photo(self, path, caption=None, maxw=None, maxh=None, frame=True,
              minw=0, dpi=230):
        """Insert a scan - the paper crop or the teacher's handwriting.

        早先这里按显示尺寸降采样（1 px 当 1 pt，等于 72 dpi），红笔板书压成
        JPEG 84 就糊成一团，家长说看不清正是这个。现在按 dpi 保留像素，源图
        确实比显示大才降；源图小就温和放大（LANCZOS），而不是缩成一条。
        minw 是显示下限：宁可这道题多占一页，也不把老师的板书缩成邮票。
        """
        from PIL import Image
        import hashlib
        im = Image.open(path)
        maxw = maxw or self.width
        scale = min(maxw / im.width, (maxh / im.height) if maxh else 1.0, 1.0)
        w, h = int(im.width * scale), int(im.height * scale)
        if minw and w < minw:                          # 放大显示，受 maxw 约束
            k = min(minw / w, maxw / w)
            w, h = int(w * k), int(h * k)
            if maxh and h > maxh * 1.7:                # 高度兜底，别顶穿页面
                k2 = maxh * 1.7 / h
                w, h = int(w * k2), int(h * k2)
        # 源图比显示大：在它和 dpi 需求之间取小的，绝不越过原图（越过只是插值，不添细节）。
        # 源图比显示还小：温和放大到 1.6 倍显示宽、两倍原宽封顶，至少 1:1。
        want = int(round(w * dpi / 72.0))
        if im.width >= w:
            px_w = min(want, im.width)
        else:
            px_w = min(int(w * 1.6), im.width * 2)
        px_w = max(min(px_w, im.width * 2), min(w, im.width * 2), 16)
        if px_w != im.width:
            im = im.resize((px_w, int(round(im.height * px_w / im.width))),
                           Image.LANCZOS)
        if im.mode != "RGB":
            im = im.convert("RGB")
        os.makedirs("/tmp/drill/img", exist_ok=True)
        fn = "/tmp/drill/img/" + hashlib.md5(
            f"{path}:{px_w}:{dpi}:{minw}".encode()).hexdigest() + ".jpg"
        if not os.path.exists(fn):
            im.save(fn, "JPEG", quality=93, subsampling=0, optimize=True)
        self.need(h + (34 if caption else 14))
        if frame:
            self.pg.draw_rect(fitz.Rect(M - 5, self.y - 5, M + w + 5, self.y + h + 5),
                              color=(0.72, 0.75, 0.8), width=0.8, radius=0.02)
        self.pg.insert_image(fitz.Rect(M, self.y, M + w, self.y + h), filename=fn)
        self.y += h + 10
        if caption:
            self.caption(caption)
        self.y += 6
def _grid(pg, x, y, n, cell, fill=None, edge=(0.35, 0.38, 0.45), lw=1.0):
    for r in range(n):
        for c in range(n):
            rect = fitz.Rect(x + c * cell, y + r * cell, x + (c + 1) * cell, y + (r + 1) * cell)
            col = None
            if fill:
                v = fill[r][c]
                col = (0.20, 0.42, 0.72) if v == 1 else ((0.96, 0.96, 0.94) if v == 0 else None)
            pg.draw_rect(rect, color=edge, fill=col, width=lw)
    return n * cell


def fig_grid3(pg, x, y, w, pat=None, block=None, cols=None, note=None, cell=44):
    """3x3 grid of coloured/blank squares; block = which 2x2 to outline in red"""
    h = 3 * cell
    if pat is None:
        pat = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
    _grid(pg, x, y, 3, cell, pat)
    if block is not None:
        bi, bj = block
        r = fitz.Rect(x + bj * cell - 1.6, y + bi * cell - 1.6, x + (bj + 2) * cell + 1.6, y + (bi + 2) * cell + 1.6)
        pg.draw_rect(r, color=CORAL, width=2.2)
    if cols:
        for i, s in enumerate(cols):
            pg.insert_text((x + i * cell + cell / 2 - 12, y - 7), s, fontname=BOLD, fontsize=9, color=BLUE)
    if note:
        pg.insert_text((x + 3 * cell + 10, y + h / 2 + 4), note, fontname=ITAL, fontsize=10, color=CORAL)
    return h


def fig_ring(pg, x, y, w, labels=True, close=True, fill=None, R=86):
    """hexagon cut into 6 triangles round a centre - the C1 picture, drawn properly"""
    cx, cy = x + R + 66, y + R + 30
    pts = [(cx + R * math.cos(math.radians(60 * i - 90)), cy + R * math.sin(math.radians(60 * i - 90))) for i in range(6)]
    shades = [(0.86, 0.91, 0.99), (0.95, 0.965, 0.99), (0.90, 0.95, 0.92), (0.99, 0.95, 0.86),
              (0.98, 0.90, 0.90), (0.94, 0.91, 0.98)]
    for i in range(6):
        p1, p2 = pts[i], pts[(i + 1) % 6]
        pg.draw_polyline([(cx, cy), p1, p2, (cx, cy)], color=(0.35, 0.38, 0.45), width=1.0,
                         fill=shades[i] if (fill or True) else None, closePath=True)
    if labels:
        for i in range(6):
            a = math.radians(60 * i - 60)
            lx, ly = cx + R * 0.62 * math.cos(a), cy + R * 0.62 * math.sin(a)
            pg.insert_text((lx - 8, ly + 4), f"T{i+1}", fontname=BOLD, fontsize=11, color=BLUE)
    if close:
        a, b = pts[0], pts[5]
        p1 = (cx + (a[0] - cx) * 1.22, cy + (a[1] - cy) * 1.22)
        p2 = (cx + (b[0] - cx) * 1.22, cy + (b[1] - cy) * 1.22)
        pg.draw_curve((p1[0], p1[1]), (cx, cy - R * 1.34), (p2[0], p2[1]), color=CORAL, width=1.7)
        pg.insert_text((cx + 34, cy - R * 1.16), "must differ", fontname=BOLD, fontsize=9, color=CORAL)
        pg.insert_text((cx + 34, cy - R * 1.16 + 11), "too!", fontname=BOLD, fontsize=9, color=CORAL)
    return 2 * R + 52


def fig_line_cells(pg, x, y, w, n=6, k="4 colours", gaplbl=1):
    """a strip of cells: what a plain line looks like, next to the ring problem"""
    cell = min(56.0, (w - 120) / n)
    h = cell
    for i in range(n):
        r = fitz.Rect(x + i * cell, y, x + (i + 1) * cell, y + cell)
        pg.draw_rect(r, color=(0.35, 0.38, 0.45), fill=(0.96, 0.96, 0.94), width=1.0)
        pg.insert_text((r.x0 + 8, y + cell / 2 + 4), f"{i+1}", fontname=BOLD, fontsize=10.5, color=BLUE)
        if i:
            pg.draw_line((r.x0 - 6, y + cell + 12), (r.x0 + cell - 6, y + cell + 12), color=GREEN, width=1.4)
            pg.insert_text((r.x0 - 2, y + cell + 24), "x(k-1)", fontname=BODY, fontsize=8.6, color=GREEN)
    x2 = x + n * cell + 16
    pg.insert_text((x2, y + 14), "cell 1 is free:", fontname=BODY, fontsize=9.4, color=GREEN)
    pg.insert_text((x2, y + 28), f"k = {k}", fontname=BOLD, fontsize=9.4, color=GREEN)
    return cell + 44


def fig_grid4(pg, x, y, w, nums=None, cell=52, parity=True):
    """4x4 with the odd/even chessboard shading and digits - the C4 picture"""
    n = 4
    h = n * cell
    for r in range(n):
        for c in range(n):
            rect = fitz.Rect(x + c * cell, y + r * cell, x + (c + 1) * cell, y + (r + 1) * cell)
            shade = (r + c) % 2 == 0
            col = (0.88, 0.93, 1.0) if (parity and shade) else (0.985, 0.965, 0.895)
            pg.draw_rect(rect, color=(0.35, 0.38, 0.45), fill=col, width=1.0)
            if nums:
                v = nums[r][c]
                pg.insert_text((rect.x0 + cell / 2 - 5, rect.y0 + cell / 2 + 6), str(v),
                               fontname=BOLD, fontsize=15, color=BLUE if v in (1, 3) else CORAL)
    return h


def fig_ladder(pg, x, y, w, vals=None, cell=90):
    """the 8 same-parity squares joined across corner contacts = one connected ladder"""
    dx, dy = cell * 0.62, cell * 0.60
    pos = [(x + i * dx + (cell if r % 2 else 0), y + r * dy) for r in range(4) for i in range(2)]
    for (ax, ay), (bx, by) in [((x + 0 * dx, y + 0 * dy), (x + cell, y + dy)),
                               ((x + cell, y + dy), (x + 0 * dx, y + 2 * dy)),
                               ((x + 0 * dx, y + 2 * dy), (x + cell, y + 3 * dy)),
                               ((x + cell, y + 0 * dy), (x + 1.6 * dx + cell * 0.0, y + dy))]:
        pass
    pairs = []
    for r in range(3):
        lo, hi = (r * 2, r * 2 + 1), ((r + 1) * 2, (r + 1) * 2 + 1)
        pairs += [(lo[0], hi[1] if r % 2 == 0 else hi[0]), (lo[1], hi[0] if r % 2 == 0 else hi[1])]
    for r in range(4):
        pairs.append((r * 2, r * 2 + 1))
    for a, b in pairs:
        ax, ay = pos[a]; bx, by = pos[b]
        pg.draw_line((ax + 17, ay + 17), (bx + 17, by + 17), color=(0.45, 0.48, 0.55), width=1.2)
    for i, (px, py) in enumerate(pos):
        r = fitz.Rect(px, py, px + 34, py + 34)
        pg.draw_rect(r, color=BLUE, fill=(0.92, 0.95, 1.0), width=1.2, radius=0.15)
        v = vals[i] if vals else ""
        pg.insert_text((px + 12, py + 23), str(v), fontname=BOLD, fontsize=14, color=BLUE)
    return 3 * dy + 44


def fig_cuboid(pg, x, y, w, wide=5, tall=3, deep=3, title=None, rim_is_two=True):
    """Textbook-style box: the front face is drawn as unit squares so the child can
    COUNT the family the question asks about. Rim squares tinted = the two-red family
    when every side is >= 2; for a plate (deep = 1) the two-red family is the inner
    block instead, so tint_is_two flips."""
    u = min(34.0, (w - 130) / (wide + deep * 0.5 + 1))
    ox, oy = u * 0.5, -u * 0.36
    y = y + abs(deep * oy)   # the receding top face sticks up above y; start lower
    topf = [(x, y), (x + wide * u, y), (x + wide * u + deep * ox, y + deep * oy), (x + deep * ox, y + deep * oy)]
    side = [(x + wide * u, y), (x + wide * u, y + tall * u),
            (x + wide * u + deep * ox, y + tall * u + deep * oy), (x + wide * u + deep * ox, y + deep * oy)]
    pg.draw_polyline(topf + [topf[0]], color=(0.4, 0.42, 0.5), width=1.0, fill=(0.965, 0.965, 0.955), closePath=True)
    pg.draw_polyline(side + [side[0]], color=(0.4, 0.42, 0.5), width=1.0, fill=(0.93, 0.935, 0.945), closePath=True)
    for i in range(wide):
        for j in range(tall):
            edge = i in (0, wide - 1) or j in (0, tall - 1)
            hot = edge if rim_is_two else (not edge and wide > 2 and tall > 2)
            r = fitz.Rect(x + i * u, y + j * u, x + (i + 1) * u, y + (j + 1) * u)
            pg.draw_rect(r, color=(0.4, 0.42, 0.5), fill=(0.985, 0.85, 0.83) if hot else (1, 1, 1), width=0.9)
    for d in range(1, deep):
        pg.draw_line((x + wide * u + d * ox, y + d * oy), (x + wide * u + d * ox, y + tall * u + d * oy),
                     color=(0.6, 0.62, 0.7), width=0.6)
    # dimension labels
    pg.insert_text((x + wide * u / 2 - 8, y + tall * u + 13), str(wide), fontname=BOLD, fontsize=10, color=BLUE)
    pg.insert_text((x - 12, y + tall * u / 2 + 4), str(tall), fontname=BOLD, fontsize=10, color=BLUE)
    pg.insert_text((x + wide * u + deep * ox + 5, y + deep * oy / 2 - 2), str(deep), fontname=BOLD, fontsize=10, color=BLUE)
    hh = tall * u + abs(deep * oy) + 22
    if title:
        for n, ln in enumerate(wrap(title, BODY, 9.8, w - 20)):
            pg.insert_text((x, hh + y + 10 + n * 12), ln, fontname=ITAL, fontsize=9.8, color=FGREY)
        hh += 12 + 12 * len(wrap(title, BODY, 9.8, w - 20))
    return hh


def fig_gaps(pg, x, y, w, g=3, forced=2, free=2):
    """_ G _ G _ G _  with the compulsory boys parked in the middle gaps"""
    cell = 34
    h = 74
    seq = ["_"]
    for i in range(g):
        seq += ["G", "_"]
    px = x + 10
    for i, s in enumerate(seq):
        if s == "G":
            r = fitz.Rect(px, y + 14, px + cell, y + 14 + cell)
            pg.draw_circle(fitz.Point(px + cell / 2, y + 14 + cell / 2), cell / 2, color=CORAL, fill=(0.99, 0.90, 0.90), width=1.4)
            pg.insert_text((px + cell / 2 - 4, y + 14 + cell / 2 + 5), "G", fontname=BOLD, fontsize=12, color=CORAL)
        else:
            r = fitz.Rect(px, y + 14, px + cell, y + 14 + cell)
            pg.draw_rect(r, color=(0.4, 0.42, 0.5), fill=(1, 1, 1), width=1.0, radius=0.12)
        px += cell + 9
    # boys: 2 forced in each middle gap, 'free' ones on top
    px = x + 10 + cell + 9
    for gi in range(g - 1):
        bx = px + gi * (2 * (cell + 9))
        for k in range(forced):
            pg.draw_circle(fitz.Point(bx + 10 + k * 20, y + 62), 7.5, color=BLUE, fill=(0.88, 0.93, 1.0), width=1.2)
        pg.insert_text((bx - 4, y + 84), "must be here", fontname=BODY, fontsize=8.2, color=BLUE)
    pg.insert_text((x + 10, y + 6), "girls", fontname=BOLD, fontsize=9, color=CORAL)
    pg.insert_text((x + 10 + (g - 1) * 2 * (cell + 9) + 30, y + 6), f"the other {free} boys go ANYWHERE in the 4 gaps",
                   fontname=BODY, fontsize=9, color=GREEN)
    return h + 18


def fig_axis(pg, x, y, w, bands=None, n=8):
    """seats 1..8 on a line, with who-allowed bands under them - the P2 picture"""
    cell = (w - 20) / n
    h = 34
    for i in range(n):
        r = fitz.Rect(x + i * cell, y, x + (i + 1) * cell - 6, y + 28)
        pg.draw_rect(r, color=(0.35, 0.38, 0.45), fill=(0.97, 0.97, 0.96), width=1.0)
        pg.insert_text((r.x0 + cell / 2 - 9, y + 19), str(i + 1), fontname=BOLD, fontsize=11.5, color=INK)
    yy = y + 36
    for name, allowed, col in bands or []:
        for i in range(n):
            if (i + 1) in allowed:
                pg.draw_rect(fitz.Rect(x + i * cell, yy, x + (i + 1) * cell - 6, yy + 15), color=(0.45,0.5,0.6), fill=col, width=0.7)
        pg.insert_text((x - 4, yy + 11.5), name, fontname=BOLD, fontsize=9.4, color=INK)
        yy += 19
    return yy - y + 6


def fig_pascal(pg, x, y, w, rows=12, hl=((11, 2), (11, 3))):
    v = [[1]]
    for r in range(1, rows):
        v.append([1] + [v[-1][i] + v[-1][i + 1] for i in range(len(v[-1]) - 1)] + [1])
    lead, cell = 19.5, 40
    for r, row in enumerate(v):
        tw = len(row) * cell
        sx = x + (w - tw) / 2
        for c, val in enumerate(row):
            if (r, c) in hl:
                pg.draw_circle(fitz.Point(sx + c * cell + cell / 2, y + r * lead + 3.5), 13.5,
                               color=GOLD, fill=SAND, width=1.2)
            pg.insert_text((sx + c * cell + cell / 2 - fitz.get_text_length(str(val), fontname=BODY, fontsize=9.8) / 2,
                            y + r * lead + 7), str(val), fontname=BODY, fontsize=9.8,
                           color=GOLD if (r, c) in hl else INK)
    pg.insert_text((x, y + rows * lead + 8),
                   "row 0 is the top single 1. Circle two numbers you must know by heart: C(11,2) = 55 and "
                   "C(11,3) = 165, both in row 11.", fontname=ITAL, fontsize=9.2, color=FGREY)
    return rows * lead + 26


def fig_subs(pg, x, y, w, k=2):
    """11 on the field in an oval, 7 on the bench, k arrows swapping pairs"""
    cx, cy, rx, ry = x + 136, y + 100, 116, 76
    pts = [(cx + rx * math.cos(math.radians(i * 360 / 11 - 90)), cy + ry * math.sin(math.radians(i * 360 / 11 - 90))) for i in range(11)]
    for i, (px, py) in enumerate(pts):
        pg.draw_circle(fitz.Point(px, py), 13, color=BLUE, fill=(0.90, 0.94, 1.0), width=1.1)
        pg.insert_text((px - 4, py + 4), str(i + 1), fontname=BODY, fontsize=8.4, color=INK)
    pg.draw_circle(fitz.Point(cx, cy), 0.8, color=FGREY)
    bx = x + 290
    for i in range(7):
        px, py = bx + (i % 4) * 34, y + 40 + (i // 4) * 34
        pg.draw_circle(fitz.Point(px, py), 12, color=GREEN, fill=(0.92, 0.97, 0.93), width=1.1)
        pg.insert_text((px - 3, py + 4), str(i + 12), fontname=BODY, fontsize=7.6, color=INK)
    for i in range(k):
        px, py = pts[i]
        tx, ty = bx + i * 34, y + 40
        pg.draw_line((px + 12, py), (tx - 14, ty), color=CORAL, width=1.5)
        pg.draw_circle(fitz.Point(tx - 14, ty), 2.4, color=CORAL, fill=CORAL, width=0)
    pg.insert_text((x, y + 2), "11 on the field", fontname=BOLD, fontsize=9.6, color=BLUE)
    pg.insert_text((bx, y + 4), "7 waiting", fontname=BOLD, fontsize=9.6, color=GREEN)
    pg.insert_text((bx - 6, y + 122), f"k = {k} go off, {k} come on", fontname=BOLD, fontsize=9.6, color=CORAL)
    return 200


def fig_stars(pg, x, y, w, n=2, k=4):
    """n dots and k-1 sticks in a row: the stars-and-bars picture"""
    r, gap = 9, 16
    h = 62
    seq = ["o"] * n + ["|"] * (k - 1)
    px = x + 14
    for s in seq:
        if s == "o":
            pg.draw_circle(fitz.Point(px + r, y + 22), r, color=GREEN, fill=(0.90, 0.96, 0.91), width=1.3)
            px += 2 * r + 10
        else:
            pg.draw_line((px + 3, y + 8), (px + 3, y + 36), color=CORAL, width=2.4)
            px += 12
    pg.insert_text((x + 14, y + 52), f"{n} free boys   {k-1} divider sticks -> they cut the row into {k} gaps",
                   fontname=BODY, fontsize=9.6, color=FGREY)
    return h


FIGS = {"grid3": fig_grid3, "ring": fig_ring, "line": fig_line_cells, "grid4": fig_grid4,
        "ladder": fig_ladder, "cuboid": fig_cuboid, "gaps": fig_gaps, "axis": fig_axis,
        "pascal": fig_pascal, "subs": fig_subs, "stars": fig_stars}


def render(book, blocks, do_finish=True):
    """blocks: p txt | rule txt | trap txt | try txt | note txt | h (num,title,sub) |
       fig name kwargs | tbl rows | cap txt | sp n"""
    for b in blocks:
        k = b[0]
        if k == "p":
            book.para(b[1])
        elif k == "i":
            book.para(b[1], font=ITAL, color=FGREY)
        elif k == "rule":
            book.rule(b[1])
        elif k == "trap":
            book.trap(b[1])
        elif k == "try":
            book.tryit(b[1])
        elif k == "note":
            book.note(b[1])
        elif k == "h":
            book.heading(*b[1])
        elif k == "fig":
            book.figure(b[1], **b[2])
        elif k == "tbl":
            book.table(b[1])
        elif k == "cap":
            book.caption(b[1])
        elif k == "ans":
            book.answer(b[1])
        elif k == "photo":
            book.photo(b[1], caption=b[2] if len(b) > 2 else None)
        elif k == "sp":
            book.y += b[1]
    return book.finish() if do_finish else book.doc
