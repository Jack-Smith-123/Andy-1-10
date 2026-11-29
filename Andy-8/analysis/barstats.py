"""Статистика полос: зоны, совпадение, физика в секундах. Без Tk."""
import numpy as np

V_MIN = 5.0


def _m(x):
    return round(float(np.mean(x)), 2) if len(x) else None


def _md(x):
    return round(float(np.median(x)), 2) if len(x) else None


def _runs(items, minlen=4):
    out, cur, sign, last = [], [], 0, None
    for i, t, v in items:
        s = 1 if v > V_MIN else (-1 if v < -V_MIN else 0)
        if s != sign or (last is not None and i != last + 1):
            if len(cur) >= minlen:
                out.append((sign, cur))
            cur, sign = [], s
        if s:
            cur.append((t, v))
        last = i
    if len(cur) >= minlen:
        out.append((sign, cur))
    return out


def _phys(items):
    runs = _runs(items)
    if not runs:
        return None
    acc = []
    for _s, seq in runs:
        t = np.array([a for a, _ in seq], dtype=float)
        v = np.array([b for _, b in seq], dtype=float)
        t -= t[0]
        if t[-1] > 0:
            acc.append(float(np.polyfit(t, v, 1)[0]))
    if not acc:
        return None
    a = abs(float(np.median(acc)))
    vmax = max(abs(v) for _i, _t, v in items)
    return dict(a=a, v=vmax, runs=len(runs),
                stop=(vmax * vmax / (2 * a) if a > 1e-6 else float("inf")))


