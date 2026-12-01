"""OLIVER-SCAN v3: кандидаты-поплавки, дёшево и без UI.
Белая маска ОДИН раз на кадр. Размер по эталону n~4..80 (деревья/листва отсекаются).
Исключаем UI-полосы: верх HUD, низ скилл-бар, левый HP — там не бывает нашего поплавка.
Сортировка: calm (есть белое) первыми. Пороги клёва НЕ меняем.
"""
import numpy as np
from scipy import ndimage
from vision import core_legacy as core
from vision import legacy
from vision.blobs import dense3
STRUCT = np.ones((3, 3), bool)
def candidates(im, cfg, limit=60):
    p = legacy.params(cfg.get("detector", {}))
    sc = cfg.get("scan", {})
    max_n = int(sc.get("max_n", 80)); min_n = int(sc.get("min_n", 4))
    ex = sc.get("exclude", {})
    top = float(ex.get("top", 0.10)); bot = float(ex.get("bottom", 0.90))
    hp_x = float(ex.get("hp_x", 0.22)); hp_y = float(ex.get("hp_y", 0.88))
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    h, w = a.shape[:2]
    m = core.red_mask(a, p["red"], p.get("thick", 6))
    if not m.any():
        m = core.red_mask(a, p["red"], 1)
    if not m.any():
        return []
    lab, n = ndimage.label(m, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    wm = core.white(a, p["bright"], p["neutral"])
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        size = int(sizes[i])
        if size < min_n or size > max_n:
            continue
        ys, xs = sl
        cy = (ys.start + ys.stop - 1) / 2.0 / h
        cx = (xs.start + xs.stop - 1) / 2.0 / w
        if cy < top or cy > bot:
            continue
        if cx < hp_x and cy > hp_y:
            continue
        an = dict(n=size, cx=(xs.start + xs.stop - 1) // 2, by=ys.stop - 1,
                  box=(xs.start, ys.start, xs.stop - 1, ys.stop - 1), ncomp=int(n))
        x0, y0, x1, y1 = core.roi_box(an, p, h, w)
        sub = wm[y0:y1, x0:x1]
        total = int(sub.sum())
        blob = int(dense3(sub).max()) if sub.size else 0
        bite = (total < p["min_total"] or blob < p["min_blob"])
        clip = (x0 == 0 or y0 == 0 or x1 == w or y1 == h)
        r = dict(an)
        r.update(total=total, blob=blob, bite=bite, roi=(x0, y0, x1, y1), clip=clip)
        out.append(r)
    out.sort(key=lambda c: (bool(c["bite"]), -c["n"]))
    return out[:limit]
