"""MARS-REPLAY-POLICY v1 — интеграционный гейт: кадр -> state+zones -> policy."""
import json
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from achilles.state import read_state
from achilles.zones import read_zones
from achilles.cast import read_castbar
from achilles.policy import decide

MARS_REPLAY_POLICY_V1 = "MARS-REPLAY-POLICY v1"

EXPECTED = {
    "shots/game_idle.png": "idle",
    "shots/game_combat.png": "fight",
    "shots/game_cooldown.png": "idle",
    "shots/game_lowhp.png": "retreat",
    "shots/game_buffs.png": "fight",
    "shots/game_red_zones.png": "retreat",
    "shots/game_blue_zones.png": "idle",
    "shots/game_no_zones.png": "idle",
    "shots/cast_02.png": "dodge",
    "shots/cast_03.png": "dodge",
}


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rois = json.load(open(os.path.join(root, "data", "rois_mars.json"), encoding="utf-8"))["rois"]
    bad = 0
    for name, exp_action in EXPECTED.items():
        im = np.array(Image.open(os.path.join(root, name)).convert("RGB"))
        st = read_state(im, rois)
        zn = read_zones(im)
        cb = read_castbar(im)["castbar_present"]
        dec = decide(st, zn, castbar=cb)
        if dec["action"] == exp_action:
            print("ok %s -> %s" % (name, dec["action"]))
        else:
            bad += 1
            print("FAIL %s -> expected %s, got %s (%s)" % (name, exp_action, dec["action"], dec["reason"]))
    if bad:
        print("REPLAY FAILED: %d" % bad); sys.exit(1)
    print("REPLAY OK")


if __name__ == "__main__":
    main()

REPLAY_POLICY_CAST_V1 = "added castbar to replay_policy"