def stats(res, dt):
    rows, q = res["rows"], res["q"]
    tol = int(q["align_tol"])
    good = [r for r in rows if r["bx"] is not None and r["fx"] is not None]

    def med(key):
        v = [r[key] for r in rows if r[key] is not None]
        return int(np.median(v)) if v else None

    zlo, zhi = med("zl"), med("zr")
    flo, fhi = med("zlf"), med("zrf")
    lo2, hi2 = med("zl2"), med("zr2")
    wa = (zhi - zlo) if (zlo is not None and zhi is not None) else 0
    wb = (hi2 - lo2) if (lo2 is not None and hi2 is not None) else 0
    half = wa // 2 if wa else None

    def ingreen(r):
        return r["zl"] is not None and r["zl"] <= r["bx"] <= r["zr"]

    dts, vb, fv = [], [], []
    vfa, vfn, vgi, vgo, vbr, vbl = [], [], [], [], [], []
    for a, b in zip(good, good[1:]):
        if b["i"] - a["i"] != 1:
            continue
        if a["t"] is None or b["t"] is None or b["t"] <= a["t"]:
            continue
        h = b["t"] - a["t"]
        dts.append(h)
        tm = (a["t"] + b["t"]) / 2.0
        vb.append((b["i"], tm, (b["bx"] - a["bx"]) / h))
        v = (b["fx"] - a["fx"]) / h
        fv.append(v)
        (vfa if abs(a["bx"] - a["fx"]) <= tol else vfn).append(v)
        (vgi if ingreen(a) else vgo).append(v)
        (vbr if a["bx"] >= a["fx"] else vbl).append(v)
    dtr = float(np.median(dts)) if dts else dt
    byi = {r["i"]: r for r in rows}
    held = [x for x in vb if byi.get(x[0] - 1, {}).get("acc") is True]
    free = [x for x in vb if byi.get(x[0] - 1, {}).get("acc") is False]
    if held and free:
        groups = [("ЛКМ зажато (F3, ИЗМЕРЕНО)", held),
                  ("ЛКМ отпущено (F3, ИЗМЕРЕНО)", free)]
    else:
        groups = [("вправо — зажато? ДОГАДКА", [x for x in vb if x[2] > V_MIN]),
                  ("влево — отпущено? ДОГАДКА", [x for x in vb if x[2] < -V_MIN])]
    fxs = [r["fillx"] for r in rows if r["fillx"] is not None]
    fsd = float(np.std(fxs)) if fxs else 0.0
    ctr = [(r["fs"] + r["fe"]) / 2.0 - r["fx"] for r in good if r["fs"] is not None]
    L = []
    A = L.append
    A("полосы: A y %s..%s   B y %s..%s   старт с кадра %d"
      % (res["ya"][0] if res["ya"] else "-", res["ya"][1] if res["ya"] else "-",
         res["yb"][0] if res["yb"] else "-", res["yb"][1] if res["yb"] else "-",
         res["start"]))
    src = res.get("tsrc") or (("dt=%.1f мс снаружи" % (dt * 1000)) if dt else "нет времени")
    A("время: %s" % src)
    if dts:
        A("интервал кадров: медиана %.1f мс, разброс %.1f..%.1f мс"
          % (dtr * 1000, min(dts) * 1000, max(dts) * 1000))
    A("зона A зелёная:   x %s..%s  ширина %s  полуширина %s" % (zlo, zhi, wa or "-", half))
    A("полоса A целиком: x %s..%s   полоса B: x %s..%s  ширина %s"
      % (flo, fhi, lo2, hi2, wb or "-"))
    if flo is not None and lo2 is not None:
        dl, dr = lo2 - flo, hi2 - fhi
        A("края полос A и B: слева %+d, справа %+d — %s"
          % (dl, dr, "шкала ОДНА" if abs(dl) <= 4 and abs(dr) <= 4 else "разные"))
    A("кадров с обоими маркерами: %d из %d" % (len(good), len(rows)))
    A("СОВПАДЕНИЕ поплавок~рыба (допуск %d px): %.1f%%"
      % (tol, 100.0 * sum(1 for r in good if abs(r["bx"] - r["fx"]) <= tol) / max(1, len(good))))
    if wa:
        A("поплавок внутри зелёной зоны: %.1f%% кадров"
          % (100.0 * sum(1 for r in good if ingreen(r)) / max(1, len(good))))
    off = [r["fx"] - r["bx"] for r in good]
    A("сдвиг рыба-поплавок: средний %s px, медиана %s px" % (_m(off), _md(off)))
    fup = sum(1 for v in fv if v > V_MIN)
    fdn = sum(1 for v in fv if v < -V_MIN)
    A("РЫБА: вправо %d, влево %d, стоит %d кадров; чистый путь %+.0f px"
      % (fup, fdn, len(fv) - fup - fdn,
         (good[-1]["fx"] - good[0]["fx"]) if good else 0))
    A("скорость рыбы px/с по условиям:")
    A("   совпал %s / не совпал %s" % (_m(vfa), _m(vfn)))
    A("   в зелёной %s / вне зелёной %s" % (_m(vgi), _m(vgo)))
    A("   поплавок правее рыбы %s / левее %s" % (_m(vbr), _m(vbl)))
    A("светлое пятно: край %s..%s  начало %s  конец %s  длина %s px  сигма %.1f px"
      % (int(min(fxs)) if fxs else "-", int(max(fxs)) if fxs else "-",
         med("fs"), med("fe"), med("flen"), fsd))
    if ctr and float(np.median(np.abs(ctr))) <= 5.0:
        A("  ⚠ ЭТО САМА РЫБА: центр пятна минус рыба = %s px. ЗАЛИВКИ НЕТ."
          % _md(ctr))
    elif fsd < 2.0:
        A("  ⚠ край неподвижен — это край ТРЕКА, не заливка")
    for nm, key in (("поплавок", "bx"), ("рыба", "fx")):
        v = [r[key] for r in good]
        A("диапазон X %s: %s..%s" % (nm, int(min(v)) if v else "-", int(max(v)) if v else "-"))
    A("ФИЗИКА в секундах по реальному dt:")
    for name, items in groups:
        p = _phys(items)
        if not p:
            continue
        A("  %s: разгон %.0f px/с²  макс|v| %.0f px/с  тормозной путь %.0f px  серий %d"
          % (name, p["a"], p["v"], p["stop"], p["runs"]))
        if dtr:
            A("      в кадрах при %.0f мс: %.3f px/кадр²  %.1f px/кадр"
              % (dtr * 1000, p["a"] * dtr * dtr, p["v"] * dtr))
    L.extend(dose(res, 3))
    L.extend(dose(res, 8))
    A("полуширина зелёной зоны %s px — тормозной путь должен быть меньше" % half)
    return dict(lines=L, half=half, zlo=zlo, zhi=zhi, good=len(good), n=len(rows))


def dose(res, win=3):
    # Скорость рыбы против расстояния до поплавка. Окно win кадров гасит квантование px.
    rows = res["rows"]
    by = {r["i"]: r for r in rows}
    bins = ((0, 5), (5, 10), (10, 20), (20, 40), (40, 9999))
    acc = {b: [] for b in bins}
    for r in rows:
        q = by.get(r["i"] + win)
        if q is None:
            continue
        if r["fx"] is None or q["fx"] is None or r["bx"] is None or q["bx"] is None:
            continue
        if r["t"] is None or q["t"] is None or q["t"] <= r["t"]:
            continue
        v = (q["fx"] - r["fx"]) / (q["t"] - r["t"])
        d = (abs(r["bx"] - r["fx"]) + abs(q["bx"] - q["fx"])) / 2.0
        for b in bins:
            if b[0] <= d < b[1]:
                acc[b].append(v)
                break
    L = ["СКОРОСТЬ РЫБЫ vs РАССТОЯНИЕ, окно %d кадров:" % win,
         "   расстояние      замеров   px/с средняя   px/с медиана"]
    got = 0
    for b in bins:
        vs = acc[b]
        if not vs:
            continue
        got += 1
        L.append("   %3d..%-4d px    %6d      %7.2f       %7.2f"
                 % (b[0], b[1], len(vs), float(np.mean(vs)), float(np.median(vs))))
    if got < 2:
        L.append("   мало разброса расстояний — кривую не построить")
    return L
