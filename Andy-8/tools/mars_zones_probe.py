"""MARS-ZONES-PROBE v1 — DRY-замер цветовых сигнатур зон (красные/синие) по кадру.
Маскирует UI (верх, низ, миникарта), считает доли красного и синего в области земли.
Порогов НЕТ — это линейка, не детектор.
Запуск: venv/bin/python tools/mars_zones_probe.py --png logs/game_red_zones.png
Гейт:  venv/bin/python tools/mars_zones_probe.py --selftest
"""
import argparse
import sys
import numpy as np
from PIL import Image

MARS_ZONES_PROBE_V1 = "MARS-ZONES-PROBE v1"


def masks(a):
    if a.ndim == 2:
        R = a[:, 0].astype(int); G = a[:, 1].astype(int); B = a[:, 2].astype(int)
    else:
        R = a[:, :, 0].astype(int); G = a[:, :, 1].astype(int); B = a[:, :, 2].astype(int)
    red = (R > 120) & ((R - G) > 60) & ((R - B) > 60)
    blue = (B > 120) & ((B - R) > 40) & ((B - G) > 20)
    return {"r": red, "b": blue}


def frac(m):
    return float(m.mean()) if m.size else 0.0


def selftest():
    c = []
    red = np.zeros((10, 10, 3), np.uint8); red[:, :] = (200, 30, 30)
    blue = np.zeros((10, 10, 3), np.uint8); blue[:, :] = (40, 120, 220)
    gray = np.zeros((10, 10, 3), np.uint8); gray[:, :] = (100, 100, 100)
    c.append(("red_mask", frac(masks(red)["r"]) == 1.0))
    c.append(("blue_mask", frac(masks(blue)["b"]) == 1.0))
    c.append(("gray_off", frac(masks(gray)["r"]) == 0.0 and frac(masks(gray)["b"]) == 0.0))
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
    H, W = im.shape[:2]
    
    # Маска UI: верх 80px (HP/мана/фреймы), низ 80px (панель умений), правый нижний 200x200 (миникарта)
    mask = np.ones((H, W), dtype=bool)
    mask[:80, :] = False  # верх
    mask[H-80:, :] = False  # низ
    mask[H-200:, W-200:] = False  # миникарта
    
    ground = im[mask]
    mk = masks(ground)
    fr = {k: frac(v) for k, v in mk.items()}
    
    print("frame %dx%d, ground_px=%d" % (W, H, ground.shape[0]))
    print("red=%.4f blue=%.4f" % (fr["r"], fr["b"]))


if __name__ == "__main__":
    main()

ZONES_FIX_V1 = "zones-fix v1"
