# MARGARET-MAPBENCH v9 STEER
"""SUHOJ bench s OKNOM PREVYU. BOT NE KLIKAET i ne zhmyot klavish.
Bolshaya ZHYOLTAYA TOCHKA = zona klika. Hodit polzovatel.
PREVYU STROGO VNE OKNA IGRY: inache zahvat vidit sam sebya.
Log -> logs/mapbench_<ts>.jsonl. Razbor otdelno, po YAVNOMU puti.
"""
import os, sys, json, time, math, threading, queue, random
import numpy as np
import mss
from PIL import Image, ImageTk, ImageDraw
from scipy import ndimage
import tkinter as tk
from tkinter import ttk, colorchooser
from Xlib import X, display
from Xlib.ext import record
from Xlib.protocol import rq
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
sys.path.insert(0, os.path.join(R, "tools"))
from live import win
from odysseus import map as vmap, nav, zone, geom
from act.click import Clicker
from act.keys import Keys
from odysseus.wasd import WASDController
SECS = 180
HZ = 12
CLICK_FLAG = "--click" in sys.argv
KEYS_FLAG = "--keys" in sys.argv
WASD_FLAG = "--wasd" in sys.argv
WASD_TGT = "wp" if "--target-wp" in sys.argv else "fixed"
ARRIVE_UV = 0.010
STALL_FLAG = "--stall" in sys.argv
STALL_WIN = 1500.0
STALL_RANGE = 1.5
BYPASS_MS = 700.0
KEY_HOLD = 2000
CLICK_MS = 2500
CLICK_HOLD = 60
CLICK_BOX = (64, 64, 880, 640)
CLICK_ST = {"c": None, "last": -1e9, "n": 0, "ref": {}}
for i, a in enumerate(sys.argv):
    if a == "--secs" and i + 1 < len(sys.argv):
        SECS = int(sys.argv[i + 1])
    if a == "--hz" and i + 1 < len(sys.argv):
        HZ = int(sys.argv[i + 1])
    if a == "--hold" and i + 1 < len(sys.argv):
        KEY_HOLD = max(200, min(10000, int(sys.argv[i + 1])))
    if a == "--arrive-uv" and i + 1 < len(sys.argv):
        ARRIVE_UV = max(0.002, min(0.050, float(sys.argv[i + 1])))
cfg = json.load(open("config.json"))
nv = cfg["nav"]
K = float(nv["frame_k"])
T = np.array(nv["frame_t"], float)
LOOK = int(nv["path_len"])
MAXPX = float(nv["max_px"])
ARR = int(nv["arrive_cells"])
RMAX = int(cfg.get("zone_rmax", 10))
SNAP = int(nv.get("start_snap_cells", 0))
Aeff = K * np.array(nv["A"], float)
REF = "logs/navrec_20261202_133217.jsonl"
mref = json.loads(open(REF).readline())
assert mref["corners"] == cfg["map_corners"], "map_corners != zapis #3 -> A nevalidna"
print("CFG look %d max_px %.0f rmax %d snap %d k %.5f CORNERS_OK" % (LOOK, MAXPX, RMAX, SNAP, K))
print("WASD target %s arrive_uv %.4f" % (WASD_TGT, ARRIVE_UV))
print("STALL bypass %s win %.0f ms hold %.0f ms" % ("on" if STALL_FLAG else "off", STALL_WIN, BYPASS_MS))
z = np.load("shots/zone.npz")
g = z["grid"]
N = int(z["N"])
zm = json.load(open("zone.json"))
enav = [t["uv"] for t in zm["exits_nav"]]
lab, nlab = ndimage.label(g >= 0)
sizes = np.bincount(lab.ravel())
sizes[0] = 0
reach = (lab == int(sizes.argmax()))
fr = geom.frame(*vmap._snap([np.array(c, float) for c in cfg["map_corners"]]))
TOP = np.array(fr[1], float)
BM = np.array(fr[2], float)
print("GRID walkable %d main %d BASIS %s" % (int((g >= 0).sum()), int(reach.sum()), np.round(BM, 2).tolist()))
w = win()
if not w:
    sys.exit("NO game window")
ds = display.Display()
SW = int(ds.screen().width_in_pixels)
SH = int(ds.screen().height_in_pixels)
GX, GY, WW, WH = int(w["x"]), int(w["y"]), int(w["w"]), int(w["h"])
roi = cfg.get("mm_roi", [0.770, 0.715, 1.0, 1.0])
bx0 = int(GX + roi[0] * WW)
by0 = int(GY + roi[1] * WH)
bx1 = int(GX + roi[2] * WW)
by1 = int(GY + roi[3] * WH)
FULL = {"left": GX, "top": GY, "width": WW, "height": WH}
MMRECT = {"left": bx0, "top": by0, "width": bx1 - bx0, "height": by1 - by0}
CROP = (bx0 - GX, by0 - GY, bx1 - GX, by1 - GY)
MOX, MOY = CROP[0], CROP[1]
MW, MH = CROP[2] - CROP[0], CROP[3] - CROP[1]
CX = GX + WW / 2.0
CY = GY + WH / 2.0
MX = roi[0] * WW - WW / 2.0
MY = roi[1] * WH - WH / 2.0
POLY = [(float(c[0]) + bx0, float(c[1]) + by0) for c in cfg["map_corners"]]
def polcross(px, py):
    out = []
    n = len(POLY)
    for i in range(n):
        ax, ay = POLY[i]
        bx, by = POLY[(i + 1) % n]
        out.append((bx - ax) * (py - ay) - (by - ay) * (px - ax))
    return out
def inpoly(px, py):
    cr = polcross(px, py)
    return all(v >= 0.0 for v in cr) or all(v <= 0.0 for v in cr)
