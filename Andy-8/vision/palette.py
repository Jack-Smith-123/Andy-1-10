"""Универсальная палитра: кластеры цвета, геометрия, правила-кандидаты."""
import numpy as np
from scipy import ndimage
from vision.hsv import rgb_to_hsv

HB, SB, VB = 15.0, 25.0, 64.0
GRAY_S = 12.0


def circ(h):
    if h.size == 0:
        return 0.0
    r = np.deg2rad(h)
    return float(np.rad2deg(np.arctan2(np.sin(r).mean(), np.cos(r).mean())) % 360.0)


def pct(x):
    if x.size == 0:
        return (0, 0, 0)
    q = np.percentile(x, [5, 50, 95])
    return (int(round(q[0])), int(round(q[1])), int(round(q[2])))


def describe(a, H, S, V, m, n, total):
    px = a[m]
    r, g, b = [int(np.median(px[:, k])) for k in range(3)]
    hs, ss, vs = H[m], S[m], V[m]
    cen = circ(hs)
    un = (hs - cen + 180.0) % 360.0 - 180.0
    tol = max(2.0, (float(np.percentile(un, 95)) - float(np.percentile(un, 5))) / 2.0)
    lab, nc = ndimage.label(m)
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    big = int(sizes.argmax())
    ys, xs = np.nonzero(lab == big)
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    area = max(1, (box[2] - box[0]) * (box[3] - box[1]))
    sp, vp = pct(ss), pct(vs)
    return dict(n=n, frac=round(100.0 * n / total, 2), rgb=(r, g, b),
                hue=round(cen, 1), hue_tol=int(round(tol)),
                gray=bool(sp[1] < GRAY_S), s=sp, v=vp,
                blobs=int(nc), blob=int(sizes[big]), box=box,
                cx=round(float(xs.mean()), 1), cy=round(float(ys.mean()), 1),
                compact=round(float(sizes[big]) / area, 2))


def analyze(arr, min_frac=0.2, top=14, box=None):
    a = np.asarray(arr, dtype=np.int16)
    if box:
        x0, y0, x1, y1 = box
        a = a[y0:y1, x0:x1]
    H, S, V = rgb_to_hsv(a)
    total = a.shape[0] * a.shape[1]
    gray = S < GRAY_S
    hh = np.where(gray, -1, np.floor(H / HB)).astype(np.int32)
    ss = np.where(gray, -1, np.floor(S / SB)).astype(np.int32)
    vv = np.floor(V / VB).astype(np.int32)
    key = (hh + 1) * 100 + (ss + 1) * 10 + vv
    uniq, cnt = np.unique(key.ravel(), return_counts=True)
    order = np.argsort(-cnt)
    out = []
    for i in order:
        c = int(cnt[i])
        if len(out) >= top or 100.0 * c / total < min_frac:
            continue
        out.append(describe(a, H, S, V, key == uniq[i], c, total))
    return dict(size=(a.shape[1], a.shape[0]), total=total, box=box, cells=out)

def rules(c):
    r, g, b = c["rgb"]
    L = []
    mx, mn = max(r, g, b), min(r, g, b)
    dom = "R" if r == mx else ("G" if g == mx else "B")
    if c["gray"]:
        L.append("HSV бесцветный: sat 0..%d  val %d..%d"                 % (max(GRAY_S, c["s"][2]), c["v"][0], c["v"][2]))
    else:
        L.append("HSV hue=%d tol=%d  sat %d..%d  val %d..%d"                 % (int(round(c["hue"])) % 360, c["hue_tol"],
                    c["s"][0], c["s"][2], c["v"][0], c["v"][2]))
    L.append("RGB мед=%d,%d,%d  разброс=%d  доминанта=%s"             % (r, g, b, mx - mn, dom))
    if mx - mn > 30:
        mid = sorted([r, g, b])[1]
        L.append("порог доминанты: %s − прочие > %d" % (dom, max(10, mx - mid)))
    else:
        L.append("нейтральность: (max−min)*%d < max" % max(2, int(mx / max(1, mx - mn))))
    return L


def report(res, title):
    L = []
    A = L.append
    A("=== ПАЛИТРА: %s ===" % title)
    A("кадр %dx%d = %d px · область %s · кластеров %d"
      % (res["size"][0], res["size"][1], res["total"], res["box"] or "весь кадр",
         len(res["cells"])))
    A("  #   доля%     px   RGB мед      H±tol   S 5/мед/95   V 5/мед/95  пятен  blob  компл  bbox")
    for i, c in enumerate(res["cells"], 1):
        A("  %2d  %6.2f  %6d  %3d,%3d,%3d  %3d±%-3d  %3d/%3d/%3d  %3d/%3d/%3d  %5d %5d  %.2f  %s"
          % (i, c["frac"], c["n"], c["rgb"][0], c["rgb"][1], c["rgb"][2],
             int(round(c["hue"])), c["hue_tol"],
             c["s"][0], c["s"][1], c["s"][2], c["v"][0], c["v"][1], c["v"][2],
             c["blobs"], c["blob"], c["compact"], c["box"]))
        A("      центр пятна (%.0f, %.0f)%s" % (c["cx"], c["cy"],
          "  БЕСЦВЕТНЫЙ" if c["gray"] else ""))
        for t in rules(c):
            A("      " + t)
    return L
