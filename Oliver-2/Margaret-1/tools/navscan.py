# MARGARET-NAVSCAN v1
import sys
import json
import glob
import numpy as np

QUIET = 0.012
MINMOVE = 0.02
names = sorted(glob.glob("logs/navrec_*.jsonl"))
print("logs:", names)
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
end_ms = float(meta.get("secs", 60)) * 1000.0
print("file", name, "center", cx, cy, "QUIET", QUIET, "MINMOVE", MINMOVE)
T = np.array([r["t"] for r in tr], float)
U = np.array([r["uv"] if r["uv"] else [np.nan, np.nan] for r in tr], float)
if len(T) < 3:
    sys.exit("too few uv samples")
ok = np.isfinite(U).all(axis=1)
D = U[1:] - U[:-1]
step = np.full(len(T), np.nan)
step[1:] = np.hypot(D[:, 0], D[:, 1])
bad = ((U < -0.02) | (U > 1.02)).any(axis=1) & ok
print("events", len(ev), "uv", len(T), "with player", int(ok.sum()), "dt med %.0f" % float(np.median(np.diff(T))))
print("null", int((~ok).sum()), "out of range", int(bad.sum()), "jumps>0.05", int((step > 0.05).sum()))
print("jump t", [int(T[i]) for i in np.nonzero(step > 0.05)[0]][:14])
print("step pct p10/25/50/75/90", [round(float(x), 4) for x in np.nanpercentile(step, [10, 25, 50, 75, 90])])
pr = [r for r in ev if r["k"] == "press" and r["b"] == 1]
rl = [r for r in ev if r["k"] == "release" and r["b"] == 1]
C = []
for i, p in enumerate(pr):
    nx = [z for z in rl if z["t"] >= p["t"]]
    z = nx[0] if nx else p
    gap = (pr[i + 1]["t"] - p["t"]) if i + 1 < len(pr) else int(end_ms - p["t"])
    C.append(dict(t=p["t"], dx=p["x"] - cx, dy=p["y"] - cy, hold=z["t"] - p["t"],
                  drag=float(np.hypot(z["x"] - p["x"], z["y"] - p["y"])), gap=gap,
                  mm=int(mb[0] <= p["x"] <= mb[2] and mb[1] <= p["y"] <= mb[3])))
if not C:
    sys.exit("no LMB clicks")
print("clicks", len(C), "hold med/p90/max %.0f/%.0f/%.0f" % tuple(np.percentile([c["hold"] for c in C], [50, 90, 100])))
print("hold>200", sum(1 for c in C if c["hold"] > 200), "hold>400", sum(1 for c in C if c["hold"] > 400),
      "drag>5", sum(1 for c in C if c["drag"] > 5), "in minimap", sum(c["mm"] for c in C),
      "dist<40px", sum(1 for c in C if np.hypot(c["dx"], c["dy"]) < 40))
print("gap>=1200", sum(1 for c in C if c["gap"] >= 1200), "gap>=1800", sum(1 for c in C if c["gap"] >= 1800))
print("i t dx dy hold drag gap preSpr tailSpr du dv move use")
USE = []
for i, c in enumerate(C):
    a = np.nonzero((T >= c["t"] - 350) & (T <= c["t"] - 60))[0]
    b = np.nonzero((T >= c["t"] + 150) & (T <= c["t"] + c["gap"] - 50))[0]
    good_a = len(a) >= 3 and ok[a].all()
    pre = np.median(U[a], axis=0) if good_a else None
    ps = float(np.max(np.ptp(U[a], axis=0))) if good_a else 9.9
    ts = 9.9
    stp = None
    if len(b) >= 7 and ok[b].all() and not (step[b] > 0.05).any():
        tail = b[-7:]
        ts = float(np.max(np.ptp(U[tail], axis=0)))
        if ts <= QUIET:
            stp = np.median(U[tail], axis=0)
    duv = (stp - pre) if (pre is not None and stp is not None) else None
    mv = float(np.hypot(duv[0], duv[1])) if duv is not None else 0.0
    use = int(duv is not None and c["hold"] <= 200 and c["drag"] <= 5 and c["mm"] == 0
              and c["gap"] >= 1200 and ps <= QUIET and mv >= MINMOVE)
    if use:
        USE.append((c, duv))
    print(i, c["t"], int(c["dx"]), int(c["dy"]), c["hold"], round(c["drag"], 1), c["gap"],
          round(ps, 4), round(ts, 4),
          "-" if duv is None else round(float(duv[0]), 4), "-" if duv is None else round(float(duv[1]), 4),
          round(mv, 4), use)
print("USABLE", len(USE), "of", len(C))
quad = [0, 0, 0, 0]
qd = [0, 0, 0, 0]
for c, d in USE:
    quad[(0 if c["dx"] >= 0 else 1) + (0 if c["dy"] >= 0 else 2)] += 1
    qd[(0 if d[0] >= 0 else 1) + (0 if d[1] >= 0 else 2)] += 1
print("click quadrants (+x+y, -x+y, +x-y, -x-y)", quad)
print("duv quadrants", qd)
if USE:
    mm = [float(np.hypot(d[0], d[1])) for c, d in USE]
    print("move med/max %.4f/%.4f" % (float(np.median(mm)), max(mm)))