def polclear(px, py):
    best = 1e9
    n = len(POLY)
    for i in range(n):
        ax, ay = POLY[i]
        bx, by = POLY[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        L2 = ex * ex + ey * ey
        t = 0.0 if L2 <= 0 else max(0.0, min(1.0, ((px - ax) * ex + (py - ay) * ey) / L2))
        qx, qy = ax + t * ex, ay + t * ey
        best = min(best, math.hypot(px - qx, py - qy))
    return best
if GX < 0 or GY < 0 or GX + WW > SW or GY + WH > SH:
    sys.exit("WINDOW OUT OF SCREEN - zapusti tools/winfit.py")
strips = [(0, 0, GX, SH), (GX + WW, 0, SW - GX - WW, SH), (0, GY + WH, SW, SH - GY - WH), (0, 0, SW, GY)]
strips = [s for s in strips if s[2] >= 300 and s[3] >= 620]
if not strips:
    sys.exit("NET MESTA VNE IGRY - sdvin okno igry vpravo (tools/winfit.py)")
STP = max(strips, key=lambda s: s[2] * s[3])
HUDW = min(370, STP[2] - 44)
HUDX = STP[0] + 8
HUDY = STP[1] + 8
AVH = STP[3] - 16
SCMAX = max(0.18, min(0.60, round(min((HUDW - 20) / float(WW), (AVH - 470) / float(WH)), 3)))
SC0 = round(min(SCMAX, 0.36), 3)
print("HUD vne igry: strip %s okno %d,%d %dx%d scale %.2f..%.2f" % (STP, HUDX, HUDY, HUDW, AVH, 0.18, SCMAX))
TH = {
 "Уголь": dict(bg="#12161c", surf="#1b222b", over="#232c38", line="#33404f", txt="#e6edf5", mut="#8b9bb4", acc="#ffb020", warm="#e8d9b5", cool="#39c2ff"),
 "Ночь": dict(bg="#0b1020", surf="#141c33", over="#1d2745", line="#2f3d63", txt="#e8ecff", mut="#8f9bc4", acc="#4d8dff", warm="#c9d4ff", cool="#59e0ff"),
 "Оливер": dict(bg="#0e1512", surf="#16211c", over="#1e2d26", line="#2f4438", txt="#e9f5ec", mut="#8fa89a", acc="#7cf03d", warm="#d8e6b8", cool="#49d6a0"),
}
P = dict(TH["Уголь"])
OKC = "#3ddc84"
BADC = "#ff4d3d"
DOT0 = "#ffd21f"
RU = dict(moving="КЛИКНИ В ЖЁЛТУЮ ТОЧКУ", arrived="ПРИШЛИ К ВЫХОДУ", start_blocked="СТАРТ ЗАБЛОКИРОВАН",
 no_path="НЕТ ПУТИ", no_goal="НЕТ ЦЕЛИ", uncalibrated="НЕТ КАЛИБРОВКИ", no_data="НЕТ ДАННЫХ",
 out_of_grid="ВНЕ СЕТКИ", no_player="ИГРОК НЕ ВИДЕН")
S = dict(scale=SC0, dot=12.0, dim=1.0, pulse=55.0, hz=float(HZ), mirror=True, line=True,
 trail=True, zone=True, grid=True, pause=False, dotcol=DOT0, theme="Уголь")
STOP = threading.Event()
OVER = threading.Event()
Q = queue.Queue(maxsize=3)
ev = []
rows = []
ticks = []
CNT = dict(clamp=0, haz=0, hazbox=0, outw=0, oog=0, snap=0, snapmax=0.0, over=0, gerr=0, nofp=0, clearmin=1e9)
ST = {}
BAS = dict(done=False, ok=False, err=-1.0)
T0 = time.monotonic()
rec_dpy = display.Display()
r0 = dict(core_requests=(0, 0), core_replies=(0, 0))
r0["ext_requests"] = (0, 0, 0, 0)
r0["ext_replies"] = (0, 0, 0, 0)
r0["delivered_events"] = (0, 0)
r0["device_events"] = (X.KeyPress, X.ButtonRelease)
r0["errors"] = (0, 0)
r0["client_started"] = False
r0["client_died"] = False
ctx = rec_dpy.record_create_context(0, [record.AllClients], [r0])
def cb(reply):
    if reply.category != record.FromServer or reply.client_swapped:
        return
    data = reply.data
    while len(data):
        e, data = rq.EventField(None).parse_binary_value(data, rec_dpy.display, None, None)
        if e.type in (X.ButtonPress, X.ButtonRelease):
            ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="press" if e.type == X.ButtonPress else "release", b=int(e.detail), x=int(e.root_x), y=int(e.root_y)))
        elif e.type in (X.KeyPress, X.KeyRelease):
            ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="key", dn=1 if e.type == X.KeyPress else 0, d=int(e.detail)))
th = threading.Thread(target=rec_dpy.record_enable_context, args=(ctx, cb), daemon=True)
th.start()
def steer_worker(keys_obj, steer_queue, stop_event, ev_list, T0_val):
    # STOP-AWARE v9b0
    held = set()
    def release_held():
        for kc in sorted(held):
            keys_obj.up(kc)
            ev_list.append(dict(t=round((time.monotonic() - T0_val)*1000), k="wasd_up", d=kc))
        held.clear()
    while not stop_event.is_set():
        try:
            item = steer_queue.get(timeout=0.1)
        except queue.Empty:
            continue
        if item is None:
            break
        if stop_event.is_set():
            break
        kcs, name = item
        desired = set(kcs)
        if desired == held:
            continue
        to_press = desired - held
        if not (desired & held) and held:
            for kc in sorted(held):
                keys_obj.up(kc)
                ev_list.append(dict(t=round((time.monotonic() - T0_val)*1000), k="wasd_up", d=kc))
            held.clear()
            time.sleep(random.uniform(0.04, 0.09))
            if stop_event.is_set():
                break
        for kc in sorted(to_press):
            if stop_event.is_set():
                break
            keys_obj.down(kc)
            ev_list.append(dict(t=round((time.monotonic() - T0_val)*1000), k="wasd_down", d=kc))
            held.add(kc)
            if len(to_press) > 1:
                time.sleep(random.uniform(0.02, 0.06))
        if stop_event.is_set():
            break
        for kc in sorted(held - desired):
            keys_obj.up(kc)
            ev_list.append(dict(t=round((time.monotonic() - T0_val)*1000), k="wasd_up", d=kc))
            held.discard(kc)
        if name == "arrived":
            ev_list.append(dict(t=round((time.monotonic() - T0_val)*1000), k="wasd_arrived"))
            break
    release_held()

