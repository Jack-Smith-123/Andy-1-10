"""OLIVER-VERIFY v1.2 — признак мини-игры: широкая зелёная полоса.
Чистая функция над кадром RGB (numpy). Без Tk, без X11, без ввода.
Пороги снаружи: дефолты [ГИП], замер — tools/verify.py.
Строки ищем по АБСОЛЮТНОМУ числу зелёных пикселей, не по доле кадра:
вживую кадр широкий, и доля не работает.
"""
import numpy as np
from vision import bar

def band(arr, min_row=40, min_h=4, min_w=60, max_w=0, max_h=0):
    a = np.asarray(arr, dtype=np.int16)
    m = bar.mask(a, bar.PRESETS["green"])
    counts = m.sum(1)
    rows_max = int(counts.max()) if counts.size else 0
    best, run, start = None, 0, 0
    for i, ok in enumerate(counts >= int(min_row)):
        if ok:
            if run == 0:
                start = i
            run += 1
            if best is None or run > best[1] - best[0]:
                best = (start, i + 1)
        else:
            run = 0
    if best is None or (best[1] - best[0]) < int(min_h) \
            or (int(max_h) > 0 and (best[1] - best[0]) > int(max_h)):
        return dict(found=False, h=0, w=0, n=0, rows_max=rows_max)
    y0, y1 = best
    sub = m[y0:y1]
    cols = sub.sum(0)
    nz = np.nonzero(cols >= max(1, int((y1 - y0) * 0.3)))[0]
    if not len(nz):
        return dict(found=False, h=y1 - y0, w=0, n=int(sub.sum()), rows_max=rows_max)
    x0, x1 = int(nz.min()), int(nz.max()) + 1
    w, n = x1 - x0, int(sub.sum())
    return dict(found=(w >= int(min_w) and (int(max_w) <= 0 or w <= int(max_w))),
                h=y1 - y0, w=w, n=n,
                y0=int(y0), y1=int(y1), x0=x0, x1=x1, rows_max=rows_max)
