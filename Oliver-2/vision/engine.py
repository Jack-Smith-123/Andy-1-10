import time

import numpy as np

from vision import legacy
from vision.blobs import components, dense3
from vision.masks import mask_for


def roi_of(cx, by, p, w, h):
    rw, up, down = int(p["rw"]), int(p["up"]), int(p["down"])
    x0, x1 = cx - rw, cx + rw + 1
    y0, y1 = by - up, by + down + 1
    clip = x0 < 0 or y0 < 0 or x1 > w or y1 > h
    return max(0, x0), max(0, y0), min(w, x1), min(h, y1), clip


def _new(im, p):
    t0 = time.perf_counter()
    arr = np.asarray(im)
    h, w = arr.shape[:2]
    cache = [None]
    red = mask_for(arr, cache, p, "red")
    n = int(red.sum())
    comps = components(red, int(p.get("min_red", 15)))
    if not comps:
        return None
    x0, y0, x1, y1 = comps[0]["box"]
    cx, by = (x0 + x1) // 2, y1 - 1
    rx0, ry0, rx1, ry1, clip = roi_of(cx, by, p, w, h)
    white = mask_for(arr, cache, p, "white")
    sub = white[ry0:ry1, rx0:rx1]
    total = int(sub.sum())
    blob = int(dense3(sub).max()) if sub.size else 0
    bite = total < int(p["min_total"]) or blob < int(p["min_blob"])
    conf = min(1.0, n / 60.0) * (0.5 if clip else 1.0)
    return {"engine": "new", "arr": arr, "n": n, "ncomp": len(comps),
            "box": (x0, y0, x1, y1), "cx": cx, "by": by,
            "roi": (rx0, ry0, rx1, ry1), "clip": clip,
            "total": total, "blob": blob, "bite": bool(bite), "conf": round(conf, 2),
            "ms": (time.perf_counter() - t0) * 1000.0}


def analyze(im, cfg):
    p = cfg["detector"]
    eng = p.get("engine", "legacy")
    if eng == "legacy":
        return legacy.analyze(im, p)
    r = _new(im, p)
    if eng == "both":
        old = legacy.analyze(im, p)
        if r is not None:
            r["legacy"] = old
        return r if r is not None else old
    return r