def worker():
    MSS = getattr(mss, "MSS", None) or mss.mss
    s = MSS()
    p = dict(cfg.get("detector", {}))
    p["corners"] = cfg["map_corners"]
    nvo = nav.Nav(dict(grid=g, N=N, rmax=RMAX, path_len=LOOK, arrive_cells=ARR, max_px=MAXPX, A=Aeff.tolist()))
    if WASD_FLAG:
        keys = Keys()
        controller = WASDController()
        target_uv = None
        wasd_done = False
        last_decision = {"t": -1e9, "key": None}
        last_target = {"uv": None}
        focus_at = {"t": 0.0}
        stall_hist = []
        bypass_until = 0.0
        sent_kcs = ()
        stall_step = 0
        steer_q = queue.Queue()
        threading.Thread(target=steer_worker, args=(keys, steer_q, STOP, ev, T0), daemon=True).start()
        # WASD-FOCUS v9b1
        clicker = Clicker()
        def wasd_focus():
            time.sleep(2.0)
            if STOP.is_set():
                return
            cx = int(GX + WW / 2.0)
            cy = int(GY + WH / 2.0)
            clicker.click(cx, cy)
            ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="wasd_focus", x=cx, y=cy))
            focus_at["t"] = time.monotonic() * 1000
        threading.Thread(target=wasd_focus, daemon=True).start()

    if KEYS_FLAG:
        keys = Keys()
        clicker = Clicker()
        def keys_worker():
            time.sleep(2.0)
            cx = int(GX + WW / 2.0)
            cy = int(GY + WH / 2.0)
            clicker.click(cx, cy)
            ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="click_focus", x=cx, y=cy))
            time.sleep(1.0)
            for kc, name in ((25, "W"), (40, "D"), (39, "S"), (38, "A")):
                if STOP.is_set():
                    break
                keys.press(kc, KEY_HOLD)
                ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="key_attempt", key=name, keycode=kc, ok=True))
                time.sleep(0.5)
        threading.Thread(target=keys_worker, daemon=True).start()
    try:
        while not STOP.is_set() and time.monotonic() - T0 < SECS:
            tw = time.monotonic()
            if OVER.is_set():
                CNT["over"] += 1
                time.sleep(0.12)
                continue
            t = round((tw - T0) * 1000)
            frame = None
            d = None
            try:
                if S["mirror"]:
                    sh = s.grab(FULL)
                    frame = Image.frombytes("RGB", sh.size, sh.bgra, "raw", "BGRX")
                    mm = frame.crop(CROP)
                else:
                    sh = s.grab(MMRECT)
                    mm = Image.frombytes("RGB", sh.size, sh.bgra, "raw", "BGRX")
                d = vmap.read(mm, p)
            except Exception as e:
                CNT["gerr"] += 1
                S["err"] = str(e)[:60]
            rec = dict(t=t, k="tick", uv=None)
            thumb = None
            if d and d.get("player"):
                pl = d["player"]
                um = np.array(pl["uv"], float)
                if not BAS["done"]:
                    bp = TOP + BM @ um
                    BAS["err"] = float(np.hypot(bp[0] - pl["x"], bp[1] - pl["y"]))
                    BAS["ok"] = BAS["err"] <= 1.5
                    BAS["done"] = True
                pg = (um - T) / K
                rec["uv"] = [round(float(um[0]), 5), round(float(um[1]), 5)]
                rec["posraw"] = [round(float(pg[0]), 5), round(float(pg[1]), 5)]
                rec["mmxy"] = [float(pl["x"]), float(pl["y"])]
                if not (0.0 <= pg[0] < 1.0 and 0.0 <= pg[1] < 1.0):
                    CNT["oog"] += 1
                    rec["state"] = "out_of_grid"
                    ST["out_of_grid"] = ST.get("out_of_grid", 0) + 1
                else:
                    cell = zone.cell_of(pg, N)
                    cls = int(g[cell[0], cell[1]])
                    pos = [float(pg[0]), float(pg[1])]
                    sd = 0.0
                    if cls < 0 and SNAP > 0:
                        c2, dd = zone.snap_goal(reach, cell, SNAP)
                        if c2 is not None:
                            sd = float(dd)
                            pos = [(c2[1] + 0.5) / N, (c2[0] + 0.5) / N]
                            CNT["snap"] += 1
                            CNT["snapmax"] = max(CNT["snapmax"], sd)
                    r = nvo.feed(t, pos, [], enav)
                    ST[r["state"]] = ST.get(r["state"], 0) + 1
                    rec.update(pos=[round(v, 5) for v in pos], cell=[cell[0], cell[1]], cls=cls,
                               snap=round(sd, 2), state=r["state"], dist=r["dist"], wp=r["wp"],
                               duv=r["duv"], goal=r["goal"])
                    if r["click"] is not None:
                        raw = Aeff @ np.array(r["duv"], float)
                        ln = float(np.hypot(raw[0], raw[1]))
                        if ln > MAXPX:
                            CNT["clamp"] += 1
                        dx = float(r["click"][0])
                        dy = float(r["click"][1])
                        hpx = CX + dx
                        hpy = CY + dy
                        if inpoly(hpx, hpy):
                            CNT["haz"] += 1
                        if dx >= MX and dy >= MY:
                            CNT["hazbox"] += 1
                        CNT["clearmin"] = min(CNT["clearmin"], polclear(hpx, hpy))
                        if abs(dx) > WW / 2.0 or abs(dy) > WH / 2.0:
                            CNT["outw"] += 1
                        rec.update(click=[int(dx), int(dy)], raw=round(ln, 1),
                                   hint=[round(CX + dx, 1), round(CY + dy, 1)])
                        if CLICK_FLAG:
                            tn = time.monotonic() * 1000.0
                            why = ""
                            if tn - CLICK_ST["last"] < CLICK_MS:
                                why = "rate"
                            elif inpoly(hpx, hpy):
                                why = "romb"
                            elif not (CLICK_BOX[0] <= hpx - GX <= CLICK_BOX[2]):
                                why = "box"
                            elif not (CLICK_BOX[1] <= hpy - GY <= CLICK_BOX[3]):
                                why = "box"
                            else:
                                dv = np.linalg.inv(Aeff) @ np.array([dx, dy], float)
                                cu = [pos[0] + dv[0], pos[1] + dv[1]]
                                ins = (0.0 <= cu[0] < 1.0 and 0.0 <= cu[1] < 1.0)
                                cc = zone.cell_of(cu, N) if ins else None
                                if cc is None:
                                    why = "out_grid"
                                elif int(g[cc[0], cc[1]]) < 0:
                                    why = "cell"
                            ok = False
                            if why == "":
                                try:
                                    if CLICK_ST["c"] is None:
                                        CLICK_ST["c"] = Clicker()
                                    ck = CLICK_ST["c"]
                                    ok = bool(ck.click(int(hpx), int(hpy), hold_ms=CLICK_HOLD))
                                    CLICK_ST["last"] = tn
                                    CLICK_ST["n"] += 1
                                except Exception:
                                    why = "x_err"
                            if why:
                                CLICK_ST["ref"][why] = CLICK_ST["ref"].get(why, 0) + 1
                            rec["bot"] = [int(hpx), int(hpy), int(ok), why]
            else:
                CNT["nofp"] += 1
                rec["state"] = "no_player"
                ST["no_player"] = ST.get("no_player", 0) + 1
            if WASD_FLAG and rec.get("uv") and not wasd_done:
                current = rec["uv"]
                tn = time.monotonic() * 1000
                # STALL-DETECT v9b3
                # STALL-BYPASS v9b4
                is_stalled = False
                if STALL_FLAG:
                    if rec.get("dist") is not None:
                        stall_hist.append((tn, rec["dist"]))
                        while stall_hist and tn - stall_hist[0][0] > STALL_WIN:
                            stall_hist.pop(0)
                    if bypass_until > 0.0:
                        if tn >= bypass_until:
                            bypass_until = 0.0
                            sent_kcs = ()
                            steer_q.put(((), "bypass_end"))
                            ev.append(dict(t=rec["t"], k="wasd_bypass_end"))
                        else:
                            is_stalled = True
                    if (not is_stalled and focus_at["t"] > 0.0
                        and tn - focus_at["t"] >= STALL_WIN
                        and target_uv is not None and len(stall_hist) >= 2
                        and tn - stall_hist[0][0] >= STALL_WIN * 0.9):
                        bp_dvals = [d for _, d in stall_hist]
                        if max(bp_dvals) - min(bp_dvals) < STALL_RANGE:
                            bp_du = [target_uv[0] - current[0], target_uv[1] - current[1]]
                            bp_rank = sorted(controller.dirs, key=lambda z: -(bp_du[0] * z[2][0] + bp_du[1] * z[2][1]))
                            bp_pool = [bp_rank[1], bp_rank[2]]
                            for bp_i in (3, 4):
                                bp_v = bp_rank[bp_i][2]
                                if bp_du[0] * bp_v[0] + bp_du[1] * bp_v[1] >= 0.0:
                                    bp_pool.insert(1, bp_rank[bp_i])
                                    break
                            bp_cand = [z for z in bp_pool if set(z[0]) != set(sent_kcs)]
                            if bp_cand:
                                bp_pick = bp_cand[stall_step % len(bp_cand)]
                                stall_step += 1
                                bp_kcs, bp_name = bp_pick[0], bp_pick[1]
                                bypass_until = tn + BYPASS_MS + random.uniform(-150.0, 150.0)
                                sent_kcs = tuple(bp_kcs)
                                is_stalled = True
                                steer_q.put((bp_kcs, "bypass"))
                                ev.append(dict(t=rec["t"], k="wasd_blocked", reason="dist_stall", dist=rec.get("dist")))
                                ev.append(dict(t=rec["t"], k="wasd_steer", name=bp_name, keys=list(bp_kcs), step=stall_step))
                                stall_hist = []
                if not is_stalled:
                    # NAV-TARGET v9b2
                    if WASD_TGT == "wp":
                        wpc = rec.get("wp")
                        if wpc:
                            wpu = [(wpc[1] + 0.5) / N, (wpc[0] + 0.5) / N]
                            target_uv = [float(K * wpu[0] + T[0]), float(K * wpu[1] + T[1])]
                            if target_uv != last_target["uv"]:
                                last_target["uv"] = target_uv
                                ev.append(dict(t=rec["t"], k="wasd_target", uv=target_uv, src="wp", cell=list(wpc)))
                        else:
                            target_uv = None
                            if last_target["uv"] is not None:
                                last_target["uv"] = None
                                steer_q.put(((), "idle"))
                                ev.append(dict(t=rec["t"], k="wasd_nowp", state=rec.get("state")))
                    elif target_uv is None:
                        # цель = 8 клеток на север от старта
                        target_uv = [current[0], current[1] - 0.031]
                        ev.append(dict(t=rec["t"], k="wasd_target", uv=target_uv, src="fixed"))
                    if target_uv is not None and tn - last_decision["t"] >= 2500:
                        res = controller.decide8(current, target_uv, arrive_uv=ARRIVE_UV)
                        if res:
                            kcs, name = res
                            steer_q.put((kcs, name))
                            sent_kcs = tuple(kcs)
                            ev.append(dict(t=rec["t"], k="wasd_attempt", keys=list(kcs), name=name))
                            last_decision["t"] = tn
                            last_decision["key"] = name
                        else:
                            if WASD_TGT == "wp":
                                steer_q.put(((), "idle"))
                                ev.append(dict(t=rec["t"], k="wasd_wpreach"))
                            else:
                                wasd_done = True
                                steer_q.put(((), "arrived"))
            rows.append(rec)
            ticks.append((time.monotonic() - tw) * 1000)
            if frame is not None and S["mirror"]:
                sc = S["scale"]
                thumb = frame.resize((max(8, int(WW * sc)), max(8, int(WH * sc))), Image.BILINEAR)
            try:
                Q.put_nowait((rec, thumb))
            except queue.Full:
                try:
                    Q.get_nowait()
                except queue.Empty:
                    pass
                try:
                    Q.put_nowait((rec, thumb))
                except queue.Full:
                    pass
            sl = 1.0 / max(2.0, S["hz"]) - (time.monotonic() - tw)
            time.sleep(max(0.005, sl))
    finally:
        s.close()
