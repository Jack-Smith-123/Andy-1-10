"""Физика мини-игры по строкам замера: ввод, ускорение, выбег, переходы. Без Tk."""
import numpy as np

DEF = dict(rest=8.0, win=7, dt_min=0.4, ev_min=20.0, ev_max=12)
BINS = ((0, 5), (5, 10), (10, 20), (20, 40), (40, 9999))


def state(v, rest):
    return 0 if abs(v) < rest else (1 if v > 0 else -1)


def pairs(rows):
    out = []
    for a, b in zip(rows, rows[1:]):
        if b["i"] - a["i"] != 1:
            continue
        if a["t"] is None or b["t"] is None or b["t"] <= a["t"]:
            continue
        h = b["t"] - a["t"]
        r = dict(i=b["i"], dt=h, acc=a["acc"], x0=a["bx"], x1=b["bx"],
                 v=(b["bx"] - a["bx"]) / h)
        if a["fx"] is not None and b["fx"] is not None:
            r["d"] = abs(a["bx"] - a["fx"])
            r["fv"] = (b["fx"] - a["fx"]) / h
        out.append(r)
    return out


def clean(ps, dt_min):
    if not ps:
        return [], [], 0.0
    md = float(np.median([p["dt"] for p in ps]))
    keep = [p for p in ps if p["dt"] >= dt_min * md]
    bad = [p for p in ps if p["dt"] < dt_min * md]
    return keep, bad, md


def fit_a(rows, win):
    """Скользящий квадратичный фит позиции. acc заполнен, если ввод постоянен в окне."""
    out = {}
    n = int(win) + 1
    for i in range(len(rows) - n + 1):
        w = rows[i:i + n]
        if any(w[j + 1]["i"] != w[j]["i"] + 1 for j in range(n - 1)):
            continue
        t = np.array([r["t"] for r in w], float)
        x = np.array([r["bx"] for r in w], float)
        t = t - t[0]
        if t[-1] <= 0:
            continue
        a0 = w[0]["acc"]
        same = a0 is not None and all(r["acc"] == a0 for r in w)
        c = np.polyfit(t, x, 2)
        res = float(np.sqrt(np.mean((np.polyval(c, t) - x) ** 2)))
        vm = float(np.mean(np.diff(x) / np.diff(t)))
        out[w[n // 2]["i"]] = dict(a=2.0 * c[0], res=res, vm=vm,
                                   acc=a0 if same else None)
    return out


def events(keep, fr, to, sign, vmin, cap):
    out = []
    for k in range(1, len(keep)):
        p, c = keep[k - 1], keep[k]
        if p["acc"] is not fr or c["acc"] is not to or c["i"] != p["i"] + 1:
            continue
        if sign * p["v"] < vmin:
            continue
        dist, n = 0.0, 0
        for r in keep[k:]:
            if sign * r["v"] <= 0:
                break
            dist += r["x1"] - r["x0"]
            n += 1
            if n >= cap:
                break
        out.append(dict(i=p["i"], v=p["v"], dist=sign * dist, n=n))
    return out


def flips(rows):
    out = []
    for a, b in zip(rows, rows[1:]):
        if a["acc"] is not None and b["acc"] is not None and a["acc"] != b["acc"]:
            out.append((b["i"], b["acc"]))
    return out


def around(rows, F, k, before=4, after=16):
    out = []
    for r in rows:
        if k - before <= r["i"] <= k + after:
            f = F.get(r["i"])
            out.append(dict(i=r["i"], t=r["t"], acc=r["acc"], bx=r["bx"],
                            a=(f["a"] if f else None)))
    return out


def lag(F, k, before=3, after=6):
    ks = [i for i in range(k - before, k + after + 1) if i in F and i - 1 in F]
    if not ks:
        return None
    m = max(ks, key=lambda i: abs(F[i]["a"] - F[i - 1]["a"]))
    return m, m - k


def fish(keep, rest_f=5.0):
    out = []
    for lo, hi in BINS:
        s = [p for p in keep if "d" in p and lo <= p["d"] < hi]
        if not s:
            continue
        st = sum(1 for p in s if abs(p["fv"]) < rest_f)
        out.append(dict(lo=lo, hi=hi, n=len(s), stall=100.0 * st / len(s),
                        med=float(np.median([p["fv"] for p in s]))))
    return out


def run(rows, p=None):
    q = dict(DEF)
    q.update(p or {})
    rows = [r for r in rows if r.get("bx") is not None and r.get("t") is not None]
    ps = pairs(rows)
    keep, bad, md = clean(ps, float(q["dt_min"]))
    F = fit_a(rows, int(q["win"]))
    return dict(q=q, rows=rows, keep=keep, bad=bad, md=md, F=F,
                pv={x["i"]: x["v"] for x in keep},
                flips=flips(rows), fish=fish(keep))
