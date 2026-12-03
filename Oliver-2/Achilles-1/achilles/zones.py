"""MARS-ZONES v1 — детектор красных/синих зон на земле (DRY, replay).
Маскирует UI, считает доли красного/синего в области земли, применяет пороги.
Пороги заморожены по диффу red_zones/blue_zones/no_zones 2026-12-03.
Запуск: venv/bin/python tools/mars_zones.py --png logs/game_red_zones.png
Гейт:  venv/bin/python tools/mars_zones.py --selftest
"""
import argparse
import json
import os
import sys
import numpy as np
from PIL import Image

MARS_ZONES_V1 = "MARS-ZONES v1"
MARS_ZONES_V1_MS = "MARS-ZONES v1 [MS]"
ZONES_STRICT_V1 = "zones-strict v1 mask R150 G100 B60 thr 0.0050 CANDIDATE-not-frozen"

THR = {"red_present": 0.005, "blue_present": 0.015}


def masks(a):
    if a.ndim == 2:
        R = a[:, 0].astype(int); G = a[:, 1].astype(int); B = a[:, 2].astype(int)
    else:
        R = a[:, :, 0].astype(int); G = a[:, :, 1].astype(int); B = a[:, :, 2].astype(int)
    red = (R > 150) & (G < 100) & (B < 60)
    blue = (B > 120) & ((B - R) > 40) & ((B - G) > 20)
    return {"r": red, "b": blue}


def frac(m):
    return float(m.mean()) if m.size else 0.0


def read_zones(im):
    H, W = im.shape[:2]
    mask = np.ones((H, W), dtype=bool)
    mask[:80, :] = False
    mask[H-80:, :] = False
    mask[H-200:, W-200:] = False
    ground = im[mask]
    mk = masks(ground)
    fr = {k: frac(v) for k, v in mk.items()}
    return {
        "red_zones_present": bool(fr["r"] >= THR["red_present"]),
        "blue_zones_present": bool(fr["b"] >= THR["blue_present"]),
        "red_frac": round(fr["r"], 4),
        "blue_frac": round(fr["b"], 4)
    }


def selftest():
    c = []
    red = np.zeros((1024, 768, 3), np.uint8); red[:, :] = (200, 30, 30)
    blue = np.zeros((1024, 768, 3), np.uint8); blue[:, :] = (40, 120, 220)
    gray = np.zeros((1024, 768, 3), np.uint8); gray[:, :] = (100, 100, 100)
    
    st_red = read_zones(red)
    st_blue = read_zones(blue)
    st_gray = read_zones(gray)
    
    c.append(("red_on", st_red["red_zones_present"] is True))
    c.append(("red_off_gray", st_gray["red_zones_present"] is False))
    c.append(("blue_on", st_blue["blue_zones_present"] is True))
    c.append(("blue_off_gray", st_gray["blue_zones_present"] is False))
    c.append(("red_frac_high", st_red["red_frac"] >= THR["red_present"]))
    c.append(("blue_frac_high", st_blue["blue_frac"] >= THR["blue_present"]))
    
    small = np.zeros((1024, 768, 3), np.uint8)
    small[400:431, 300:331] = (200, 30, 30)
    noise = np.zeros((1024, 768, 3), np.uint8)
    noise[400:405, 300:305] = (200, 30, 30)
    c.append(("small_red_on", read_zones(small)["red_zones_present"] is True))
    c.append(("noise_off", read_zones(noise)["red_zones_present"] is False))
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
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(); return
    if not a.png:
        print("нужен --png"); sys.exit(1)
    im = np.array(Image.open(a.png).convert("RGB"))
    st = read_zones(im)
    print(json.dumps(st, ensure_ascii=False))


if __name__ == "__main__":
    main()

ZONES_FIX_V2 = "zones-fix v2"