def hx(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
def mix(a, b, f):
    x, y = hx(a), hx(b)
    return "#%02x%02x%02x" % tuple(int(x[i] + (y[i] - x[i]) * f) for i in range(3))
def sector(dx, dy):
    if abs(dx) < 12 and abs(dy) < 12:
        return "В ЦЕНТРЕ"
    a = math.degrees(math.atan2(dy, dx))
    names = ["→ ВПРАВО", "↘ ВНИЗ-ВПРАВО", "↓ ВНИЗ", "↙ ВНИЗ-ВЛЕВО", "← ВЛЕВО", "↖ ВВЕРХ-ВЛЕВО", "↑ ВВЕРХ", "↗ ВВЕРХ-ВПРАВО"]
    return names[int(((a + 22.5) % 360) // 45)]
F9 = ("DejaVu Sans", 9)
F10 = ("DejaVu Sans", 10)
F12 = ("DejaVu Sans", 12, "bold")
F16 = ("DejaVu Sans", 15, "bold")
class Hud:
    def __init__(self, root):
        self.root = root
        self.reg = []
        self.photo = None
        self.last = None
        self.seen = 0
        self.rip = []
        self.tr = []
        self.lst = ""
        self.ovl = False
        self.exp = 0
        root.title("OD — КУДА КЛИКАТЬ")
        root.configure(bg=P["bg"])
        root.geometry("+%d+%d" % (HUDX, HUDY))
        root.resizable(False, False)
        root.maxsize(int(HUDW), int(AVH))
        root.attributes("-topmost", True)
        self.sty = ttk.Style(root)
        self.sty.theme_use("clam")
        top = tk.Frame(root, bg=P["surf"])
        top.pack(fill="x")
        self.reg.append((top, "surf"))
        h = tk.Label(top, text="● КУДА КЛИКАТЬ", bg=P["surf"], fg=P["acc"], font=F12)
        h.pack(side="left", padx=10, pady=6)
        self.reg.append((h, "acc"))
        self.clk = tk.Label(top, text="00:00", bg=P["surf"], fg=P["mut"], font=F10)
        self.clk.pack(side="right", padx=10)
        self.reg.append((self.clk, "mut"))
        self.cv = tk.Canvas(root, bg=P["bg"], highlightthickness=1, highlightbackground=P["line"], bd=0)
        self.cv.pack(padx=8, pady=6)
        self.reg.append((self.cv, "cv"))
        self.mk()
        hud = tk.Frame(root, bg=P["surf"])
        hud.pack(fill="x", padx=8)
        self.reg.append((hud, "surf"))
        self.lstate = tk.Label(hud, text="ЗАПУСК…", bg=P["surf"], fg=P["acc"], font=F16, anchor="w")
        self.lstate.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(6, 0))
        self.reg.append((self.lstate, "acc"))
        self.ldir = tk.Label(hud, text="—", bg=P["surf"], fg=P["warm"], font=F12, anchor="w")
        self.ldir.grid(row=1, column=0, sticky="w", padx=8)
        self.reg.append((self.ldir, "warm"))
        self.lnum = tk.Label(hud, text="dist — · клик — px", bg=P["surf"], fg=P["txt"], font=F10, anchor="e")
        self.lnum.grid(row=2, column=0, columnspan=3, sticky="w", padx=8)
        self.reg.append((self.lnum, "txt"))
        self.lmet = tk.Label(hud, text="тик — мс · clamp 0 · твой клик —", bg=P["surf"], fg=P["mut"], font=F9, anchor="w")
        self.lmet.grid(row=3, column=0, columnspan=3, sticky="w", padx=8, pady=(0, 6))
        self.reg.append((self.lmet, "mut"))
        ctl = tk.Frame(root, bg=P["surf"])
        ctl.pack(fill="x", padx=8, pady=6)
        self.reg.append((ctl, "surf"))
        ctl.columnconfigure(1, weight=1)
        self.svals = {}
        self.slider(ctl, 0, "Размер точки", 10, 44, int(S["dot"]), "dot")
        self.slider(ctl, 1, "Масштаб", 18, int(SCMAX * 100), int(SC0 * 100), "scale")
        self.slider(ctl, 2, "Затемнить фон", 0, 3, 1, "dim")
        self.slider(ctl, 3, "Пульсация", 0, 100, 55, "pulse")
        self.slider(ctl, 4, "Частота, Гц", 4, 20, HZ, "hz")
        chk = tk.Frame(root, bg=P["surf"])
        chk.pack(fill="x", padx=8)
        self.reg.append((chk, "surf"))
        self.check(chk, 0, 0, "Зеркало игры", "mirror")
        self.check(chk, 0, 1, "Луч прицела", "line")
        self.check(chk, 1, 0, "След точек", "trail")
        self.check(chk, 1, 1, "Зона миникарты", "zone")
        self.check(chk, 2, 0, "Сетка/компас", "grid")
        row = tk.Frame(root, bg=P["surf"])
        row.pack(fill="x", padx=8, pady=(4, 0))
        self.reg.append((row, "surf"))
        lt = tk.Label(row, text="Тема", bg=P["surf"], fg=P["mut"], font=F9)
        lt.pack(side="left", padx=(8, 4))
        self.reg.append((lt, "mut"))
        self.tv = tk.StringVar(value=S["theme"])
        self.cmb = ttk.Combobox(row, textvariable=self.tv, values=list(TH.keys()), width=9, state="readonly", style="Hud.TCombobox", font=F9)
        self.cmb.pack(side="left")
        self.cmb.bind("<<ComboboxSelected>>", lambda e: self.theme(self.tv.get()))
        self.bcol = self.btn(row, "Цвет точки", self.pick, P["over"], P["txt"])
        self.bcol.pack(side="left", padx=6)
        self.bpause = self.btn(row, "Пауза", self.pause, P["over"], P["txt"])
        self.bpause.pack(side="right", padx=8)
        bar = tk.Frame(root, bg=P["bg"])
        bar.pack(fill="x", padx=8, pady=6)
        self.reg.append((bar, "bg"))
        self.btn(bar, "Сброс", self.reset, P["over"], P["txt"]).pack(side="left", expand=True, fill="x", padx=2)
        self.btn(bar, "Снимок PNG", self.export, P["cool"], "#08131a").pack(side="left", expand=True, fill="x", padx=2)
        self.btn(bar, "СТОП", self.stop, BADC, "#1a0603").pack(side="left", expand=True, fill="x", padx=2)
        fw = tk.Frame(root, bg=P["surf"])
        fw.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.reg.append((fw, "surf"))
        self.feed = tk.Text(fw, height=5, width=12, bg=P["over"], fg=P["mut"], font=("DejaVu Sans Mono", 8), bd=0, highlightthickness=0, state="disabled", wrap="none")
        self.feed.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        self.reg.append((self.feed, "text"))
        self.sb = ttk.Scrollbar(fw, orient="vertical", command=self.feed.yview, style="Hud.Vertical.TScrollbar")
        self.sb.pack(side="right", fill="y", padx=(0, 4), pady=6)
        self.feed.configure(yscrollcommand=self.sb.set)
        self.feed.tag_config("ok", foreground=OKC)
        self.feed.tag_config("warn", foreground=P["acc"])
        self.feed.tag_config("bad", foreground=BADC)
        self.theme(S["theme"])
        self.setscale(SC0)
        self.fit()
        self.say("превью вне игры · бот НЕ кликает", "ok")
        self.say("look %d · max_px %.0f · snap %d" % (LOOK, MAXPX, SNAP), "")
    def mk(self):
        c = self.cv
        self.bg = c.create_rectangle(0, 0, 10, 10, fill=P["over"], outline="")
        self.im = c.create_image(0, 0, anchor="nw", state="hidden")
        self.dim = c.create_rectangle(0, 0, 10, 10, fill="#000000", outline="", stipple="gray25")
        self.grid = []
        for i in range(6):
            self.grid.append(c.create_line(0, 0, 0, 0, fill=P["line"], dash=(2, 4)))
        self.gtxt = []
        for t in ("ВВЕРХ", "ВНИЗ", "ЛЕВО", "ПРАВО"):
            self.gtxt.append(c.create_text(0, 0, text=t, fill=P["mut"], font=("DejaVu Sans", 7)))
        self.zon = c.create_rectangle(0, 0, 0, 0, outline=P["mut"], width=1, dash=(2, 3), fill="", state="hidden")
        self.zonp = c.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, outline=BADC, width=2, dash=(4, 3), fill=BADC, stipple="gray12")
        self.zont = c.create_text(0, 0, text="НЕ КЛИКАТЬ", fill=BADC, font=("DejaVu Sans", 7, "bold"))
        self.trail = [c.create_oval(0, 0, 0, 0, fill=P["acc"], outline="", state="hidden") for i in range(10)]
        self.aim = c.create_line(0, 0, 0, 0, fill=P["acc"], width=2, dash=(7, 4), arrow="last", arrowshape=(11, 13, 5))
        self.goal = c.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, fill=OKC, outline="#06210f", width=1, state="hidden")
        self.plr = c.create_oval(0, 0, 0, 0, outline=P["cool"], width=2, state="hidden")
        self.ctr = c.create_oval(0, 0, 0, 0, outline=P["cool"], width=2)
        self.ctr2 = c.create_line(0, 0, 0, 0, fill=P["cool"], width=1)
        self.rips = [c.create_oval(0, 0, 0, 0, outline="#ffffff", width=2, state="hidden") for i in range(4)]
        self.glow = c.create_oval(0, 0, 0, 0, outline="#fff27a", width=3)
        self.dot = c.create_oval(0, 0, 0, 0, fill=DOT0, outline="#2a1e00", width=1, stipple="gray50")
        self.core = c.create_oval(0, 0, 0, 0, fill="#fffbe0", outline="")
        self.cur1 = c.create_line(0,0,0,0, fill="#ffffff", width=2, state="hidden")
        self.cur2 = c.create_line(0,0,0,0, fill="#ffffff", width=2, state="hidden")
        self.curw = c.create_text(0,0, text="КУРСОР ВНЕ ИГРЫ - КЛИК НЕ ДОЙДЁТ", fill=BADC, font=("DejaVu Sans",10,"bold"), state="hidden")
        self.dtx = c.create_text(0, 0, text="", fill="#1a1200", font=("DejaVu Sans", 9, "bold"))
        self.dtx2 = c.create_text(0, 0, text="", fill="#fff6c9", font=("DejaVu Sans", 9, "bold"))
        self.ban = c.create_rectangle(0, 0, 0, 0, fill="#000000", outline=P["acc"], stipple="gray50", state="hidden")
        self.bant = c.create_text(0, 0, text="", fill=P["acc"], font=F12, state="hidden")
    def btn(self, par, text, cmd, bg, fg):
        b = tk.Button(par, text=text, command=cmd, bg=bg, fg=fg, font=F9, relief="flat", bd=0,
                      activebackground=P["acc"], activeforeground="#101010", cursor="hand2", padx=8, pady=5)
        b.bind("<Enter>", lambda e: b.configure(bg=mix(bg, "#ffffff", 0.18)))
        b.bind("<Leave>", lambda e: b.configure(bg=bg))
        return b
    def slider(self, par, r, name, lo, hi, val, key):
        l = tk.Label(par, text=name, bg=P["surf"], fg=P["mut"], font=F9, anchor="w", width=13)
        l.grid(row=r, column=0, sticky="w", padx=(8, 2), pady=1)
        self.reg.append((l, "mut"))
        v = tk.Label(par, text="", bg=P["surf"], fg=P["txt"], font=F9, width=6, anchor="e")
        v.grid(row=r, column=2, sticky="e", padx=(2, 8))
        self.reg.append((v, "txt"))
        sc = tk.Scale(par, from_=lo, to=hi, orient="horizontal", showvalue=False, bg=P["surf"],
                      fg=P["txt"], troughcolor=P["over"], activebackground=P["acc"], highlightthickness=0,
                      bd=0, sliderlength=16, width=9, length=140,
                      command=lambda x: self.onslide(key, float(x), v))
        sc.grid(row=r, column=1, sticky="we", pady=1)
        sc.set(val)
        self.reg.append((sc, "scale"))
        self.svals[key] = sc
        self.onslide(key, float(val), v)
    def onslide(self, key, x, lab):
        if key == "scale":
            S[key] = round(x / 100.0, 3)
            lab.configure(text="%.2f" % S[key])
            self.setscale(S[key])
            return
        if key == "dim":
            S[key] = x
            lab.configure(text="%d%%" % (int(x) * 25))
            self.cv.itemconfig(self.dim, stipple=("gray12", "gray25", "gray50", "gray75")[int(x)] if x > 0 else "", state="normal" if x > 0 else "hidden")
            return
        S[key] = x
        lab.configure(text="%d" % int(x))
    def check(self, par, r, c, name, key):
        var = tk.BooleanVar(value=S[key])
        b = tk.Checkbutton(par, text=name, variable=var, bg=P["surf"], fg=P["txt"], font=F9,
                           selectcolor=P["over"], activebackground=P["surf"], activeforeground=P["acc"],
                           highlightthickness=0, bd=0, anchor="w",
                           command=lambda: self.oncheck(key, var))
        b.grid(row=r, column=c, sticky="w", padx=8, pady=1)
        par.columnconfigure(c, weight=1)
        self.reg.append((b, "check"))
        setattr(self, "v_" + key, var)
    def oncheck(self, key, var):
        S[key] = bool(var.get())
        if key == "mirror":
            self.say("зеркало " + ("вкл" if S[key] else "выкл (схема)"), "")
    def setscale(self, v):
        mw = int(WW * v)
        mh = int(WH * v)
        self.mw, self.mh = mw, mh
        self.cv.configure(width=mw, height=mh)
        self.cv.coords(self.bg, 0, 0, mw, mh)
        self.cv.coords(self.dim, 0, 0, mw, mh)
    def fit(self):
        for i in range(14):
            self.root.update_idletasks()
            if self.root.winfo_reqheight() <= AVH or S["scale"] <= 0.18:
                break
            ns = round(max(0.18, S["scale"] - 0.02), 3)
            self.svals["scale"].set(int(ns * 100))
        self.root.update_idletasks()
        for i in range(14):
            if self.root.winfo_reqwidth() <= HUDW or S["scale"] <= 0.18:
                break
            ns = round(max(0.18, S["scale"] - 0.02), 3)
            self.svals["scale"].set(int(ns * 100))
            self.root.update_idletasks()
        self.root.update_idletasks()
        hh = min(int(self.root.winfo_reqheight()), int(AVH))
        self.root.geometry("%dx%d+%d+%d" % (int(HUDW), hh, int(HUDX), int(HUDY)))
        self.root.update_idletasks()
    def theme(self, name):
        S["theme"] = name
        P.update(TH[name])
        self.root.configure(bg=P["bg"])
        for wd, role in self.reg:
            if role == "surf":
                wd.configure(bg=P["surf"])
            elif role == "bg":
                wd.configure(bg=P["bg"])
            elif role == "cv":
                wd.configure(bg=P["bg"], highlightbackground=P["line"])
            elif role == "text":
                wd.configure(bg=P["over"], fg=P["mut"])
            elif role == "check":
                wd.configure(bg=P["surf"], fg=P["txt"], selectcolor=P["over"], activebackground=P["surf"], activeforeground=P["acc"])
            elif role == "scale":
                wd.configure(bg=P["surf"], fg=P["txt"], troughcolor=P["over"], activebackground=P["acc"])
            else:
                wd.configure(fg=P[role])
        for wd, role in self.reg:
            if role in ("surf", "bg", "cv", "text"):
                wd.configure(bg=P["surf"] if role == "surf" else (P["over"] if role == "text" else P["bg"]))
        self.sty.configure("Hud.Vertical.TScrollbar", background=P["over"], troughcolor=P["bg"],
                           bordercolor=P["line"], arrowcolor=P["acc"], darkcolor=P["over"], lightcolor=P["over"], relief="flat", width=10)
        self.sty.map("Hud.Vertical.TScrollbar", background=[("active", P["acc"])])
        self.sty.configure("Hud.TCombobox", fieldbackground=P["over"], background=P["over"], foreground=P["txt"],
                           arrowcolor=P["acc"], bordercolor=P["line"], lightcolor=P["over"], darkcolor=P["over"], selectbackground=P["over"], selectforeground=P["txt"])
        self.cv.itemconfig(self.bg, fill=P["over"])
        for i in self.grid:
            self.cv.itemconfig(i, fill=P["line"])
        for t in self.gtxt:
            self.cv.itemconfig(t, fill=P["mut"])
        self.cv.itemconfig(self.aim, fill=P["acc"])
        self.cv.itemconfig(self.ban, outline=P["acc"])
        self.cv.itemconfig(self.bant, fill=P["acc"])
        for i in self.trail:
            self.cv.itemconfig(i, fill=P["acc"])
        self.feed.tag_config("warn", foreground=P["acc"])
    def pick(self):
        c = colorchooser.askcolor(color=S["dotcol"], title="Цвет точки клика", parent=self.root)
        if c and c[1]:
            S["dotcol"] = c[1]
            self.cv.itemconfig(self.dot, fill=c[1])
            self.cv.itemconfig(self.glow, outline=mix(c[1], "#ffffff", 0.55))
            self.say("цвет точки " + c[1], "")
    def pause(self):
        S["pause"] = not S["pause"]
        self.bpause.configure(text="Продолжить" if S["pause"] else "Пауза")
        self.say("картинка " + ("заморожена" if S["pause"] else "живая"), "warn")
    def reset(self):
        self.svals["dot"].set(26)
        self.svals["scale"].set(int(SC0 * 100))
        self.svals["dim"].set(1)
        self.svals["pulse"].set(55)
        self.svals["hz"].set(HZ)
        for k in ("mirror", "line", "trail", "zone", "grid"):
            getattr(self, "v_" + k).set(True)
            S[k] = True
        S["dotcol"] = DOT0
        self.cv.itemconfig(self.dot, fill=DOT0)
        self.cv.itemconfig(self.glow, outline="#fff27a")
        self.tv.set("Уголь")
        self.theme("Уголь")
        self.say("сброс к заводским", "ok")
    def stop(self):
        self.say("СТОП — пишу лог", "warn")
        STOP.set()
    def say(self, txt, tag):
        self.feed.configure(state="normal")
        self.feed.insert("end", "%5.1f  %s\n" % (time.monotonic() - T0, txt), tag if tag else "")
        if int(self.feed.index("end-1c").split(".")[0]) > 300:
            self.feed.delete("1.0", "60.0")
        self.feed.see("end")
        self.feed.configure(state="disabled")
    def export(self):
        sc = S["scale"] * 2.0
        mw, mh = int(WW * sc), int(WH * sc)
        r = self.last or {}
        img = Image.new("RGB", (mw, mh), hx(P["over"]))
        if self.photo is not None and S["mirror"]:
            try:
                img = self.lastthumb.resize((mw, mh), Image.BILINEAR)
            except Exception:
                pass
        dr = ImageDraw.Draw(img)
        dr.rectangle([MOX * sc, MOY * sc, (MOX + MW) * sc, (MOY + MH) * sc], outline=hx(BADC), width=2)
        cx, cy = mw / 2.0, mh / 2.0
        dr.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], outline=hx(P["cool"]), width=2)
        if r.get("click"):
            px = cx + r["click"][0] * sc
            py = cy + r["click"][1] * sc
            rr = S["dot"] * 2
            dr.line([cx, cy, px, py], fill=hx(P["acc"]), width=3)
            dr.ellipse([px - rr, py - rr, px + rr, py + rr], fill=hx(S["dotcol"]), outline=(42, 30, 0), width=3)
            dr.text((px + rr + 6, py - 6), "%d px" % int(r.get("raw", 0)), fill=(255, 246, 201))
        dr.text((8, 8), "OD mapbench  state=%s  dist=%s" % (r.get("state"), r.get("dist")), fill=hx(P["txt"]))
        os.makedirs("shots", exist_ok=True)
        name = "shots/hud_%s.png" % time.strftime("%Y%m%d_%H%M%S")
        img.save(name)
        self.exp += 1
        self.say("снимок " + name, "ok")
    def apply(self, rec, thumb):
        self.last = rec
        self.lastthumb = thumb
        sc = S["scale"]
        mw, mh = self.mw, self.mh
        cx, cy = mw / 2.0, mh / 2.0
        if thumb is not None and S["mirror"]:
            self.photo = ImageTk.PhotoImage(thumb)
            self.cv.itemconfig(self.im, image=self.photo, state="normal")
            self.cv.itemconfig(self.bg, state="hidden")
        else:
            self.cv.itemconfig(self.im, state="hidden")
            self.cv.itemconfig(self.bg, state="normal")
        on = S["grid"]
        gl = [(cx, 0, cx, mh), (0, cy, mw, cy), (0, cy - cx * 0.676, mw, cy + (mw - cx) * 0.676),
              (0, cy + cx * 0.676, mw, cy - (mw - cx) * 0.676), (cx * 0.5, 0, cx * 0.5, mh), (cx * 1.5, 0, cx * 1.5, mh)]
        for i, it in enumerate(self.grid):
            self.cv.coords(it, *gl[i])
            self.cv.itemconfig(it, state="normal" if on else "hidden")
        gp = [(cx, 10), (cx, mh - 10), (24, cy), (mw - 26, cy)]
        for i, it in enumerate(self.gtxt):
            self.cv.coords(it, *gp[i])
            self.cv.itemconfig(it, state="normal" if on else "hidden")
        zx0, zy0, zx1, zy1 = MOX * sc, MOY * sc, (MOX + MW) * sc, (MOY + MH) * sc
        self.cv.coords(self.zon, zx0, zy0, zx1, zy1)
        pflat = []
        for pc in POLY:
            pflat.append((pc[0] - GX) * sc)
            pflat.append((pc[1] - GY) * sc)
        self.cv.coords(self.zonp, *pflat)
        self.cv.coords(self.zont, (POLY[0][0] - GX) * sc, (POLY[0][1] - GY) * sc + 12)
        self.cv.itemconfig(self.zon, state="hidden")
        self.cv.itemconfig(self.zonp, state="normal" if S["zone"] else "hidden", fill=BADC if S["zone"] else "", stipple="gray12" if S["zone"] else "")
        self.cv.itemconfig(self.zont, state="normal" if S["zone"] else "hidden")
        self.cv.coords(self.ctr, cx - 6, cy - 6, cx + 6, cy + 6)
        self.cv.coords(self.ctr2, cx - 11, cy, cx + 11, cy)
        if rec.get("mmxy"):
            px = (MOX + rec["mmxy"][0]) * sc
            py = (MOY + rec["mmxy"][1]) * sc
            self.cv.coords(self.plr, px - 7, py - 7, px + 7, py + 7)
            self.cv.itemconfig(self.plr, state="normal")
        else:
            self.cv.itemconfig(self.plr, state="hidden")
        if BAS["ok"] and rec.get("goal"):
            gu = K * np.array(rec["goal"], float) + T
            gp2 = TOP + BM @ gu
            gx = (MOX + float(gp2[0])) * sc
            gy = (MOY + float(gp2[1])) * sc
            self.cv.coords(self.goal, gx, gy - 8, gx + 7, gy, gx, gy + 8, gx - 7, gy)
            self.cv.itemconfig(self.goal, state="normal")
        else:
            self.cv.itemconfig(self.goal, state="hidden")
        st = rec.get("state", "no_player")
        self.lstate.configure(text=RU.get(st, st), fg=OKC if st == "arrived" else (P["acc"] if st == "moving" else BADC))
        if rec.get("click"):
            dx, dy = rec["click"]
            px, py = cx + dx * sc, cy + dy * sc
            self.dx, self.dy, self.px, self.py = dx, dy, px, py
            self.has = True
            self.cv.coords(self.aim, cx, cy, px, py)
            self.cv.itemconfig(self.aim, state="normal" if S["line"] else "hidden")
            self.ldir.configure(text=sector(dx, dy) + "  ·  %d px" % int(rec["raw"]))
            self.lnum.configure(text="dist %s · клик (%d, %d)" % (rec.get("dist"), dx, dy))
            if S["trail"]:
                self.tr.append((px, py))
                self.tr = self.tr[-10:]
            for i, it in enumerate(self.trail):
                if S["trail"] and i < len(self.tr) - 1:
                    tx, ty = self.tr[i]
                    rr = 3 + i * 0.4
                    self.cv.coords(it, tx - rr, ty - rr, tx + rr, ty + rr)
                    self.cv.itemconfig(it, state="normal", fill=mix(P["bg"], P["acc"], 0.25 + 0.06 * i))
                else:
                    self.cv.itemconfig(it, state="hidden")
            self.cv.itemconfig(self.dtx, text="%d px" % int(rec["raw"]))
            self.cv.itemconfig(self.dtx2, text="%d px" % int(rec["raw"]))
        else:
            self.has = False
            for it in (self.aim, self.glow, self.dot, self.core, self.dtx, self.dtx2):
                self.cv.itemconfig(it, state="hidden")
            for it in self.trail:
                self.cv.itemconfig(it, state="hidden")
            self.ldir.configure(text="—")
            self.lnum.configure(text="dist %s" % rec.get("dist"))
        if st != self.lst:
            self.lst = st
            self.say("состояние: " + RU.get(st, st), "ok" if st in ("moving", "arrived") else "warn")
        if st != "moving" and st is not None:
            self.cv.coords(self.ban, 0, mh / 2 - 22, mw, mh / 2 + 22)
            self.cv.coords(self.bant, mw / 2, mh / 2)
            self.cv.itemconfig(self.bant, text=RU.get(st, st))
            self.cv.itemconfig(self.ban, state="normal")
            self.cv.itemconfig(self.bant, state="normal")
        else:
            self.cv.itemconfig(self.ban, state="hidden")
            self.cv.itemconfig(self.bant, state="hidden")
    def animate(self):
        t = time.monotonic()
        wx, wy = self.root.winfo_pointerxy()
        sc = S["scale"]
        if GX <= wx <= GX + WW and GY <= wy <= GY + WH:
            px = (wx - GX) * sc
            py = (wy - GY) * sc
            self.cv.coords(self.cur1, px-14, py, px+14, py)
            self.cv.coords(self.cur2, px, py-14, px, py+14)
            self.cv.itemconfig(self.cur1, state="normal")
            self.cv.itemconfig(self.cur2, state="normal")
            self.cv.itemconfig(self.curw, state="hidden")
        else:
            self.cv.itemconfig(self.cur1, state="hidden")
            self.cv.itemconfig(self.cur2, state="hidden")
            self.cv.coords(self.curw, self.mw/2.0, 20)
            self.cv.itemconfig(self.curw, state="normal")
        if getattr(self, "has", False) and not S["pause"]:
            sp = S["pulse"] / 100.0
            k = 1.0 + 0.16 * sp * math.sin(t * (2.0 + 7.0 * sp))
            rr = S["dot"] * k
            px, py = self.px, self.py
            self.cv.coords(self.dot, px - rr, py - rr, px + rr, py + rr)
            gr = rr + 3 + 2 * sp * (0.5 + 0.5 * math.sin(t * (2.0 + 7.0 * sp) + 1.2))
            self.cv.coords(self.glow, px - gr, py - gr, px + gr, py + gr)
            self.cv.coords(self.core, px - rr * 0.26, py - rr * 0.34, px + rr * 0.10, py - rr * 0.02)
            self.cv.coords(self.dtx, px + 1, py + rr + 12)
            self.cv.coords(self.dtx2, px, py + rr + 11)
            for it in (self.glow, self.dot, self.core, self.dtx, self.dtx2):
                self.cv.itemconfig(it, state="normal")
        while self.seen < len(ev):
            e = ev[self.seen]
            self.seen += 1
            if e["k"] == "press" and e["b"] == 1:
                ux, uy = e["x"] - CX, e["y"] - CY
                sc = S["scale"]
                self.rip.append([t, self.mw / 2.0 + ux * sc, self.mh / 2.0 + uy * sc])
                self.rip = self.rip[-4:]
                ang = -1.0
                if getattr(self, "has", False):
                    a1 = math.atan2(self.dy, self.dx)
                    a2 = math.atan2(uy, ux)
                    ang = abs(math.degrees((a1 - a2 + math.pi) % (2 * math.pi) - math.pi))
                self.lastang = ang
                self.say("твой клик (%d,%d) · расх. %s" % (int(ux), int(uy), ("%.0f°" % ang) if ang >= 0 else "—"), "ok" if 0 <= ang <= 25 else "warn")
        for i, it in enumerate(self.rips):
            if i < len(self.rip):
                age = t - self.rip[i][0]
                if age < 0.9:
                    rr = 5 + age * 34
                    _, rx, ry = self.rip[i]
                    self.cv.coords(it, rx - rr, ry - rr, rx + rr, ry + rr)
                    self.cv.itemconfig(it, state="normal", outline=mix("#ffffff", P["bg"], min(1.0, age / 0.9)), width=max(1, int(3 - age * 3)))
                else:
                    self.cv.itemconfig(it, state="hidden")
            else:
                self.cv.itemconfig(it, state="hidden")
        el = time.monotonic() - T0
        self.clk.configure(text="%02d:%02d" % (int(el) // 60, int(el) % 60))
        if ticks:
            self.lmet.configure(text="тик %.0f мс · clamp %d · snap %d · твой клик %s" % (
                float(np.median(ticks[-40:])), CNT["clamp"], CNT["snap"],
                ("%.0f°" % self.lastang) if getattr(self, "lastang", -1) >= 0 else "—"))
    def checkover(self):
        x = self.root.winfo_rootx()
        y = self.root.winfo_rooty()
        ww = self.root.winfo_width()
        hh = self.root.winfo_height()
        geo = (int(x), int(y), int(ww), int(hh))
        if geo != getattr(self, "geo", None):
            self.geo = geo
            ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="geom", x=geo[0], y=geo[1], w=geo[2], h=geo[3]))
        bad = not (x + ww <= GX or x >= GX + WW or y + hh <= GY or y >= GY + WH)
        if bad != self.ovl:
            self.ovl = bad
            ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="ovl", v=int(bad), x=geo[0], y=geo[1], w=geo[2], h=geo[3]))
            if bad:
                OVER.set()
                self.say("ПРЕВЮ НАКРЫЛО ИГРУ — ОТОДВИНЬ ОКНО", "bad")
                self.cv.itemconfig(self.bant, text="ОТОДВИНЬ ОКНО ОТ ИГРЫ")
                self.cv.itemconfig(self.ban, state="normal")
                self.cv.itemconfig(self.bant, state="normal")
            else:
                OVER.clear()
                self.say("превью снова вне игры", "ok")
    def pump(self):
        if STOP.is_set():
            self.root.quit()
            return
        item = None
        while True:
            try:
                item = Q.get_nowait()
            except queue.Empty:
                break
        if item and not S["pause"]:
            self.apply(item[0], item[1])
        self.animate()
        if not hasattr(self, "cur1"):
            self.cur1 = self.cv.create_line(0,0,0,0, fill="#ffffff", width=2)
            self.cur2 = self.cv.create_line(0,0,0,0, fill="#ffffff", width=2)
            self.curw = self.cv.create_text(0,0,text="", fill=BADC, font=("DejaVu Sans",9,"bold"))
        wx, wy = self.root.winfo_pointerxy()
        sc = S["scale"]
        if GX <= wx <= GX + WW and GY <= wy <= GY + WH:
            px = (wx - GX) * sc
            py = (wy - GY) * sc
            self.cv.coords(self.cur1, px-10, py, px+10, py)
            self.cv.coords(self.cur2, px, py-10, px, py+10)
            self.cv.itemconfig(self.cur1, state="normal")
            self.cv.itemconfig(self.cur2, state="normal")
            self.cv.itemconfig(self.curw, text="")
        else:
            self.cv.itemconfig(self.cur1, state="hidden")
            self.cv.itemconfig(self.cur2, state="hidden")
            self.cv.coords(self.curw, self.mw/2.0, 12)
            self.cv.itemconfig(self.curw, text="КУРСОР ВНЕ ИГРЫ - КЛИК НЕ ДОЙДЁТ")
        self.checkover()
        self.root.after(16, self.pump)
