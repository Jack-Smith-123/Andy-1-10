import numpy as np


def roi_map(a, roi, p):
    x0, y0, x1, y1 = roi
    sub = a[y0:y1, x0:x1]
    if not sub.size:
        return ["    (пусто)"]
    mx, mn = sub.max(2), sub.min(2)
    out = []
    for j in range(sub.shape[0]):
        row = ""
        for i in range(sub.shape[1]):
            m, s = int(mx[j, i]), int(mx[j, i] - mn[j, i])
            if m > p["bright"] and s * p["neutral"] < m:
                row += "#"
            elif m > p["bright"]:
                row += "+"
            elif m > p["bright"] * 0.6:
                row += "-"
            else:
                row += "."
        out.append("    " + row)
    return out


def white_candidates(a, p, limit=8):
    """Яркие почти-нейтральные пиксели и при каких neutral они прошли бы."""
    mx, mn = a.max(2), a.min(2)
    sp = mx - mn
    ys, xs = np.nonzero((mx > 150) & (sp * 3 < mx))
    if len(ys) == 0:
        return []
    score = mx[ys, xs].astype(np.int32) - sp[ys, xs].astype(np.int32) * 4
    out = []
    for i in np.argsort(-score)[:limit]:
        y, x = int(ys[i]), int(xs[i])
        m, s = int(mx[y, x]), int(sp[y, x])
        ok = [n for n in (3, 4, 5, 6, 8, 10) if s * n < m and m > p["bright"]]
        out.append((x, y, tuple(int(v) for v in a[y, x]), m, s, ok))
    return out
