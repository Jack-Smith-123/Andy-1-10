"""OLIVER-SCAN v1: список красных кандидатов (ранжированы по плотности).
Нужен для SEARCH: детектор-claсsic отдаёт один якорь (дерево), а поплавок
меньше и теряется. Здесь возвращаем ВСЕ пятна с замером белого, чтобы
цикл мог выбрать покоящийся поплавок (calm) внутри коридора.
Пороги НЕ меняем: берём те же замороженные параметры и core.measure.
"""
import numpy as np
from scipy import ndimage
from vision import core_legacy as core
from vision import legacy

STRUCT = np.ones((3, 3), bool)

def candidates(im, cfg, limit=8):
    p = legacy.params(cfg.get("detector", {}))
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    m = core.red_mask(a, p["red"], p.get("thick", 6))
    if not m.any():
        m = core.red_mask(a, p["red"], 1)
    if not m.any():
        return []
    lab, n = ndimage.label(m, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    comps = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        size = int(sizes[i])
        if size <= 0:
            continue
        ys, xs = sl
        area = (ys.stop - ys.start) * (xs.stop - xs.start)
        comps.append((size * size / float(area), size, ys, xs))
    comps.sort(key=lambda t: -t[0])
    out = []
    for score, size, ys, xs in comps[:limit]:
        an = dict(n=size, cx=(xs.start + xs.stop - 1) // 2, by=ys.stop - 1,
                  box=(xs.start, ys.start, xs.stop - 1, ys.stop - 1), ncomp=int(n))
        r = core.measure(a, an, p)
        r.update(an)
        r["score"] = score
        out.append(r)
    return out
