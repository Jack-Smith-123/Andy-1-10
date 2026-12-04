# MARGARET-NAVCAL v4
import sys
import json
import glob
import numpy as np

HOLD = 200
DRAG = 5.0
MINMOVE = 0.006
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
    if float(np.max(np.ptp(U[a], axis=0))) > PREQ:
        rej["pre"] += 1
        continue
    tail = b[-TAIL:]
    if float(np.max(np.ptp(U[tail], axis=0))) > PREQ:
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
    P.append(dict(i=i, dx=p["x"] - cx, dy=p["y"] - cy, du=duv[0], dv=duv[1], pl=plen / mv))
print("file", name, "pairs", len(P), "rejected", rej)
if len(P) < 6:
    sys.exit("TOO FEW PAIRS")
DX = np.array([p["dx"] for p in P])
DY = np.array([p["dy"] for p in P])
DU = np.array([p["du"] for p in P])
DV = np.array([p["dv"] for p in P])
S = DU - DV
TT = DU + DV
H = np.abs(DX) > 3 * np.abs(DY)
V = np.abs(DY) > 3 * np.abs(DX)
print("H pairs %d  V pairs %d  diag %d" % (int(H.sum()), int(V.sum()), int((~H & ~V).sum())))
if H.sum() < 5 or V.sum() < 5:
    sys.exit("COVERAGE FAIL - need >=5 H and >=5 V")
ux = Bm[0, 0]
sx = DX[H] / (ux * S[H])
sy = DY[V] / (Bm[1, 0] * DU[V] + Bm[1, 1] * DV[V])
print("s from H median %.1f IQR %.1f..%.1f" % (np.median(sx), *np.percentile(sx, [25, 75])))
print("s from V median %.1f IQR %.1f..%.1f" % (np.median(sy), *np.percentile(sy, [25, 75])))
print("axis agreement %.2f%%" % (100.0 * abs(np.median(sx) - np.median(sy)) / np.median(sx)))
s = float(np.median(np.concatenate([sx, sy])))
A = s * Bm
pred = s * (np.stack([DU, DV], axis=1) @ Bm.T)
res = np.hypot(DX - pred[:, 0], DY - pred[:, 1])
print("POOLED s %.1f px per minimap px" % s)
print("A_cand", np.round(A, 0).tolist())
print("res med %.0f  <100px %d/%d  <150px %d" % (np.median(res), int((res < 100).sum()), len(P), int((res < 150).sum())))
print("quantum: half minimap px = %.0f screen px -> per-click residual floor" % (0.5 * s))
print("i dx dy du dv s_ax t_ax kind s_est res")
for j, p in enumerate(P):
    kind = "H" if H[j] else ("V" if V[j] else "D")
    se = DX[j] / (ux * S[j]) if H[j] else (DY[j] / (Bm[1, 0] * DU[j] + Bm[1, 1] * DV[j]) if V[j] else 0.0)
    print(p["i"], int(DX[j]), int(DY[j]), round(DU[j], 4), round(DV[j], 4), round(S[j], 4),
          round(TT[j], 4), kind, int(round(se)), round(float(res[j])))
