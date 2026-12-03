"""MARS-PROBE v1 — DRY-замер цветовых сигнатур по ROI (без кликов, без GUI).
Читает кадр + rois JSON, печатает по каждой рамке: mean RGB, доли orange/red/blue/yellow
и заполнение полосы (доля колонок с цветом). Порогов НЕТ — это линейка, не детектор.
Запуск: venv/bin/python tools/mars_probe.py --png logs/game_combat.png --json logs/rois_mars.json
Гейт:  venv/bin/python tools/mars_probe.py --selftest
"""
import argparse
import json
import sys
import numpy as np
from PIL import Image

MARS_PROBE_V1 = "MARS-PROBE v1"


def masks(a):
    R = a[:, :, 0].astype(int); G = a[:, :, 1].astype(int); B = a[:, :, 2].astype(int)
    orange = (R > 150) & (G > 60) & (G < 170) & (B < 90) & ((R - G) > 60)
    red = (R > 120) & ((R - G) > 60) & ((R - B) > 60)
    blue = (B > 120) & ((B - R) > 40) & ((B - G) > 20)
    yellow = (R > 150) & (G > 120) & (B < 110)
    return {"o": orange, "r": red, "b": blue, "y": yellow}


def frac(m):
    return float(m.mean()) if m.size else 0.0


def fill(m):
    if m.size == 0:
        return 0.0
    return float(m.any(axis=0).mean())


def stats(a):
    mk = masks(a)
    mean = a.reshape(-1, 3).mean(axis=0)
    fr = {k: frac(v) for k, v in mk.items()}
    fl = {k: fill(v) for k, v in mk.items()}
    return mean, fr, fl


def selftest():
    c = []
    red = np.zeros((4, 10, 3), np.uint8); red[:, :, 0] = 200
    c.append(("red_mask", frac(masks(red)["r"]) == 1.0))
    half = np.zeros((4, 10, 3), np.uint8); half[:, :5, 0] = 200
    c.append(("fill_half", abs(fill(masks(half)["r"]) - 0.5) < 1e-9))
    org = np.zeros((4, 4, 3), np.uint8); org[:, :] = (255, 120, 20)
    c.append(("orange_mask", frac(masks(org)["o"]) == 1.0))
    blu = np.zeros((4, 4, 3), np.uint8); blu[:, :] = (40, 120, 220)
    c.append(("blue_mask", frac(masks(blu)["b"]) == 1.0))
    yel = np.zeros((4, 4, 3), np.uint8); yel[:, :] = (230, 200, 60)
    c.append(("yellow_mask", frac(masks(yel)["y"]) == 1.0))
    ok = True
    for n, res in c:
        print(("ok " if res else "FAIL ") + n)
        ok = ok and res
    if not ok:
        print("SELFTEST FAILED"); sys.exit(1)
    print("SELFTEST OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png")
    ap.add_argument("--json")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(); return
    if not a.png or not a.json:
        print("нужны --png и --json"); sys.exit(1)
    im = np.array(Image.open(a.png).convert("RGB"))
    H, W = im.shape[:2]
    rois = json.load(open(a.json, encoding="utf-8"))["rois"]
    print("frame %dx%d, rois=%d" % (W, H, len(rois)))
    for name, f in rois.items():
        x0, y0, x1, y1 = int(f["x0"]), int(f["y0"]), int(f["x1"]), int(f["y1"])
        x0 = max(0, min(x0, W)); x1 = max(0, min(x1, W))
        y0 = max(0, min(y0, H)); y1 = max(0, min(y1, H))
        crop = im[y0:y1, x0:x1]
        mean, fr, fl = stats(crop)
        print("%-13s mean=(%3.0f,%3.0f,%3.0f) o=%.2f r=%.2f b=%.2f y=%.2f | fill o=%.2f r=%.2f b=%.2f y=%.2f"
              % (name, mean[0], mean[1], mean[2], fr["o"], fr["r"], fr["b"], fr["y"],
                 fl["o"], fl["r"], fl["b"], fl["y"]))


if __name__ == "__main__":
    main()

ARGS_FIX_V1 = "args-fix v1"
