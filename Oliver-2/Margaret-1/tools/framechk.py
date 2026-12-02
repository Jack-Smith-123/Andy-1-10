# MARGARET-FRAMECHK v2
import os, sys, json, numpy as np, mss
from PIL import Image
from Xlib import display
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
sys.path.insert(0, os.path.join(R, "tools"))
from live import win
from margaret import map as vmap

cfg = json.load(open("config.json"))
w = win()
if not w:
    sys.exit("NO game window")
sc = display.Display().screen()
SW, SH = int(sc.width_in_pixels), int(sc.height_in_pixels)
roi = cfg.get("mm_roi", [0.770, 0.715, 1.0, 1.0])
box = (int(w["x"] + roi[0] * w["w"]), int(w["y"] + roi[1] * w["h"]),
       int(w["x"] + roi[2] * w["w"]), int(w["y"] + roi[3] * w["h"]))
print("screen", SW, SH, "box", box)
if box[0] < 0 or box[1] < 0 or box[2] > SW or box[3] > SH:
    sys.exit("BOX OUT OF SCREEN - zapusti tools/winfit.py")
MSS = getattr(mss, "MSS", None) or mss.mss
s = MSS()
shot = s.grab({"left": box[0], "top": box[1], "width": box[2] - box[0], "height": box[3] - box[1]})
mm = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
mm.save("shots/framechk_mm.png")
p = dict(cfg.get("detector", {}))
p["corners"] = cfg["map_corners"]
d = vmap.read(mm, p)
if not d or not d.get("player"):
    sys.exit("NO player on minimap")

def uvof(e):
    return list(e["uv"]) if isinstance(e, dict) else list(e)

pm = uvof(d["player"])
em = [uvof(e) for e in (d.get("exits") or [])]
meta = json.load(open("zone.json"))
src = "exits_uv" if meta.get("exits_uv") else "exits_nav"
eb = [uvof(e) for e in (meta.get("exits_uv") or meta.get("exits_nav") or [])]
print("MM player", pm, "exits", len(em))
for e in em:
    print("  mm exit", e)
print("BIG player (staryj snimok)", meta["player_uv"], "exits", len(eb), "src", src)
for e in eb:
    print("  big exit", e)

z = np.load("shots/zone.npz")
g = z["grid"]
N = int(z["N"])
row, col = int(pm[1] * N), int(pm[0] * N)
if 0 <= row < N and 0 <= col < N:
    print("MM player cell", row, col, "class", int(g[row, col]))
else:
    print("MM player cell OUT OF GRID", row, col)

PAIR = []
THRESHOLD = 0.10  # Увеличен с 0.06 до 0.10 для учёта шума детектора
for a in em:
    dd = [float(np.hypot(a[0] - b[0], a[1] - b[1])) for b in eb]
    j = int(np.argmin(dd))
    print("match mm", a, "-> big", eb[j], "d %.4f" % dd[j])
    if dd[j] <= THRESHOLD:
        PAIR.append((eb[j], a))
print("matched", len(PAIR), "of", len(em), "threshold", THRESHOLD)
if len(PAIR) >= 3:
    X = np.array([b for b, a in PAIR], float)
    Y = np.array([a for b, a in PAIR], float)
    M = np.zeros((2 * len(PAIR), 3))
    y = np.zeros(2 * len(PAIR))
    for i in range(len(PAIR)):
        M[2 * i] = [X[i, 0], 1.0, 0.0]
        y[2 * i] = Y[i, 0]
        M[2 * i + 1] = [X[i, 1], 0.0, 1.0]
        y[2 * i + 1] = Y[i, 1]
    c = np.linalg.lstsq(M, y, rcond=None)[0]
    res = y - M @ c
    rms = float(np.sqrt((res ** 2).mean()))
    print("FIT uv_mm = k*uv_big + t : k %.4f t [%.4f, %.4f] rms %.4f" % (c[0], c[1], c[2], rms))
    ok = abs(c[0] - 1.0) <= 0.05 and rms <= 0.02
    print("VERDICT", "FRAMES_MATCH" if ok else "FRAMES_DIFFER")
else:
    print("VERDICT NEED_PAIRED_CAPTURE")
print("=== FRAMECHK_DONE ===")
