"""Универсальные замеры полос: маркеры, заливка, зона. Без Tk."""
import numpy as np
from analysis.barstats import stats
from vision import bar

DEF = dict(band_a="green", band_b="blue", marker="white", fill="blue",
           fill_side="left", frac=40, min_len=4, cols_frac=30, gap=2,
           align_tol=12, scan_first=60, fill_bright=50, fill_margin=30)


def params(p):
    q = dict(DEF)
    for k in DEF:
        if k in p:
            q[k] = p[k]
    return q


def bands_of(arr, q):
    out = {}
    for key in ("band_a", "band_b"):
        name = str(q.get(key) or "")
        if name in ("", "нет"):
            out[key] = None
            continue
        out[key] = bar.rows_band(bar.mask(arr, bar.PRESETS[name]),
                                 frac=int(q["frac"]) / 100.0,
                                 min_len=int(q["min_len"]))
    return out


def find_start(frames, q):
    need_b = str(q.get("band_b") or "") not in ("", "нет")
    for fr in [int(q["frac"])] + [f for f in (30, 20, 12, 8) if f < int(q["frac"])]:
        qq = dict(q, frac=fr)
        for i, im in enumerate(frames[:max(1, int(q["scan_first"]))]):
            b = bands_of(np.asarray(im), qq)
            if b["band_a"] and (b["band_b"] or not need_b):
                return i, b, fr
    return None, None, None


def _cols(m, frac):
    nz = np.nonzero(m.sum(0) >= max(1, int(m.shape[0] * frac)))[0]
    if not len(nz):
        return None
    return int(nz.min()), int(nz.max()) + 1


def scan(frames, p, dt=None, progress=None, times=None, acc=None):
    q = params(p)
    i0, b0, fr = find_start(frames, q)
    if i0 is None:
        return None
    q["frac"] = fr
    ya, yb = b0["band_a"], b0["band_b"]
    has_b = str(q.get("band_b") or "") not in ("", "нет")
    cf = int(q["cols_frac"]) / 100.0
    rows, miss = [], 0
    for i in range(i0 + 2, len(frames)):
        arr = np.asarray(frames[i])
        b = bands_of(arr, q)
        ya = b["band_a"] or ya
        yb = b["band_b"] or yb
        r = dict(i=i, t=(times[i] if times else (i * dt if dt else None)),
                 acc=(acc[i] if acc else None), bx=None, fx=None,
                 fillx=None, fs=None, fe=None, flen=0,
                 zl=None, zr=None, zl2=None, zr2=None, zlf=None, zrf=None)
        if ya:
            sub = arr[ya[0]:ya[1]]
            mk = bar.marker(bar.mask(sub, bar.PRESETS[q["marker"]]), gap=int(q["gap"]))
            r["bx"] = mk["x"] if mk else None
            mg = bar.mask(sub, bar.PRESETS[q["band_a"]])
            e = _cols(mg, cf)
            if e:
                r["zl"], r["zr"] = e
            full = mg.copy()
            for nm in ("red", "orange", "white"):
                full |= bar.mask(sub, bar.PRESETS[nm])
            e = _cols(full, cf)
            if e:
                r["zlf"], r["zrf"] = e
        if yb:
            sub = arr[yb[0]:yb[1]]
            mk = bar.marker(bar.mask(sub, bar.PRESETS[q["marker"]]), gap=int(q["gap"]))
            r["fx"] = mk["x"] if mk else None
            if has_b:
                e = _cols(bar.mask(sub, bar.PRESETS[q["band_b"]]), cf)
                if e:
                    r["zl2"], r["zr2"] = e
            rule = dict(bar.PRESETS[q["fill"]], bright_min=int(q["fill_bright"]),
                        dom_margin=int(q["fill_margin"]))
            e = _cols(bar.mask(sub, rule), 0.5)
            if e:
                r["fs"], r["fe"] = e
                r["flen"] = e[1] - e[0]
                r["fillx"] = float(e[1] if q["fill_side"] == "left" else e[0])
        miss = miss + 1 if (r["bx"] is None and r["fx"] is None) else 0
        if miss > 12:
            break
        rows.append(r)
        if progress and i % 50 == 0:
            progress(i, len(frames))
    return dict(start=i0, ya=ya, yb=yb, rows=rows, q=q)


def fill_probe(frames, res, q, samples=40):
    """Разброс края заливки по порогам яркости: у трека сигма около нуля."""
    yb = res.get("yb")
    if not yb:
        return []
    idx = [r["i"] for r in res["rows"]]
    if not idx:
        return []
    step = max(1, len(idx) // samples)
    out = []
    for bright in (40, 60, 80, 100, 120, 140, 160, 180, 200, 220):
        rule = dict(bar.PRESETS[q["fill"]], bright_min=bright,
                    dom_margin=int(q["fill_margin"]))
        xs, lens = [], []
        for i in idx[::step][:samples]:
            if i >= len(frames):
                continue
            sub = np.asarray(frames[i])[yb[0]:yb[1]]
            e = _cols(bar.mask(sub, rule), 0.5)
            if e:
                xs.append(float(e[1]))
                lens.append(e[1] - e[0])
        if len(xs) >= 5:
            out.append((bright, float(np.std(xs)), int(np.median(lens)), len(xs)))
    return out


def tune_fill(frames, res, q, samples=40):
    pr = fill_probe(frames, res, q, samples)
    if not pr:
        return None
    best = max(pr, key=lambda t: t[1])
    return (best[1], best[0], best[3])