root = tk.Tk()
hud = Hud(root)
root.protocol("WM_DELETE_WINDOW", hud.stop)
wk = threading.Thread(target=worker, daemon=True)
wk.start()
root.after(60, hud.pump)
print("POEHALI %d c: klikaj po ZHYOLTOJ TOCHKE, dozhdis ostanovki 2-3 c, sleduyushhij klik." % SECS)
try:
    root.mainloop()
except KeyboardInterrupt:
    print("stop by Ctrl+C")
finally:
    STOP.set()
    if KEYS_FLAG or WASD_FLAG:
        try:
            Keys().release_all()
        except Exception:
            pass
    wk.join(timeout=2.0)
    try:
        root.destroy()
    except Exception:
        pass
    ctrl = display.Display()
    ctrl.record_disable_context(ctx)
    ctrl.flush()
    th.join(timeout=3)
    rec_dpy.record_free_context(ctx)
os.makedirs("logs", exist_ok=True)
name = "logs/mapbench_%s.jsonl" % time.strftime("%Y%m%d_%H%M%S")
meta = dict(k="meta", win=w, mm_box=[bx0, by0, bx1, by1], corners=cfg["map_corners"], center=[CX, CY],
            frame_k=K, frame_t=T.tolist(), look=LOOK, max_px=MAXPX, rmax=RMAX, arrive=ARR, snap=SNAP,
            A_eff=Aeff.tolist(), exits_nav=enav, main_cells=int(reach.sum()), ref=REF, secs=SECS,
            hud=dict(strip=STP, scale=S["scale"], basis_ok=BAS["ok"], basis_err=BAS["err"], theme=S["theme"], geo=list(getattr(hud, "geo", ())), hudw=int(HUDW), poly=POLY))
