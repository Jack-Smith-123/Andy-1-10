"""MARS-REPLAY-CAST v1 — регрессионный гейт детектора каст-бара по именам.
9 кадров: 4 true (cast_02..05), 5 false (cast_01, blue_zones, buffs, mob_marker, cooldown).
"""
import json
import os
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from achilles.cast import read_castbar
MARS_REPLAY_CAST_V1 = "MARS-REPLAY-CAST v1"
CAST_NEGATIVE_10_V1 = "cast replay +game_red_zones=False"
EXPECTED = {
    "shots/cast_01.png": False,
    "shots/cast_02.png": True,
    "shots/cast_03.png": True,
    "shots/cast_04.png": True,
    "shots/cast_05.png": True,
    "shots/game_blue_zones.png": False,
    "shots/game_buffs.png": False,
    "shots/game_mob_marker.png": False,
    "shots/game_cooldown.png": False,
    "shots/game_red_zones.png": False,
}
def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bad = 0
    for name, exp in EXPECTED.items():
        im = np.array(Image.open(os.path.join(root, name)).convert("RGB"))
        got = read_castbar(im)["castbar_present"]
        if got == exp:
            print("ok %s -> castbar=%s" % (name, got))
        else:
            bad += 1
            print("FAIL %s -> expected %s, got %s" % (name, exp, got))
    if bad:
        print("REPLAY FAILED: %d" % bad); sys.exit(1)
    print("REPLAY OK")
if __name__ == "__main__":
    main()
