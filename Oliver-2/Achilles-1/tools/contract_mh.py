"""CONTRACT-MH v1 — доказательство, что [AC] отдаёт арбитру [MH] ровно то, что нужно."""
import json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from achilles.state import read_state
from achilles.zones import read_zones
from achilles.cast import read_castbar
from achilles.policy import decide

CONTRACT_MH_V1 = "CONTRACT-MH v1"

STATE_KEYS = {"combat", "enemy", "hp_player_pct", "skills_ready"}
ZONES_KEYS = {"red_zones_present"}

FRAMES = [
    "game_idle", "game_combat", "game_cooldown", "game_lowhp",
    "game_buffs", "game_red_zones", "game_blue_zones", "game_no_zones",
    "cast_02", "cast_03"
]

def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rois = json.load(open(os.path.join(root, "data", "rois_mars.json"), encoding="utf-8"))["rois"]
    bad = 0
    for name in FRAMES:
        im = np.array(Image.open(os.path.join(root, "shots", f"{name}.png")).convert("RGB"))
        st = read_state(im, rois)
        zn = read_zones(im)
        cb = read_castbar(im)["castbar_present"]

        for k in STATE_KEYS:
            if k not in st:
                print(f"FAIL {name}: state net key {k}"); bad += 1
        for k in ZONES_KEYS:
            if k not in zn:
                print(f"FAIL {name}: zones net key {k}"); bad += 1

        dec = decide(st, zn, castbar=cb)
        hp = st["hp_player_pct"]
        
        if cb: exp = "dodge"
        elif hp < 0.20: exp = "retreat"
        elif zn["red_zones_present"]: exp = "retreat"
        elif st["combat"] and st["enemy"] and hp >= 0.30: exp = "fight"
        else: exp = "idle"
            
        if dec["action"] != exp:
            print(f"FAIL {name}: action={dec['action']}, exp={exp}"); bad += 1
        else:
            print(f"ok {name} -> {exp} (hp={hp:.2f}, cb={cb})")

    if bad:
        print(f"CONTRACT FAILED: {bad}"); sys.exit(1)
    print("CONTRACT OK")

if __name__ == "__main__":
    main()
