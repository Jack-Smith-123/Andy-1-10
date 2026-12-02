# MARGARET-NAVCAL v3
import sys
import json
import glob
import numpy as np

HOLD = 200
DRAG = 5.0
MINMOVE = 0.006
TAIL = 4
PREQ = 0.003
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
    P.append(dict(i=i, dx=p["x"] - cx, dy=p["y"] - cy, du=duv[0], dv=duv[1], mv=mv, pl=plen / mv, dev=dev))
print("file", name, "center", cx, cy)
print("clicks", len(pr), "pairs", len(P), "rejected", rej)
if len(P) < 6:
    sys.exit("TOO FEW PAIRS")
X = np.array([[p["du"], p["dv"], 1.0] for p in P])
Y = np.array([[p["dx"], p["dy"]] for p in P])
rng = np.random.default_rng(0)
best = None
for _ in range(600):
    k = rng.choice(len(P), 3, replace=False)
    if abs(np.linalg.det(X[k])) < 1e-9:
        continue
    c = np.linalg.solve(X[k], Y[k])
    r = np.hypot(*(Y - X @ c).T)
    n = int((r < INL).sum())
    if best is None or n > best[0]:
        best = (n, r)
keep = best[1] < INL
for _ in range(3):
    c = np.linalg.lstsq(X[keep], Y[keep], rcond=None)[0]
    r = np.hypot(*(Y - X @ c).T)
    keep = r < INL
c = np.linalg.lstsq(X[keep], Y[keep], rcond=None)[0]
r1 = np.hypot(*(Y - X @ c).T)
print("AFFINE inliers %d/%d rms %.1f max %.1f" % (int(keep.sum()), len(P), float(np.sqrt((r1[keep] ** 2).mean())), float(r1[keep].max())))
print("A_aff", np.round(c[:2].T, 1).tolist(), "b", np.round(c[2], 1).tolist())
if keep.sum() < 6:
    print("WARN few inliers - fit unreliable")
S = [P[j] for j in range(len(P)) if keep[j]]
M = []
y = []
for p in S:
    du, dv, dx, dy = p["du"], p["dv"], p["dx"], p["dy"]
    M.append([du, dv, 0, 0, -dx * du, -dx * dv])
    y.append(dx)
    M.append([0, 0, du, dv, -dy * du, -dy * dv])
    y.append(dy)
M = np.array(M)
y = np.array(y)
h = np.linalg.lstsq(M, y, rcond=None)[0]
def hpred(p):
    du, dv = p["du"], p["dv"]
    den = h[4] * du + h[5] * dv + 1.0
    return np.array([(h[0] * du + h[1] * dv) / den, (h[2] * du + h[3] * dv) / den])
r2 = np.array([float(np.hypot(*(np.array([p["dx"], p["dy"]]) - hpred(p)))) for p in P])
print("HOMOGRAPHY same inliers rms %.1f max %.1f" % (float(np.sqrt((r2[keep] ** 2).mean())), float(r2[keep].max())))
print("A_hom_local", np.round([[h[0], h[1]], [h[2], h[3]]], 1).tolist(), "persp", np.round([h[4], h[5]], 4).tolist())
print("i dx dy du dv move pathlen dev resAff resHom inl")
for j, p in enumerate(P):
    print(p["i"], int(p["dx"]), int(p["dy"]), round(p["du"], 4), round(p["dv"], 4), round(p["mv"], 4), round(p["pl"], 2), round(p["dev"], 4), round(float(r1[j]), 1), round(float(r2[j]), 1), int(keep[j]))
