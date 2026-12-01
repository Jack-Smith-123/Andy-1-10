"""HSV-замеры любой области: статистика, гистограммы, зазоры между группами."""
import numpy as np
from vision import bar as vbar
from vision.hsv import rgb_to_hsv

AXES = (("h", "тон H, град", 360.0), ("s", "насыщ S, %", 100.0), ("v", "яркость V", 255.0))
REGIONS = ("весь кадр", "окно поплавка", "bbox красного", "свой прямоугольник")
FILTERS = ("нет", "white", "red", "green", "blue", "orange")
SPARK = "▁▂▃▄▅▆▇█"


def region_box(kind, shape, res, rect):
    h, w = shape[:2]
    if kind == "окно поплавка" and res and res.get("roi"):
        x0, y0, x1, y1 = res["roi"]
    elif kind == "bbox красного" and res and res.get("box"):
        x0, y0, x1, y1 = res["box"]
    elif kind == "свой прямоугольник":
        x0, y0, rw, rh = rect
        x1, y1 = x0 + rw, y0 + rh
    else:
        x0, y0, x1, y1 = 0, 0, w, h
    x0 = max(0, min(int(x0), w - 1))
    y0 = max(0, min(int(y0), h - 1))
    x1 = max(x0 + 1, min(int(x1), w))
    y1 = max(y0 + 1, min(int(y1), h))
    return x0, y0, x1, y1


def sample(arr, box, filt):
    x0, y0, x1, y1 = box
    sub = np.asarray(arr)[y0:y1, x0:x1]
    h, s, v = rgb_to_hsv(sub)
    if filt and filt != "нет":
        m = vbar.mask(sub, vbar.PRESETS[filt])
        return h[m], s[m], v[m]
    return h.ravel(), s.ravel(), v.ravel()


def circ(h):
    if h.size == 0:
        return 0.0
    r = np.deg2rad(h)
    return float(np.rad2deg(np.arctan2(np.sin(r).mean(), np.cos(r).mean())) % 360.0)


def lin(x):
    if x.size == 0:
        return None
    q = np.percentile(x, [5, 25, 50, 75, 95])
    return dict(n=int(x.size), lo=float(x.min()), p5=float(q[0]), p25=float(q[1]),
                med=float(q[2]), p75=float(q[3]), p95=float(q[4]),
                hi=float(x.max()), sd=float(x.std()))


def hist(x, full, bins=18):
    if x.size == 0:
        return [0] * bins
    c, _ = np.histogram(x, bins=bins, range=(0.0, full))
    m = int(c.max()) or 1
    return [int(round(7.0 * v / m)) for v in c]


def spark(hs):
    return "".join(SPARK[max(0, min(7, int(v)))] for v in hs)


def measure(arr, box, filt):
    hs, ss, vs = sample(arr, box, filt)
    c = circ(hs)
    un = (hs - c + 180.0) % 360.0 - 180.0
    out = dict(n=int(hs.size), box=box, filt=filt, h=lin(un), s=lin(ss), v=lin(vs))
    out["hc"] = c
    out["hist"] = dict(h=hist((un + 180.0), 360.0),
                                    s=hist(ss, 100.0), v=hist(vs, 255.0))
    return out

def report(ms, title):
    L = []
    A = L.append
    A("=== HSV: %s ===" % title)
    ok = [m for m in ms if m["n"] > 0]
    if not ok:
        A("пикселей нет — область или фильтр пусты")
        return L
    A("кадров %d · пикселей %d · область %s · фильтр %s"
      % (len(ok), sum(m["n"] for m in ok), ok[0]["box"], ok[0]["filt"]))
    hc = circ(np.array([m["hc"] for m in ok]))
    lo = float(np.median([m["h"]["p5"] for m in ok]))
    hi = float(np.median([m["h"]["p95"] for m in ok]))
    A("тон H:      центр %.0f град   5..95%% = %+.0f..%+.0f   допуск ±%.0f"
      % (hc, lo, hi, max(1.0, (hi - lo) / 2.0)))
    for k, name in (("s", "насыщ S"), ("v", "яркость V")):
        a = [m[k] for m in ok]
        A("%s: min %.0f  p5 %.0f  p25 %.0f  мед %.0f  p75 %.0f  p95 %.0f  max %.0f"
          % (name.ljust(11), min(x["lo"] for x in a),
             float(np.median([x["p5"] for x in a])),
             float(np.median([x["p25"] for x in a])),
             float(np.median([x["med"] for x in a])),
             float(np.median([x["p75"] for x in a])),
             float(np.median([x["p95"] for x in a])),
             max(x["hi"] for x in a)))
    A("гистограммы (18 корзин):")
    for k, name in (("h", "H"), ("s", "S"), ("v", "V")):
        agg = np.mean(np.array([m["hist"][k] for m in ok]), axis=0)
        A("  %s  %s" % (name, spark(agg)))
    return L


def group(ms):
    ok = [m for m in ms if m["n"] > 0]
    if not ok:
        return None
    out = dict(sets=len(ok), px=sum(m["n"] for m in ok))
    out["hc"] = circ(np.array([m["hc"] for m in ok]))
    out["htol"] = float(np.median([(m["h"]["p95"] - m["h"]["p5"]) / 2.0 for m in ok]))
    for k in ("s", "v"):
        out[k] = dict(lo=min(m[k]["p5"] for m in ok),
                      med=float(np.median([m[k]["med"] for m in ok])),
                      hi=max(m[k]["p95"] for m in ok))
    return out


def compare(groups):
    L = []
    A = L.append
    A("=== ЗАЗОРЫ МЕЖДУ ГРУППАМИ (5..95 перцентили) ===")
    for name, g in groups.items():
        if not g:
            A("  %-10s нет данных" % name)
            continue
        A("  %-10s наборов %d · H %.0f±%.0f · S %.0f..%.0f (мед %.0f) · V %.0f..%.0f (мед %.0f)"
          % (name, g["sets"], g["hc"], g["htol"], g["s"]["lo"], g["s"]["hi"],
             g["s"]["med"], g["v"]["lo"], g["v"]["hi"], g["v"]["med"]))
    ks = [k for k in groups if groups[k]]
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            a, b = ks[i], ks[j]
            for ax, nm in (("s", "S"), ("v", "V")):
                g1 = groups[a][ax]["lo"] - groups[b][ax]["hi"]
                g2 = groups[b][ax]["lo"] - groups[a][ax]["hi"]
                best = max(g1, g2)
                who = ("%s выше %s" % (a, b)) if g1 >= g2 else ("%s выше %s" % (b, a))
                A("  %s по %s: зазор %+.0f  (%s)" % (a + "/" + b, nm, best, who))
    return L
