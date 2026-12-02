# MARGARET-NAVCAL v2
import sys
import json
import glob
import numpy as np

HOLD = 200
DRAG = 5.0
MINMOVE = 0.005
TAIL = 4
PREQ = 0.003
names = sorted(glob.glob("logs/navrec_*.jsonl"))
if not names:
    sys.exit("NO navrec logs")
name = sys.argv[1] if len(sys.argv) > 1 else names[-1]
rows = [json.loads(l) for l in open(name) if l.strip()]
meta = rows[0]
ev = [r for r in rows if r.get("k") in ("press", "release")]
tr = [r for r in rows if r.get("k") == "uv"]
w = meta["win"]
cx = w["x"] + w["w"] / 2.0
cy = w["y"] + w["h"] / 2.0
mb = meta["mm_box"]
T = np.array([r["t"] for r in tr], float)
U = np.array([r["uv"] if r["uv"] else [np.nan, np.nan] for r in tr], float)
ok = np.isfinite(U).all(axis=1)
D = U[1:] - U[:-1]
step = np.full(len(T), np.nan)
step[1:] = np.hypot(D[:, 0], D[:, 1])
CN = [np.array(c, float) for c in meta["corners"]]
Bm = np.stack([CN[1] - CN[0], CN[3] - CN[0]], axis=1)
pr = [r for r in ev if r["k"] == "press" and r["b"] == 1]
rl = [r for r in ev if r["k"] == "release" and r["b"] == 1]
P = []
rej = dict(hold=0, drag=0, mm=0, short=0, dirty=0, pre=0, tail=0, small=0)
for i, p in enumerate(pr):
    nx = [z for z in rl if z["t"] >= p["t"]]
    z = nx[0] if nx else p
    gap = (pr[i + 1]["t"] - p["t"]) if i + 1 < len(pr) else 6000
    if z["t"] - p["t"] > HOLD:
        rej["hold"] += 1
        continue
    if float(np.hypot(z["x"] - p["x"], z["y"] - p["y"])) > DRAG:
        rej["drag"] += 1
        continue
    if mb[0] <= p["x"] <= mb[2] and mb[1] <= p["y"] <= mb[3]:
        rej["mm"] += 1
        continue
    a = np.nonzero((T >= p["t"] - 600) & (T <= p["t"] - 60))[0]
    b = np.nonzero((T >= p["t"] + 150) & (T <= p["t"] + min(gap - 50, 6000)))[0]
    if len(a) < 5 or len(b) < 2 * TAIL:
        rej["short"] += 1
        continue
    span = np.arange(a[0], b[-1] + 1)
    if not ok[span].all() or (step[span] > 0.05).any():
        rej["dirty"] += 1
        continue
    ps = float(np.max(np.ptp(U[a], axis=0)))
    if ps > PREQ:
        rej["pre"] += 1
        continue
    tail = b[-TAIL:]
    ts = float(np.max(np.ptp(U[tail], axis=0)))
    if ts > PREQ:
        rej["tail"] += 1
        continue
    pre = np.median(U[a], axis=0)
    last = np.median(U[tail], axis=0)
    duv = last - pre
    mv = float(np.hypot(duv[0], duv[1]))
    if mv < MINMOVE:
        rej["small"] += 1
        continue
    path = np.vstack([pre, U[b], last])
    plen = float(np.hypot(*(np.diff(path, axis=0)).T).sum())
    uu = duv / mv
    rel = U[b] - pre
    dev = float(np.max(np.abs(rel[:, 0] * uu[1] - rel[:, 1] * uu[0])))
    P.append(dict(i=i, dx=p["x"] - cx, dy=p["y"] - cy, du=duv[0], dv=duv[1], mv=mv,
                  ps=ps, ts=ts, pl=plen / mv, dev=dev))
print("file", name, "center", cx, cy)
print("clicks", len(pr), "pairs", len(P), "rejected", rej)
if len(P) < 3:
    sys.exit("TOO FEW PAIRS")
X = np.array([[p["du"], p["dv"], 1.0] for p in P])
Y = np.array([[p["dx"], p["dy"]] for p in P])
M = np.array([[p["du"], p["dv"]] for p in P]) @ Bm.T
cf = np.linalg.lstsq(X, Y, rcond=None)[0]
r1 = np.hypot(*(Y - X @ cf).T)
print("AFFINE n=%d rms %.1f max %.1f" % (len(P), float(np.sqrt((r1 ** 2).mean())), float(r1.max())))
print("A", np.round(cf[:2].T, 1).tolist(), "b", np.round(cf[2], 1).tolist())
X2 = np.hstack([M, np.ones((len(P), 1))])
c2 = np.linalg.lstsq(X2, Y, rcond=None)[0]
r2 = np.hypot(*(Y - X2 @ c2).T)
print("SIMILARITY (basis from corners) s=%.1f b=%s rms %.1f max %.1f" % (
    c2[0, 0], np.round(c2[2], 1).tolist(), float(np.sqrt((r2 ** 2).mean())), float(r2.max())))
print("basis*scale", np.round(Bm * c2[0, 0], 1).tolist())
print("i dx dy du dv move preSpr tailSpr pathlen dev s_est resAff resSim")
for j, p in enumerate(P):
    mm = Bm @ np.array([p["du"], p["dv"]])
    se = int(round(float(np.hypot(p["dx"], p["dy"])) / max(float(np.hypot(mm[0], mm[1])), 1e-9)))
    print(p["i"], int(p["dx"]), int(p["dy"]), round(p["du"], 4), round(p["dv"], 4),
          round(p["mv"], 4), round(p["ps"], 4), round(p["ts"], 4), round(p["pl"], 2),
          round(p["dev"], 4), se, round(float(r1[j]), 1), round(float(r2[j]), 1))
