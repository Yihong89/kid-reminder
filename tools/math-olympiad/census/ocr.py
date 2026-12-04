import sys, os, re, json, subprocess, tempfile
sys.path.insert(0, "/Users/robot/kidreminder/tools/math-olympiad")
import pymupdf
from crop_questions import badge_rows
TESS = "/opt/homebrew/bin/tesseract"
PDF = {"D1": "/tmp/aoshu/blank.pdf", "D2": "/tmp/aoshu2/blank.pdf", "D3": "/tmp/aoshu3/blank.pdf"}

def ocr(pm):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        pm.save(f.name)
        out = subprocess.run([TESS, f.name, "stdout", "-l", "eng", "--psm", "6"],
                             capture_output=True, text=True).stdout
    os.unlink(f.name)
    return out

res = {}
for day, p in PDF.items():
    d = pymupdf.open(p)
    flat = [(i, y) for i in range(d.page_count) for y in badge_rows(d[i])]
    rows = []
    for k, (pi, y) in enumerate(flat):
        n = k + 1
        nxt = flat[k + 1] if k + 1 < len(flat) else None
        segs = [(pi, y - 2, (nxt[1] - 6) if (nxt and nxt[0] == pi) else d[pi].rect.height - 4)]
        if nxt and nxt[0] != pi:                       # 跨页：把续页顶部也算进来
            segs.append((nxt[0], 0.0, nxt[1] - 6))
        txt = ""
        for (spi, y0, y1) in segs:
            pg = d[spi]
            pm = pg.get_pixmap(dpi=300, clip=pymupdf.Rect(46, y0, pg.rect.width - 6, y1))
            txt += " " + ocr(pm)
        t = re.sub(r"\s+", " ", txt).strip()
        t = t.replace("(4分)", "").replace("(4分)", "").strip()
        has_a = re.search(r"\bA[\.\·]\s*\S", t) is not None
        has_b = re.search(r"\bB[\.\·]\s*\S", t) is not None
        rows.append({"n": n, "mcq": bool(has_a and has_b), "text": t[:400]})
    res[day] = rows
    print(f"{day}: {len(rows)} 题，OCR 判为选择 {sum(r['mcq'] for r in rows)} 道，填空 {sum(not r['mcq'] for r in rows)} 道")
json.dump(res, open("/tmp/census/ocr.json", "w"), ensure_ascii=False, indent=1)
