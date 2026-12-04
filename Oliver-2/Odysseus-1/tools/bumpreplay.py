# MARGARET-BUMPREPLAY v1
"""Replay logov bencha poverh BumpMem: K1 polnota, K2 lozhnye, K3 obhod.
Logi i setki - read-only; odysseus.zone.path ispolzuetsya kak est (zamorozen)."""
import os, sys, json, math
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
from odysseus import zone as mzone
from odysseus.bump import BumpMem
DEF = [("logs/mapbench_20261202_184629.jsonl", "shots/park_zone_20261202/zone.npz"),
       ("logs/mapbench_20261203_141054.jsonl", "shots/zone.npz"),
       ("logs/mapbench_20261203_142822.jsonl", "shots/zone.npz")]
WIN_MS = 1200.0
MIN_EXP = 1.5 / 256.0
MIN_PATH = 0.010
for log, npzp in DEF:
    if not os.path.isfile(log) or not os.path.isfile(npzp):
        print("NET", log); continue
    L = open(log).read().splitlines()
    meta = json.loads(L[0]); ev = [json.loads(x) for x in L[1:]]
    z = np.load(npzp); g = z["grid"]; N = int(z["N"])
    Ai = np.linalg.inv(np.array(meta["A_eff"], float))
    CX, CY = meta["center"]
    GX, GY = meta["win"]["x"], meta["win"]["y"]
    WW, WH = meta["win"]["w"], meta["win"]["h"]
    tk = sorted([e for e in ev if e.get("k") == "tick"], key=lambda e: e["t"])
    tt = np.array([e["t"] for e in tk], float)
    uv = np.array([e.get("uv") or [np.nan, np.nan] for e in tk], float)
    ds = np.array([e["dist"] if e.get("dist") is not None else -1 for e in tk], int)
    cl = [e for e in ev if e.get("k") == "press" and e.get("b") == 1
          and GX <= e["x"] <= GX + WW and GY <= e["y"] <= GY + WH]
    mem = BumpMem(g)
    print("=== %s | klikov %d ===" % (log, len(cl)))
    lab = det = hit = 0
    rows = []
    for i, c in enumerate(cl):
        t0 = c["t"]; t1 = cl[i + 1]["t"] if i + 1 < len(cl) else float("inf")
        j0 = int(np.argmin(np.abs(tt - t0)))
        r = tk[j0]
        hd = r.get("click")
        ud = np.array([c["x"] - CX, c["y"] - CY], float)
        ii = np.where((tt >= t0) & (tt < t1))[0]
        iiw = ii[(tt[ii] - t0) <= WIN_MS] if len(ii) else ii
        put = float(np.nansum(np.hypot(*np.diff(uv[ii], axis=0).T))) if len(ii) >= 3 else 0.0
        putw = float(np.nansum(np.hypot(*np.diff(uv[iiw], axis=0).T))) if len(iiw) >= 2 else 0.0
        d = ds[ii].astype(float) if len(ii) else np.zeros(1)
        rise = float(np.max(d - np.minimum.accumulate(d)))
        follow = False; aim = -1.0; ratio = 0.0; exp = 0.0
        if hd is not None and abs(tt[j0] - t0) <= 200:
            hv = np.array(hd, float)
            a1 = math.atan2(hv[1], hv[0]); a2 = math.atan2(ud[1], ud[0])
            aim = abs(math.degrees((a1 - a2 + math.pi) % (2 * math.pi) - math.pi))
            ratio = float(np.hypot(*ud)) / max(float(np.hypot(*hv)), 1e-9)
            exp = float(np.hypot(*(Ai @ ud)))
            follow = (aim <= 25.0) and (0.5 <= ratio <= 1.5)
        islab = bool(follow and rise >= 2 and put >= 0.010)
        isdet = bool(follow and exp >= MIN_EXP and rise >= 2 and (putw < MIN_PATH or rise / max(put, 0.5) >= 0.30))
        mcell = None
        if isdet and len(iiw) >= 2:
            cell = tk[iiw[-1]].get("cell")
            if cell:
                sc0 = (int(cell[0]), int(cell[1]))
                mcell = None
                goal0 = r.get("goal")
                if goal0:
                    gc0 = (int(np.clip(goal0[1], 0, 0.999) * N), int(np.clip(goal0[0], 0, 0.999) * N))
                    gs0, gd0 = mzone.snap_goal(mzone.reachable(g, sc0), gc0, 10)
                    if gs0 is not None:
                        pp = mzone.path(g, sc0, gs0)
                        if pp and len(pp) >= 2:
                            mcell = tuple(pp[1])
                        else:
                            mcell = None
                    else:
                        mcell = None
                else:
                    mcell = None
                if mcell is not None:
                    mem.note_bump(mcell, t0)
        lab += int(islab); det += int(isdet); hit += int(islab and isdet)
        rows.append((i, aim, ratio, rise, put, putw, exp, islab, isdet, mcell))
    ref = 0
    for k in range(len(tk)):
        cell = tk[k].get("cell")
        if cell is not None and (int(cell[0]), int(cell[1])) in mem.marks:
            if mem.note_pass((int(cell[0]), int(cell[1])), tt[k]):
                ref += 1
    nmark = sum(1 for e in mem.ev if e["k"] in ("mark", "remark"))
    def grid_at(t0):
        act = {}
        for e in mem.ev:
            if e["t"] > t0:
                break
            c = tuple(e["cell"])
            if e["k"] in ("mark", "remark"):
                act[c] = e["t"] + mem.expire_ms
            elif e["k"] == "refute":
                act.pop(c, None)
        gg = g.copy()
        for c, ex in act.items():
            if ex > t0:
                gg[c] = -1
        return gg
    ob = dd = 0
    for (i, aim, ratio, rise, put, putw, exp, islab, isdet, mcell) in rows:
        if not isdet or mcell is None:
            continue
        j0 = int(np.argmin(np.abs(tt - cl[i]["t"])))
        cell = tk[j0].get("cell"); goal = tk[j0].get("goal")
        if not cell or not goal:
            continue
        sc0 = (int(cell[0]), int(cell[1]))
        gc = (int(np.clip(goal[1], 0, 0.999) * N), int(np.clip(goal[0], 0, 0.999) * N))
        gs, gd = mzone.snap_goal(mzone.reachable(g, sc0), gc, 10)
        if gs is None:
            print("    K3 #%d: goal ne dostizhim iz starta" % i)
            continue
        p0 = mzone.path(g, sc0, gs)
        p1 = mzone.path(grid_at(cl[i]["t"]), sc0, gs)
        s0 = set(tuple(q) for q in (p0 or []))
        s1 = set(tuple(q) for q in (p1 or []))
        ob += 1
        if mcell in s0 and mcell not in s1:
            dd += 1
            if p1 is None:
                print("    K3 #%d: LOZHNYJ OBHOD (put propal, pometa razrezala marshrut)" % i)
        else:
            print("    K3 #%d: mcell %s in_s0 %s in_s1 %s len %d/%d" % (
                i, mcell, mcell in s0, mcell in s1, len(s0), len(s1)))
    print("  K1 polnota: ruchnyh %d, detekt %d, sovpad %d" % (lab, det, hit))
    print("  K2 lozhnye: pometok %d, oproverzhenij %d" % (nmark, ref))
    print("  K3 obhod: pometka na puti %d, oboshli %d" % (ob, dd))
    kinds = {}
    for e in mem.ev:
        kinds[e["k"]] = kinds.get(e["k"], 0) + 1
    print("  telemetriya:", kinds)
    for rw in rows:
        if rw[7] or rw[8]:
            print("   #%2d aim %5.1f ratio %.2f rise %2.0f put %.4f putw %.4f exp %.4f lab %d det %d mark %s" % (
                rw[0], rw[1], rw[2], rw[3], rw[4], rw[5], rw[6], int(rw[7]), int(rw[8]), rw[9]))
print("=== REPLAY_DONE ===")