with open(name, "w") as f:
    f.write(json.dumps(meta) + "\n")
    for r in sorted(ev + rows, key=lambda q: q["t"]):
        f.write(json.dumps(r) + "\n")
dists = [r["dist"] for r in rows if r.get("dist") is not None]
print("TICKS %d with_player %d states %s" % (len(rows), sum(1 for r in rows if r.get("uv")), ST))
print("CLAMP %d mm_romb %d mm_box %d clear_min %.1f outside %d out_of_grid %d snap %d max %.1f" % (CNT["clamp"], CNT["haz"], CNT["hazbox"], min(CNT["clearmin"], 9999.0), CNT["outw"], CNT["oog"], CNT["snap"], CNT["snapmax"]))
print("HUD overlap %d geo %s grab_err %d no_player %d basis_ok %s err %.2f exports %d" % (CNT["over"], getattr(hud, "geo", None), CNT["gerr"], CNT["nofp"], BAS["ok"], BAS["err"], hud.exp))
if dists:
    print("DIST first %d last %d min %d" % (dists[0], dists[-1], min(dists)))
print("CLICKS LMB %d" % sum(1 for e in ev if e["k"] == "press" and e["b"] == 1))
if ticks:
    print("TICK ms med %.1f p90 %.1f max %.1f" % (float(np.median(ticks)), float(np.percentile(ticks, 90)), max(ticks)))
print("saved", name)
print("=== MAPBENCH_DONE ===")
