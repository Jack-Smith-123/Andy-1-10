"""MH-COMBAT-CONTRACT v1 — харнесс контракта боя (dry, offline).
Проводка ПЕРЕИСПОЛЬЗОВАНА из replay_policy.py (MARS-REPLAY-POLICY v1):
im = np.array(PIL->RGB) (NUMPY, не PIL), rois = data/rois_mars.json["rois"],
EXPECTED импортируется оттуда (__main__ guard :46 -> импорт безопасен).
База decide сверена по потреблению: action, reason; extras — информационно.
Чужие файлы не правлю. Отчёт: Marshall-1/reports/combat_contract.json
"""
import importlib
import json
import os
import sys

import numpy as np
from PIL import Image

import mh_common as C
MH_COMBAT_CASTBAR_WIRING_V1 = "MH-COMBAT-CASTBAR-WIRING v1"

OLIVER = os.path.dirname(C.ROOT)
CANDS = [
    ("Achilles-1", "achilles"),
    ("Mars-1", "achilles"),
    ("Achilles-1", "mars"),
    ("Mars-1", "mars"),
]
STATE_BASE = ["combat", "damage", "enemy", "hp_player", "hp_player_pct",
              "hp_critical_30", "hp_critical_20", "hp_critical_10",
              "hp_over", "skills_ready"]
STATE_COND = ["hp_enemy", "status_enemy_present", "status_player_present"]
DEC_BASE = ["action", "reason"]


def find_root():
    for folder, pkg in CANDS:
        r = os.path.join(OLIVER, folder)
        if os.path.isdir(os.path.join(r, pkg)):
            return r, pkg
    return None, None


def main():
    root, pkg = find_root()
    rep = {"harness": "MH-COMBAT-CONTRACT v1", "module_root": root, "package": pkg,
           "im_convention": "numpy uint8 RGB (канон replay_policy)",
           "frames": [], "errors": []}
    try:
        if root is None:
            raise RuntimeError("нет Mars-1/Achilles-1 с пакетом")
        sys.path.insert(0, root)
        sys.path.insert(0, os.path.join(root, "tools"))
        state = importlib.import_module(pkg + ".state")
        zones = importlib.import_module(pkg + ".zones")
        policy = importlib.import_module(pkg + ".policy")
        cast = importlib.import_module(pkg + ".cast")
        rp = importlib.import_module("replay_policy")
        expected = dict(rp.EXPECTED)
        rep["expected_source"] = "replay_policy.EXPECTED (переиспользовано)"
        rois = json.load(open(os.path.join(root, "data", "rois_mars.json"),
                              encoding="utf-8"))["rois"]
        for name, exp in expected.items():
            path = os.path.join(root, name)
            row = {"frame": name, "expected": exp, "exists": os.path.exists(path)}
            if not row["exists"]:
                rep["frames"].append(row)
                continue
            im = np.array(Image.open(path).convert("RGB"))
            row["im_shape"] = list(im.shape)
            row["im_dtype"] = str(im.dtype)
            with C.ms() as m1:
                st = state.read_state(im, rois)
            with C.ms() as m2:
                zn = zones.read_zones(im)
            with C.ms() as m3:
                cb = cast.read_castbar(im)["castbar_present"]
            with C.ms() as m4:
                dec = policy.decide(st, zn, castbar=cb)
            row["castbar_present"] = cb
            row["danger"] = zn["red_zones_present"]
            row["ms"] = {"read_state": m1["ms"], "read_zones": m2["ms"],
                         "read_castbar": m3["ms"], "decide": m4["ms"]}
            row["state_keys"] = C.check_keys(st, STATE_BASE, STATE_COND)
            row["zones_fact"] = {"type": type(zn).__name__,
                                 "keys": sorted(zn) if isinstance(zn, dict) else None}
            row["decide_keys"] = C.check_keys(dec, DEC_BASE)
            row["action"] = dec.get("action")
            row["reason"] = dec.get("reason")
            row["verdict_ok"] = row["action"] == exp
            rep["frames"].append(row)
        rep["ms_total"] = {k: round(sum(f["ms"][k] for f in rep["frames"] if "ms" in f), 3)
                           for k in ("read_state", "read_zones", "read_castbar", "decide")}
        rep["verdicts_ok"] = sum(1 for f in rep["frames"] if f.get("verdict_ok"))
        rep["verdicts_total"] = len(expected)
    except Exception as e:
        rep["errors"].append(repr(e))
    print(C.save_report("combat_contract.json", rep))
    print("frames=%d verdicts_ok=%s/%s ms_total=%s errors=%s" % (
        len(rep["frames"]), rep.get("verdicts_ok"), rep.get("verdicts_total"),
        rep.get("ms_total"), rep["errors"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
