"""Быстрый якорь: та же логика, что core.anchor, но компоненты через scipy."""
import numpy as np
from scipy import ndimage
from vision import core_legacy as core

STRUCT = np.ones((3, 3), dtype=bool)


def anchor_fast(a, red=40, thick=6):
    m = core.red_mask(a, red, thick)
    if not m.any():
        m = core.red_mask(a, red, 1)
    if not m.any():
        return None
    lab, ncomp = ndimage.label(m, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    best = None
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        size = int(sizes[i])
        if size <= 0:
            continue
        ys, xs = sl
        box_area = (ys.stop - ys.start) * (xs.stop - xs.start)
        score = size * size / float(box_area)
        if best is None or score > best[0]:
            best = (score, size, ys.start, ys.stop, xs.start, xs.stop)
    if best is None:
        return None
    _, size, y0, y1, x0, x1 = best
    return dict(n=size, cx=(x0 + x1 - 1) // 2, by=y1 - 1,
                box=(x0, y0, x1 - 1, y1 - 1), ncomp=int(ncomp))
