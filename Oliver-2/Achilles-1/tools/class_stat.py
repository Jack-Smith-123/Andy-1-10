"""MARS-CLASS-STAT v1 — замер сигнатур классов по размеченным кадрам (DRY, чтение).
Читает shots/<имя>.png + data/classes/<имя>.json, печатает по рамке и по классу:
S/W/GR-маски, mean RGB, якоря. НИЧЕГО не замораживает — линейка датасета (§26).
Запуск: venv/bin/python tools/class_stat.py
Гейт:   venv/bin/python tools/class_stat.py --selftest
"""
import argparse
import glob
import json
import os
import sys
import numpy as np
from PIL import Image
CLASS_STAT_V1 = "MARS-CLASS-STAT v1"
CLASSES = ("castbar", "casticon", "hpbar", "hpframe", "tele", "fire", "ring")
EXP_S = {"game_mob_marker": 1289, "game_red_zones": 1286, "game_buffs": 654, "game_blue_zones": 0}
EXP_W = {"game_mob_marker": 17245, "game_red_zones": 7243, "game_buffs": 1908, "game_blue_zones": 6}
def strip_keys(o):
    if isinstance(o, dict):
        return {str(k).strip(): strip_keys(v) for k, v in o.items()}
    if isinstance(o, list):
        return [strip_keys(v) for v in o]
    return o
def cls_of(nm):
    n = str(nm).lower()
    for c in CLASSES:
        if n.startswith(c):
            return c
    return "other"
def boxes_of(doc, w, h):
    out = []
    for name, f in (doc.get("rois") or {}).items():
        nm = str(name).strip()
        if "x0" in f:
            r = (int(f["x0"]), int(f["y0"]), int(f["x1"]), int(f["y1"]))
        else:
            r = (int(f["fx0"] * w), int(f["fy0"] * h), int(f["fx1"] * w), int(f["fy1"] * h))
        x0 = max(0, min(r[0], w)); x1 = max(0, min(r[2], w))
        y0 = max(0, min(r[1], h)); y1 = max(0, min(r[3], h))
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        out.append((nm, cls_of(nm), (x0, y0, x1, y1)))
    return out
def masks3(a):
    R = a[:, :, 0].astype(int); G = a[:, :, 1].astype(int); B = a[:, :, 2].astype(int)
    S = (R > 150) & (G < 70) & (B < 35)
    W = (R > 150) & (G < 100) & (B < 60)
    GR = (np.maximum(np.maximum(R, G), B) - np.minimum(np.minimum(R, G), B) < 40) & (np.minimum(np.minimum(R, G), B) > 60)
    return S, W, GR
def selftest():
    c = []
    c.append(("cls_castbar", cls_of("castbar1") == "castbar" and cls_of("casticon2") == "casticon"))
    c.append(("cls_ring", cls_of("ring_03") == "ring" and cls_of("hpbar1") == "hpbar" and cls_of("hpframe1") == "hpframe"))
    c.append(("cls_other", cls_of("foo") == "other" and cls_of("tele1") == "tele" and cls_of("fire1") == "fire"))
    c.append(("strip", strip_keys({"rois ": {"ring1 ": {"x0 ": 1}}}) == {"rois": {"ring1": {"x0": 1}}}))
    doc = {"rois": {"ring1": {"x0": -5, "y0": -5, "x1": 2000, "y1": 2000}, "tiny": {"x0": 10, "y0": 10, "x1": 11, "y1": 11}}}
    bx = boxes_of(doc, 100, 80)
    c.append(("boxes", len(bx) == 1 and bx[0][2] == (0, 0, 100, 80)))
    red = np.zeros((4, 4, 3), np.uint8); red[:, :] = (200, 30, 30)
    S, W, GR = masks3(red)
    c.append(("masks_red", bool(S.all()) and bool(W.all()) and not bool(GR.any())))
    gray = np.zeros((4, 4, 3), np.uint8); gray[:, :] = (120, 120, 120)
    S2, W2, GR2 = masks3(gray)
    c.append(("masks_gray", bool(GR2.all()) and not bool(S2.any()) and not bool(W2.any())))
    ok = True
    for n, res in c:
        print(("ok " if res else "FAIL ") + n)
        ok = ok and res
    if not ok:
        print("SELFTEST FAILED"); sys.exit(1)
    print("SELFTEST OK")
