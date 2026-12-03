"""MARS-CAST v1 — детектор каст-бара моба по кадру (DRY, replay).
Каст-бар = рейка с красным заполнением + серая основа + кружок-иконка слева,
появляется НАД мобом только во время каста (~1–3 с).
Правила заморожены 2026-12-03 по 4 кадрам cast_02..05 + 5 негативам:
- S-маска (R>150, G<70, B<35) + UI-маска + исключение своей рейки игрока
- компоненты S: w 30..70, h 4..20, asp>=2.5, fill>=0.15
- серая рейка GR (размах<40, min>60) >=100 px в bbox+4
- склейка двух полос с тем же x и зазором<=6 px -> один каст-бар
Иконка слева — bonus-признак, НЕ обязательный для решения.
Запуск: venv/bin/python -m mars.cast --png shots/cast_02.png
Гейт:   venv/bin/python -m mars.cast --selftest
"""
import argparse
import json
import os
import sys
import numpy as np
from PIL import Image
MARS_CAST_V1 = "MARS-CAST v1"
CAST_SELFTEST_FIX_V1 = "selftest fixture: gray rail first, red on top"
OWN_BAR = (399, 522, 625, 576)
def read_castbar(im):
    H, W = im.shape[:2]
    ui = np.ones((H, W), dtype=bool)
    ui[:80, :] = False
    ui[H-80:, :] = False
    ui[H-200:, W-200:] = False
    R = im[:, :, 0].astype(int); G = im[:, :, 1].astype(int); B = im[:, :, 2].astype(int)
    S = (R > 150) & (G < 70) & (B < 35) & ui
    S[OWN_BAR[1]:OWN_BAR[3], OWN_BAR[0]:OWN_BAR[2]] = False
    GR = (np.maximum(np.maximum(R, G), B) - np.minimum(np.minimum(R, G), B) < 40) & (np.minimum(np.minimum(R, G), B) > 60)
    comps = []
    ys, xs = np.nonzero(S)
    pts = set(zip(ys.tolist(), xs.tolist()))
    while pts:
        stack = [pts.pop()]
        comp = []
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q = (y + dy, x + dx)
                    if q in pts:
                        pts.remove(q)
                        stack.append(q)
        cy = [c[0] for c in comp]; cx = [c[1] for c in comp]
        comps.append((len(comp), min(cx), min(cy), max(cx), max(cy)))
    strips = []
    for sz, x0, y0, x1, y1 in comps:
        w = x1 - x0 + 1; h = y1 - y0 + 1
        if not (30 <= w <= 70 and 4 <= h <= 20 and w / float(h) >= 2.5):
            continue
        if sz / float(w * h) < 0.15:
            continue
        ex0 = max(0, x0 - 4); ey0 = max(0, y0 - 4)
        ex1 = min(W, x1 + 5); ey1 = min(H, y1 + 5)
        gr = int(GR[ey0:ey1, ex0:ex1].sum())
        if gr < 100:
            continue
        strips.append([x0, y0, x1, y1, sz, gr])
    merged = []
    used = [False] * len(strips)
    for i, a in enumerate(strips):
        if used[i]:
            continue
        box = [a[0], a[1], a[2], a[3]]
        used[i] = True
        for k, b in enumerate(strips):
            if used[k] or k == i:
                continue
            if abs(a[0] - b[0]) <= 6 and abs(a[2] - b[2]) <= 6 and -2 <= (b[1] - a[3]) <= 6:
                box[1] = min(box[1], b[1])
                box[3] = max(box[3], b[3])
                used[k] = True
        merged.append(box)
    boxes = []
    icon_count = 0
    for box in merged:
        x0, y0, x1, y1 = box
        w = x1 - x0 + 1; h = y1 - y0 + 1
        cy = (y0 + y1) // 2
        ix0 = max(0, x0 - 80); ix1 = max(0, x0 - 30)
        iy0 = max(0, cy - 12); iy1 = min(H, cy + 13)
        isx = int(S[iy0:iy1, ix0:ix1].sum())
        igr = int(GR[iy0:iy1, ix0:ix1].sum())
        has_icon = isx >= 10 and igr >= 20
        if has_icon:
            icon_count += 1
        boxes.append({"bbox": (x0, y0, x1, y1), "w": w, "h": h,
                      "icon_s": isx, "icon_gr": igr, "has_icon": bool(has_icon)})
    return {"castbar_present": len(merged) >= 1, "count": len(merged),
            "icon_count": icon_count, "boxes": boxes}
def selftest():
    c = []
    red = np.zeros((8, 8, 3), np.uint8); red[:, :] = (200, 30, 30)
    gray = np.zeros((8, 8, 3), np.uint8); gray[:, :] = (100, 100, 100)
    c.append(("s_mask_on_red", bool(((red[:, :, 0] > 150) & (red[:, :, 1] < 70) & (red[:, :, 2] < 35)).all())))
    c.append(("s_mask_off_gray", not bool(((gray[:, :, 0] > 150) & (gray[:, :, 1] < 70) & (gray[:, :, 2] < 35)).any())))
    c.append(("gr_mask_on_gray", bool(((np.maximum(np.maximum(gray[:, :, 0], gray[:, :, 1]), gray[:, :, 2]) - np.minimum(np.minimum(gray[:, :, 0], gray[:, :, 1]), gray[:, :, 2]) < 40) & (np.minimum(np.minimum(gray[:, :, 0], gray[:, :, 1]), gray[:, :, 2]) > 60)).all())))
    im = np.zeros((768, 1024, 3), np.uint8)
    im[296:316, 396:464] = np.maximum(im[296:316, 396:464], 130)
    im[300:312, 400:460] = (200, 40, 30)
    st = read_castbar(im)
    c.append(("synth_positive", st["castbar_present"] is True))
    c.append(("synth_empty", read_castbar(np.zeros((768, 1024, 3), np.uint8))["castbar_present"] is False))
    own = np.zeros((768, 1024, 3), np.uint8)
    own[OWN_BAR[1]:OWN_BAR[3], OWN_BAR[0]:OWN_BAR[2]] = (200, 40, 30)
    c.append(("own_bar_ignored", read_castbar(own)["castbar_present"] is False))
    c.append(("no_crash_on_small", read_castbar(np.zeros((100, 100, 3), np.uint8))["castbar_present"] is False))
    c.append(("ui_top_ignored", read_castbar(np.tile(np.uint8([200, 40, 30]), (60, 1024, 1)))["castbar_present"] is False))
    ok = True
    for n, res in c:
        print(("ok " if res else "FAIL ") + n)
        ok = ok and res
    if not ok:
        print("SELFTEST FAILED"); sys.exit(1)
    print("SELFTEST OK")
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(); return
    if not a.png:
        print("нужен --png"); sys.exit(1)
    im = np.array(Image.open(a.png).convert("RGB"))
    print(json.dumps(read_castbar(im), ensure_ascii=False))
if __name__ == "__main__":
    main()
