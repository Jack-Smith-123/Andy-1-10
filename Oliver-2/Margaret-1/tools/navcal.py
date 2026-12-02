# MARGARET-NAVCAL v1
import sys
import json
import glob
import numpy as np

HOLD = 200
DRAG = 5.0
MINMOVE = 0.005
TAIL = 4
INL = 30.0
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
pr = [r for r in ev if r["k"] == "press" and r["b"] == 1]
rl = [r for r in ev if r["k"] == "release" and r["b"] == 1]
P = []
rej = dict(hold=0, drag=0, mm=0, short=0, dirty=0, small=0)
for i, p in enumerate(pr):
    nx = [z for z in rl if z["t"] >= p["t"]]
    z = nx[0] if nx else p
    gap = (pr[i + 1]["t"] - p["t"]) if i + 1 < len(pr) else 4000
    if z["t"] - p["t"] > HOLD:
        rej["hold"] += 1
        continue
    if float(np.hypot(z["x"] - p["x"], z["y"] - p["y"])) > DRAG:
        rej["drag"] += 1
        continue
    if mb[0] <= p["x"] <= mb[2] and mb[1] <= p["y"] <= mb[3]:
        rej["mm"] += 1
        continue
    a = np.nonzero((T >= p["t"] - 350) & (T <= p["t"] - 60))[0]
    b = np.nonzero((T >= p["t"] + 150) & (T <= p["t"] + min(gap - 50, 4000)))[0]
    if len(a) < 3 or len(b) < 2 * TAIL:
        rej["short"] += 1
        continue
    span = np.arange(a[0], b[-1] + 1)
    if not ok[span].all() or (step[span] > 0.05).any():
        rej["dirty"] += 1
        continue
    pre = np.median(U[a], axis=0)
    last = np.median(U[b[-TAIL:]], axis=0)
    prev = np.median(U[b[-2 * TAIL:-TAIL]], axis=0)
    duv = last - pre
    mv = float(np.hypot(duv[0], duv[1]))
    if mv < MINMOVE:
        rej["small"] += 1
        continue
    P.append(dict(i=i, dx=p["x"] - cx, dy=p["y"] - cy, du=duv[0], dv=duv[1], mv=mv,
                  spr=float(np.max(np.ptp(U[b[-TAIL:]], axis=0))),
                  dlast=float(np.hypot(*(last - prev)))))
print("file", name, "center", cx, cy)
print("clicks", len(pr), "pairs", len(P), "rejected", rej)
if len(P) < 4:
    sys.exit("TOO FEW PAIRS - need re-record with pauses")
X = np.array([[p["du"], p["dv"], 1.0] for p in P])
Y = np.array([[p["dx"], p["dy"]] for p in P])
cf = np.linalg.lstsq(X, Y, rcond=None)[0]
res = np.hypot(*(Y - X @ cf).T)
print("OLS all n=%d rms %.1f max %.1f" % (len(P), float(np.sqrt((res ** 2).mean())), float(res.max())))
print("A", np.round(cf[:2].T, 1).tolist(), "b", np.round(cf[2], 1).tolist())
rng = np.random.default_rng(0)
best = None
for _ in range(400):
    k = rng.choice(len(P), 3, replace=False)
    if abs(np.linalg.det(X[k])) < 1e-9:
        continue
    c = np.linalg.solve(X[k], Y[k])
    r = np.hypot(*(Y - X @ c).T)
    n = int((r < INL).sum())
    if best is None or n > best[0]:
        best = (n, c, r)
n, c, r = best
keep = r < INL
for _ in range(3):
    c = np.linalg.lstsq(X[keep], Y[keep], rcond=None)[0]
    r = np.hypot(*(Y - X @ c).T)
    keep = r < INL
print("RANSAC inliers %d/%d rms %.1f max %.1f" % (int(keep.sum()), len(P),
      float(np.sqrt((r[keep] ** 2).mean())), float(r[keep].max())))
print("A", np.round(c[:2].T, 1).tolist(), "b", np.round(c[2], 1).tolist())
nb = np.linalg.lstsq(X[:, :2], Y, rcond=None)[0]
rb = np.hypot(*(Y - X[:, :2] @ nb).T)
print("no-b fit rms %.1f (all pairs)" % float(np.sqrt((rb ** 2).mean())))
print("i dx dy du dv move tailSpr dLast predx predy resid inl")
for j, p in enumerate(P):
    print(p["i"], int(p["dx"]), int(p["dy"]), round(p["du"], 4), round(p["dv"], 4),
          round(p["mv"], 4), round(p["spr"], 4), round(p["dlast"], 4),
          int(round((X @ c)[j, 0])), int(round((X @ c)[j, 1])), round(float(r[j]), 1), int(keep[j]))
q = [0, 0, 0, 0]
for j, p in enumerate(P):
    if keep[j]:
        q[(0 if p["du"] >= 0 else 1) + (0 if p["dv"] >= 0 else 2)] += 1
print("inlier duv quadrants", q)
