"""Универсальные замеры полос: маркеры, заливка, зона, физика. Без Tk."""
import numpy as np
from vision import bar

DEF = dict(band_a="green", band_b="blue", marker="white", fill="blue",
           fill_side="left", frac=40, min_len=4, cols_frac=30, gap=2,
           align_tol=12, scan_first=60)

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
    for i, im in enumerate(frames[:max(1, int(q["scan_first"]))]):
        b = bands_of(np.asarray(im), q)
        if b["band_a"] and (b["band_b"] or not q.get("band_b")):
            return i, b
    return None, None

def scan(frames, p, dt=None, progress=None):
    q = params(p)
    i0, b0 = find_start(frames, q)
    if i0 is None:
        return None
    ya, yb = b0["band_a"], b0["band_b"]
    rows, miss = [], 0
    for i in range(i0, len(frames)):
        arr = np.asarray(frames[i])
        b = bands_of(arr, q)
        ya = b["band_a"] or ya
        yb = b["band_b"] or yb
        bx = fx = fillx = zl = zr = None
        if ya:
            sub = arr[ya[0]:ya[1]]
            mk = bar.marker(bar.mask(sub, bar.PRESETS[q["marker"]]), gap=int(q["gap"]))
            bx = mk["x"] if mk else None
            ext = bar.cols_extent(bar.mask(sub, bar.PRESETS[q["band_a"]]),
                                  frac=int(q["cols_frac"]) / 100.0)
            if ext:
                zl, zr = ext
        if yb:
            sub = arr[yb[0]:yb[1]]
            mk = bar.marker(bar.mask(sub, bar.PRESETS[q["marker"]]), gap=int(q["gap"]))
            fx = mk["x"] if mk else None
            fl = bar.fill(bar.mask(sub, bar.PRESETS[q["fill"]]), side=q["fill_side"])
            fillx = fl["x"] if fl["len"] else None
        miss = miss + 1 if (bx is None and fx is None) else 0
        if miss > 12:
            break
        rows.append(dict(i=i, t=(i * dt if dt else None), bx=bx, fx=fx,
                         fillx=fillx, zl=zl, zr=zr))
        if progress and i % 50 == 0:
            progress(i, len(frames))
    return dict(start=i0, ya=ya, yb=yb, rows=rows, q=q)

def _m(x):
    return round(float(np.mean(x)), 2) if len(x) else None

def _runs(deltas, minlen=4):
    out, cur, sign = [], [], 0
    for d in deltas:
        s = 1 if d > 0.05 else (-1 if d < -0.05 else 0)
        if s != sign:
            if len(cur) >= minlen:
                out.append((sign, cur))
            cur, sign = [], s
        if s:
            cur.append(d)
    if len(cur) >= minlen:
        out.append((sign, cur))
    return out

def stats(res, dt):
    rows = res["rows"]
    good = [r for r in rows if r["bx"] is not None and r["fx"] is not None]
    tol = int(res["q"]["align_tol"])
    zl = [r["zl"] for r in rows if r["zl"] is not None]
    zr = [r["zr"] for r in rows if r["zr"] is not None]
    zlo = int(np.median(zl)) if zl else None
    zhi = int(np.median(zr)) if zr else None
    half = (zhi - zlo) // 2 if zl else None
    db, df, dfa, dfn = [], [], [], []
    for a, b in zip(good, good[1:]):
        db.append(b["bx"] - a["bx"])
        df.append(b["fx"] - a["fx"])
        (dfa if abs(a["bx"] - a["fx"]) <= tol else dfn).append(b["fx"] - a["fx"])
    fp = [r["fillx"] - r["fx"] for r in good if r["fillx"] is not None]
    acc, vmax = {}, {}
    for sign, seq in _runs(db):
        acc.setdefault(sign, []).append(float(np.polyfit(np.arange(len(seq)), seq, 1)[0]))
    for sign, seq in _runs(db, 1):
        vmax[sign] = max(vmax.get(sign, 0.0), max(abs(v) for v in seq))
    L = []
    A = L.append
    A("полосы: A y %s..%s   B y %s..%s   старт с кадра %d"
      % (res["ya"][0] if res["ya"] else "-", res["ya"][1] if res["ya"] else "-",
         res["yb"][0] if res["yb"] else "-", res["yb"][1] if res["yb"] else "-", res["start"]))
    A("зона: x %s..%s  ширина %s  полуширина %s"
      % (zlo, zhi, (zhi - zlo) if zl else "-", half))
    A("кадров с обоими маркерами: %d из %d" % (len(good), len(rows)))
    A("совпадение поплавок~рыба (допуск %d px): %.1f%%"
      % (tol, 100.0 * sum(1 for r in good if abs(r["bx"] - r["fx"]) <= tol) / max(1, len(good))))
    A("рыба: при совпадении %s px/кадр, без совпадения %s px/кадр" % (_m(dfa), _m(dfn)))
    A("заливка-рыба: средний сдвиг %s px, |сдвиг|<=12 в %.1f%% кадров"
      % (_m(fp), 100.0 * sum(1 for v in fp if abs(v) <= 12) / max(1, len(fp))))
    for sign, name in ((1, "вправо (зажато)"), (-1, "влево (отпущено)")):
        if sign not in acc:
            continue
        a = float(np.median(acc[sign]))
        v = vmax.get(sign, 0.0)
        stop = v * v / (2 * abs(a)) if abs(a) > 1e-6 else float("inf")
        A("%s: разгон %.3f px/кадр²  макс|v| %.1f px/кадр  тормозной путь %.0f px"
          % (name, abs(a), v, stop))
        if dt:
            A("    в секундах: разгон %.0f px/с²  макс|v| %.0f px/с"
              % (abs(a) / dt / dt, v / dt))
    A("полуширина зоны %s px — тормозной путь должен быть меньше" % half)
    return dict(lines=L, half=half, zlo=zlo, zhi=zhi, good=len(good), n=len(rows))
