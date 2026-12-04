"""MARS-STATE v3 — детектор состояния боя по кадру+ROI (DRY, replay).
v3: кружки статусов (status_enemy/status_player, fill_b>=0.20).
Пороги заморожены по диффу покой/бой/cooldown/lowhp/buffs 2026-12-03.
Запуск: venv/bin/python tools/replay_state.py --png logs/game_idle.png --json logs/rois_mars.json
Гейт:  venv/bin/python tools/replay_state.py --selftest
"""
import argparse
import json
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from achilles.probe import masks, frac, fill

MARS_STATE_V3 = "MARS-STATE v3"
MARS_STATE_V3_1 = "MARS-STATE v3.1 status-warm"
STATE_ENEMY_FIX_V1 = "enemy_fb 0.50->0.70 + enemy_hr 0.50 (voda 0.562 otschena)"

THR = {"combat_o": 0.08, "damage_r": 0.15, "enemy_fb": 0.70, "enemy_hr": 0.50,
       "hp_full_r": 0.94, "hp_full_y": 0.93, "skill_o": 0.70,
       "hp_crit_30": 0.30, "hp_crit_20": 0.20, "hp_crit_10": 0.10,
       "status_warm": 0.10}
SKILLS = ("skill_q", "skill_w", "skill_e")


def crop(im, f):
    H, W = im.shape[:2]
    x0 = max(0, min(int(f["x0"]), W)); x1 = max(0, min(int(f["x1"]), W))
    y0 = max(0, min(int(f["y0"]), H)); y1 = max(0, min(int(f["y1"]), H))
    return im[y0:y1, x0:x1]


def read_state(im, rois):
    st = {}
    cr = masks(crop(im, rois["combat_ring"]))
    st["combat"] = bool(frac(cr["o"]) >= THR["combat_o"])
    st["damage"] = bool(frac(cr["r"]) >= THR["damage_r"])
    
    ef = fill(masks(crop(im, rois["enemy_frame"]))["b"]) >= THR["enemy_fb"]
    eh = ("enemy_hp" in rois) and (fill(masks(crop(im, rois["enemy_hp"]))["r"]) >= THR["enemy_hr"])
    st["enemy"] = bool(ef or eh)
    
    hp_player_raw = fill(masks(crop(im, rois["hp_player"]))["r"]) / THR["hp_full_r"]
    st["hp_player"] = round(min(1.0, hp_player_raw), 3)
    st["hp_player_pct"] = round(min(1.0, hp_player_raw), 3)
    st["hp_critical_30"] = bool(hp_player_raw < THR["hp_crit_30"])
    st["hp_critical_20"] = bool(hp_player_raw < THR["hp_crit_20"])
    st["hp_critical_10"] = bool(hp_player_raw < THR["hp_crit_10"])
    
    hp_over_raw = fill(masks(crop(im, rois["hp_over"]))["y"]) / THR["hp_full_y"]
    st["hp_over"] = round(min(1.0, hp_over_raw), 3)
    
    st["skills_ready"] = [int(fill(masks(crop(im, rois[k]))["o"]) >= THR["skill_o"])
                          for k in SKILLS if k in rois]
    
    if st["enemy"] and "enemy_hp" in rois:
        st["hp_enemy"] = round(min(1.0, fill(masks(crop(im, rois["enemy_hp"]))["r"]) / THR["hp_full_r"]), 3)
    
    if "status_enemy" in rois:
        m = masks(crop(im, rois["status_enemy"]))
        st["status_enemy_present"] = bool(frac(m["o"]) + frac(m["r"]) + frac(m["y"]) >= THR["status_warm"])
    if "status_player" in rois:
        m = masks(crop(im, rois["status_player"]))
        st["status_player_present"] = bool(frac(m["o"]) + frac(m["r"]) + frac(m["y"]) >= THR["status_warm"])
    
    return st


def selftest():
    c = []
    org = np.zeros((8, 8, 3), np.uint8); org[:, :] = (255, 120, 20)
    gray = np.zeros((8, 8, 3), np.uint8); gray[:, :] = (100, 100, 100)
    red = np.zeros((8, 8, 3), np.uint8); red[:, :] = (200, 30, 30)
    blu = np.zeros((8, 8, 3), np.uint8); blu[:, :] = (40, 120, 220)
    half = np.zeros((8, 10, 3), np.uint8); half[:, :5] = (200, 30, 30)
    low = np.zeros((8, 10, 3), np.uint8); low[:, :1] = (200, 30, 30)
    mid = np.zeros((8, 16, 3), np.uint8); mid[:, :4] = (200, 30, 30)
    
    c.append(("combat_on", frac(masks(org)["o"]) >= THR["combat_o"]))
    c.append(("combat_off", not (frac(masks(gray)["o"]) >= THR["combat_o"])))
    c.append(("damage_on", frac(masks(red)["r"]) >= THR["damage_r"]))
    c.append(("damage_off", not (frac(masks(gray)["r"]) >= THR["damage_r"])))
    c.append(("enemy_on", fill(masks(blu)["b"]) >= THR["enemy_fb"]))
    c.append(("hp_half", abs(fill(masks(half)["r"]) / THR["hp_full_r"] - 0.5 / 0.94) < 1e-9))
    c.append(("hp_low_20", fill(masks(low)["r"]) / THR["hp_full_r"] < THR["hp_crit_20"]))
    c.append(("hp_not_low", not (fill(masks(half)["r"]) / THR["hp_full_r"] < THR["hp_crit_30"])))
    
    im = np.zeros((64, 64, 3), np.uint8)
    rois = {"combat_ring": {"x0": 0, "y0": 0, "x1": 8, "y1": 8},
            "enemy_frame": {"x0": 8, "y0": 0, "x1": 16, "y1": 8},
            "enemy_hp": {"x0": 16, "y0": 0, "x1": 26, "y1": 8},
            "hp_player": {"x0": 0, "y0": 8, "x1": 10, "y1": 16},
            "hp_over": {"x0": 0, "y0": 16, "x1": 10, "y1": 24},
            "skill_q": {"x0": 0, "y0": 24, "x1": 10, "y1": 32},
            "status_enemy": {"x0": 0, "y0": 32, "x1": 10, "y1": 40},
            "status_player": {"x0": 0, "y0": 40, "x1": 10, "y1": 48}}
    im[0:8, 16:26] = (200, 30, 30)
    im[32:40, 0:10] = (230, 120, 30)
    c.append(("enemy_via_hp", read_state(im, rois)["enemy"] is True))
    c.append(("enemy_off_empty", read_state(np.zeros((64, 64, 3), np.uint8), rois)["enemy"] is False))
    c.append(("hp_mid_30", (fill(masks(mid)["r"]) / THR["hp_full_r"] < THR["hp_crit_30"]) and not (fill(masks(mid)["r"]) / THR["hp_full_r"] < THR["hp_crit_20"])))
    c.append(("status_enemy_on", read_state(im, rois)["status_enemy_present"] is True))
    c.append(("status_enemy_off", read_state(np.zeros((64, 64, 3), np.uint8), rois)["status_enemy_present"] is False))
    im_w = np.zeros((64, 64, 3), np.uint8); im_w[32:40, 0:10] = (40, 120, 220)
    c.append(("status_water_off", read_state(im_w, rois)["status_enemy_present"] is False))
    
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
    rois = json.load(open(a.json, encoding="utf-8"))["rois"]
    st = read_state(im, rois)
    print(json.dumps(st, ensure_ascii=False))


if __name__ == "__main__":
    main()

STATE_DOC_FIX_V1 = "docstring: mars_state -> replay_state"
