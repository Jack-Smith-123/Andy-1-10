"""Универсальное чтение полос: маркер, заполнение, границы зоны. Без Tk."""
import numpy as np

PRESETS = {
    "white":  {"bright_min": 160, "spread_max": 60, "dom": "none"},
    "green":  {"bright_min": 50, "dom": "g", "dom_margin": 30},
    "blue":   {"bright_min": 50, "dom": "b", "dom_margin": 30},
    "red":    {"bright_min": 50, "dom": "r", "dom_margin": 40},
    "orange": {"bright_min": 120, "dom": "r", "dom_margin": 60},
}


def mask(arr, rule):
    a = np.asarray(arr, dtype=np.int16)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    m = mx >= int(rule.get("bright_min", 0))
    sm = int(rule.get("spread_max", 255))
    if sm < 255:
        m &= (mx - mn) <= sm
    k = int(rule.get("dom_margin", 25))
    dom = rule.get("dom", "none")
    if dom == "r":
        m &= (R - G > k) & (R - B > k)
    elif dom == "g":
        m &= (G - R > k) & (G - B > k)
    elif dom == "b":
        m &= (B - R > k) & (B - G > k)
    return m


def rows_band(m, frac=0.4, min_len=4):
    counts = m.sum(1)
    need = max(3, int(m.shape[1] * frac))
    best, run, start = None, 0, 0
    for i, v in enumerate(counts >= need):
        if v:
            if run == 0:
                start = i
            run += 1
            if best is None or run > best[1] - best[0]:
                best = (start, i + 1)
        else:
            run = 0
    if best is None or best[1] - best[0] < min_len:
        return None
    return best


def cols_extent(m, frac=0.3):
    counts = m.sum(0)
    nz = np.nonzero(counts >= max(1, int(m.shape[0] * frac)))[0]
    if not len(nz):
        return None
    return int(nz.min()), int(nz.max()) + 1


def marker(m, gap=2):
    """Центроид САМОГО КРУПНОГО пятна по X. Если в полосе два белых объекта —
    берём тот, где больше пикселей, а не середину между ними."""
    c = m.sum(0)
    if c.sum() <= 0:
        return None
    nz = [int(x) for x in np.nonzero(c)[0]]
    groups, start, prev = [], nz[0], nz[0]
    for x in nz[1:]:
        if x - prev > gap:
            groups.append((start, prev))
            start = x
        prev = x
    groups.append((start, prev))
    a, b = max(groups, key=lambda g: int(c[g[0]:g[1] + 1].sum()))
    seg = c[a:b + 1].astype(np.float64)
    xs = np.arange(a, b + 1)
    return {"x": float((seg * xs).sum() / seg.sum()), "n": int(seg.sum()),
            "left": a, "right": b + 1, "groups": len(groups)}


def fill(m, side="left", frac=0.5):
    nz = np.nonzero(m.sum(0) >= max(1, int(m.shape[0] * frac)))[0]
    if not len(nz):
        return {"x": 0.0, "len": 0, "n": 0}
    end, start = int(nz.max()) + 1, int(nz.min())
    return {"x": float(end if side == "left" else start), "n": int(m.sum()),
            "len": end if side == "left" else m.shape[1] - start}


def read(arr, roi, rule, mode="marker", side="left"):
    x, y, w, h = roi
    sub = np.asarray(arr)[y:y + h, x:x + w]
    m = mask(sub, PRESETS.get(rule, rule) if isinstance(rule, str) else rule)
    return marker(m) if mode == "marker" else fill(m, side)
