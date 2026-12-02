# MARGARET-GATE-NAV-CONFIG v4
import os, sys, json, time, numpy as np
from PIL import Image
from scipy import ndimage
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
from margaret import map as vmap, nav

cfg = json.load(open("config.json"))
nv = cfg["nav"]
fc = json.load(open("logs/frame_cand.json"))
K = float(nv["frame_k"])
T = np.array(nv["frame_t"], float)
LOOK = int(nv["path_len"])
MAXPX = float(nv["max_px"])
ARR = int(nv["arrive_cells"])
RMAX = int(cfg.get("zone_rmax", 10))
A = np.array(nv["A"], float)
assert abs(K - float(fc["k"])) < 1e-4, "frame_k != artifact"
assert np.max(np.abs(T - np.array(fc["t"], float))) < 1e-4, "frame_t != artifact"
assert LOOK == 3, "path_len != 3"
assert abs(MAXPX - 342.0) < 1e-9, "max_px != 342"
assert A.tolist() == [[18129.0, -18129.0], [12269.0, 12361.0]], "nav.A changed"
print("1 CONFIG OK k %.5f t %s look %d max_px %.0f rmax %d" % (K, T.tolist(), LOOK, MAXPX, RMAX))

z = np.load("shots/zone.npz")
g = z["grid"]
N = int(z["N"])
meta = json.load(open("zone.json"))
enav = [t["uv"] for t in meta["exits_nav"]]
edt = ndimage.distance_transform_edt(g < 0)

def cell(uv):
    r, c = int(uv[1] * N), int(uv[0] * N)
    if 0 <= r < N and 0 <= c < N:
        return r, c, int(g[r, c]), float(edt[r, c])
    return r, c, -99, -1.0

def mk(look, Am):
    return dict(grid=g, N=N, rmax=RMAX, path_len=int(look), arrive_cells=ARR, max_px=MAXPX, A=Am)

BASE = dict(goal=[0.8827, 0.6787], wp=[207, 173], duv=[0.0061, -0.0246], dist=94, snap=0.0)
pos0 = meta["player_uv"]
r8 = nav.Nav(mk(8, None)).feed(0, pos0, [], enav)
for k in BASE:
    assert r8[k] == BASE[k], "REGRESS look=8 %s: %s != %s" % (k, r8[k], BASE[k])
assert r8["state"] == "uncalibrated" and r8["click"] is None, "regress state"
print("2 REGRESS look=8 A=None OK goal/wp/duv/dist/snap идентичны v3")

rd = nav.Nav(mk(LOOK, None)).feed(0, pos0, [], enav)
assert rd["state"] == "uncalibrated" and rd["click"] is None, "dry fail %s" % rd
print("3 DRY look=%d A=None OK click=None" % LOOK)

sh = np.array(fc["shift"], float)

def rdimg(path, corners):
    p = dict(cfg.get("detector", {}))
    p["corners"] = corners
    return vmap.read(Image.open(path).convert("RGB"), p)

print("4 FRAME WIRE pos_grid=(uv_mm-t)/k из конфига:")
for i in range(3):
    um = np.array(rdimg("shots/framepair_mm_%d.png" % i, cfg["map_corners"])["player"]["uv"], float)
    ub = np.array(rdimg("shots/framepair_big_%d.png" % i, cfg["big_corners"])["player"]["uv"], float) + sh
    pg = (um - T) / K
    err = float(np.hypot(*(pg - ub)))
    assert err <= 0.01, "frame wire point %d err %.4f" % (i + 1, err)
    rr, cc, cl, dd = cell(pg)
    print("  point %d pos_grid %s err %.4f cell (%d,%d) class %d edt %.1f" % (
        i + 1, [round(float(v), 4) for v in pg], err, rr, cc, cl, dd))

Aeff = K * A
rows = [json.loads(l) for l in open("logs/navrec_20261202_133217.jsonl") if l.strip()]
U = np.array([r["uv"] for r in rows if r.get("k") == "uv" and r.get("uv")], float)
Q = (U - T) / K
idx = np.arange(0, len(Q), 10)
roi = cfg.get("mm_roi", [0.770, 0.715, 1.0, 1.0])
MX = roi[0] * 1024 - 512
MY = roi[1] * 768 - 384
nlive = nav.Nav(mk(LOOK, Aeff.tolist()))
st = {}
raws = []
over = 0
ui = 0
outw = 0
maxerr = 0.0
for i in idx:
    r = nlive.feed(0, list(Q[i]), [], enav)
    st[r["state"]] = st.get(r["state"], 0) + 1
    if r.get("duv"):
        raw = Aeff @ np.array(r["duv"], float)
        ln = float(np.hypot(*raw))
        raws.append(ln)
        if ln > MAXPX:
            over += 1
        if raw[0] >= MX and raw[1] >= MY:
            ui += 1
        if abs(raw[0]) > 512 or abs(raw[1]) > 384:
            outw += 1
        maxerr = max(maxerr, float(np.max(np.abs(np.array(r["click"], float) - raw))))
assert len(idx) >= 290, "sample too small"
assert st.get("moving", 0) >= 296, "moving %s" % st
assert over == 0, "CLAMP fired %d times - not a working mode" % over
assert maxerr <= 2.5, "click != A_eff*duv err %.2f" % maxerr
print("5 LIVE WIRE OK n=%d states %s raw_max %.1f <= %.0f clamp 0 err %.2f px" % (
    len(idx), st, max(raws), MAXPX, maxerr))
print("  DIAG raw min/p10/med %.0f/%.0f/%.0f  in_mm_roi %d  outside_win %d" % (
    min(raws), float(np.percentile(raws, 10)), float(np.median(raws)), ui, outw))

ts = []
for _ in range(50):
    t0 = time.monotonic()
    nlive.feed(0, list(Q[idx[0]]), [], enav)
    ts.append((time.monotonic() - t0) * 1000)
med = float(np.median(ts))
assert med < 2.0, "warm %.2f ms" % med
print("6 WARM OK med %.2f max %.2f ms" % (med, max(ts)))
print("=== GATE_NAV_CONFIG_OK ===")
