# MARGARET-FRAMEPAIR v1
import os, sys, json, numpy as np, mss
from PIL import Image
from Xlib import display
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
sys.path.insert(0, os.path.join(R, "tools"))
from live import win
from margaret import map as vmap

NPTS = 3
for i, a in enumerate(sys.argv):
    if a == "--points" and i + 1 < len(sys.argv):
        NPTS = int(sys.argv[i + 1])
cfg = json.load(open("config.json"))
w = win()
if not w:
    sys.exit("NO game window")
sc = display.Display().screen()
SW, SH = int(sc.width_in_pixels), int(sc.height_in_pixels)
roi = cfg.get("mm_roi", [0.770, 0.715, 1.0, 1.0])
box = (int(w["x"] + roi[0] * w["w"]), int(w["y"] + roi[1] * w["h"]),
       int(w["x"] + roi[2] * w["w"]), int(w["y"] + roi[3] * w["h"]))
if box[0] < 0 or box[1] < 0 or box[2] > SW or box[3] > SH or w["x"] + w["w"] > SW or w["y"] + w["h"] > SH:
    sys.exit("WINDOW/BOX OUT OF SCREEN - zapusti tools/winfit.py")
print("screen", SW, SH, "win", w["x"], w["y"], w["w"], w["h"], "mm box", box)
MSS = getattr(mss, "MSS", None) or mss.mss
s = MSS()

def grab(rect):
    sh = s.grab({"left": rect[0], "top": rect[1], "width": rect[2] - rect[0], "height": rect[3] - rect[1]})
    return Image.frombytes("RGB", sh.size, sh.bgra, "raw", "BGRX")

def rd(im, corners):
    p = dict(cfg.get("detector", {}))
    p["corners"] = corners
    return vmap.read(im, p)

def fit(X, Y, tag):
    n = len(X)
    if n < 3:
        print(tag, "TOO FEW", n)
        return None, None
    y = np.zeros(2 * n)
    M = np.zeros((2 * n, 3))
    for i in range(n):
        y[2 * i] = Y[i, 0]
        y[2 * i + 1] = Y[i, 1]
        M[2 * i] = [X[i, 0], 1, 0]
        M[2 * i + 1] = [X[i, 1], 0, 1]
    c = np.linalg.lstsq(M, y, rcond=None)[0]
    r = y - M @ c
    er = []
    for i in range(n):
        keep = [j for j in range(n) if j != i]
        idx = np.array([[2 * j, 2 * j + 1] for j in keep]).ravel()
        ck = np.linalg.lstsq(M[idx], y[idx], rcond=None)[0]
        pr = np.array([ck[0] * X[i, 0] + ck[1], ck[0] * X[i, 1] + ck[2]])
        er.append(float(np.hypot(*(pr - Y[i]))))
    print("%s n=%d k %.4f t [%.4f, %.4f] rms %.4f" % (tag, n, c[0], c[1], c[2], float(np.sqrt((r ** 2).mean()))))
    print("  LOO", [round(e, 4) for e in er], "max %.4f" % max(er))
    return c, er

PM = []
PB = []
dm = None
db = None
for i in range(NPTS):
    input("точка %d/%d: встань, N ЗАКРЫТ, персонаж стоит -> Enter в терминале " % (i + 1, NPTS))
    mm = grab(box)
    mm.save("shots/framepair_mm_%d.png" % i)
    dm = rd(mm, cfg["map_corners"])
    if not dm or not dm.get("player"):
        sys.exit("точка %d: игрок не найден на миникарте" % (i + 1))
    um = list(dm["player"]["uv"])
    for attempt in range(3):
        input("точка %d: персонажа НЕ двигай, открой N в игре -> Enter в терминале " % (i + 1))
        big = grab((w["x"], w["y"], w["x"] + w["w"], w["y"] + w["h"]))
        big.save("shots/framepair_big_%d.png" % i)
        db = rd(big, cfg["big_corners"])
        nex = len(db.get("exits") or []) if db else 0
        if db and db.get("player") and nex >= 3:
            break
        print("  большая карта не читается (exits %d), попытка %d/3" % (nex, attempt + 1))
    else:
        sys.exit("точка %d: N так и не открыт" % (i + 1))
    ub = list(db["player"]["uv"])
    PM.append(um)
    PB.append(ub)
    print("  point %d mm %s big %s exits %d" % (i + 1, um, ub, nex))
    if i + 1 < NPTS:
        print("  закрой N и перейди в другое место: стрелка на миникарте должна сдвинуться на 20-30 px")

X = np.array(PB, float)
Y = np.array(PM, float)
su = float(np.ptp(X[:, 0]))
sv = float(np.ptp(X[:, 1]))
print("coverage big: u %.4f v %.4f (нужно >=0.05 по обеим)" % (su, sv))
cp, erp = fit(X, Y, "PLAYER")
em = [list(e["uv"]) for e in (dm.get("exits") or [])]
eb = [list(e["uv"]) for e in (db.get("exits") or [])]
PAIR = []
for a in em:
    dd = [float(np.hypot(a[0] - b[0], a[1] - b[1])) for b in eb]
    j = int(np.argmin(dd))
    if dd[j] <= 0.10:
        PAIR.append((eb[j], a))
ce = None
if len(PAIR) >= 3:
    ce, ere = fit(np.array([b for b, a in PAIR], float), np.array([a for b, a in PAIR], float), "EXITS")
if cp is not None and ce is not None:
    print("dk player-vs-exits %.4f" % abs(cp[0] - ce[0]))
    pr = np.array([[cp[0] * b[0] + cp[1], cp[0] * b[1] + cp[2]] for b, a in PAIR])
    print("exits under PLAYER transform resid", [round(float(np.hypot(*(pr[i] - np.array(PAIR[i][1])))), 4) for i in range(len(PAIR))])
ok = (cp is not None and ce is not None and su >= 0.05 and sv >= 0.05 and max(erp) <= 0.015 and abs(cp[0] - ce[0]) <= 0.03)
print("VERDICT", "FRAME_CANDIDATE_OK" if ok else "NOT_ACCEPTED")
print("=== FRAMEPAIR_DONE ===")