def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(); return
    agg = {}
    for j in sorted(glob.glob(os.path.join(root, "data", "classes", "*.json"))):
        base = os.path.basename(j)[:-5]
        p = os.path.join(root, "shots", base + ".png")
        if not os.path.exists(p):
            print("== %s NET PNG" % base)
            continue
        im = np.array(Image.open(p).convert("RGB"))
        H, W = im.shape[:2]
        doc = strip_keys(json.load(open(j, encoding="utf-8")))
        bx = boxes_of(doc, W, H)
        print("== %s neg=%s boxes=%d" % (base, bool(doc.get("negative")), len(bx)))
        S, Wm, GR = masks3(im)
        ui = np.ones((H, W), bool)
        ui[:80, :] = False
        ui[H-80:, :] = False
        ui[H-200:, W-200:] = False
        ns = int((S & ui).sum()); nw = int((Wm & ui).sum())
        line = "   tool S=%d W=%d" % (ns, nw)
        if base in EXP_S:
            line += " | expS=%d %s | expW=%d %s" % (EXP_S[base], "ok" if ns == EXP_S[base] else "FAIL", EXP_W[base], "ok" if nw == EXP_W[base] else "FAIL")
        print(line)
        cen = {}
        for nm, cl, (x0, y0, x1, y1) in bx:
            a3 = im[y0:y1, x0:x1]
            s, w, gr = masks3(a3)
            area = a3.shape[0] * a3.shape[1]
            mean = a3[w].mean(axis=0) if w.any() else np.zeros(3)
            if w.any():
                q = agg.setdefault(cl, [0.0, 0.0, 0.0, 0])
                q[0] += float(a3[w][:, 0].sum()); q[1] += float(a3[w][:, 1].sum()); q[2] += float(a3[w][:, 2].sum()); q[3] += int(w.sum())
            print("   %-9s %-8s %3dx%-3d asp=%.2f | S=%4d(%.2f) W=%4d(%.2f) GR=%4d(%.2f) mean=(%.0f,%.0f,%.0f)" % (nm, cl, x1 - x0, y1 - y0, (x1 - x0) / float(y1 - y0), int(s.sum()), float(s.sum()) / area, int(w.sum()), float(w.sum()) / area, int(gr.sum()), float(gr.sum()) / area, mean[0], mean[1], mean[2]))
            if cl not in cen:
                cen[cl] = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
        if "ring" in cen and "hpbar" in cen:
            print("   anchor hpbar-ring  dx=%+.1f dy=%+.1f" % (cen["hpbar"][0] - cen["ring"][0], cen["hpbar"][1] - cen["ring"][1]))
        if "ring" in cen and "castbar" in cen:
            print("   anchor castbar-ring dx=%+.1f dy=%+.1f" % (cen["castbar"][0] - cen["ring"][0], cen["castbar"][1] - cen["ring"][1]))
        if "castbar" in cen and "casticon" in cen:
            print("   anchor icon-castbar dx=%+.1f dy=%+.1f" % (cen["casticon"][0] - cen["castbar"][0], cen["casticon"][1] - cen["castbar"][1]))
    print("---- ITOG mean_RGB po klassam (W-pikseli)")
    for cl in CLASSES:
        if cl in agg and agg[cl][3]:
            q = agg[cl]
            print("   %-9s (%.0f,%.0f,%.0f) n=%d" % (cl, q[0] / q[3], q[1] / q[3], q[2] / q[3], q[3]))
    if "castbar" in agg and "hpbar" in agg and "ring" in agg:
        cb = [agg["castbar"][i] / agg["castbar"][3] for i in range(3)]
        hb = [agg["hpbar"][i] / agg["hpbar"][3] for i in range(3)]
        rg = [agg["ring"][i] / agg["ring"][3] for i in range(3)]
        print("   COLOR castbar-hpbar sum|d|=%.0f | castbar-ring sum|d|=%.0f" % (sum(abs(cb[i] - hb[i]) for i in range(3)), sum(abs(cb[i] - rg[i]) for i in range(3))))
if __name__ == "__main__":
    main()
