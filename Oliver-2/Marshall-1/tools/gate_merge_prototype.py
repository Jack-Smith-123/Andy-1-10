"""MH-GATE-MERGE-PROTOTYPE v1 — доказательство, что молчащие входы дают O2/fish.
Запуск: cd Marshall-1 && python3 tools/gate_merge_prototype.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from marshall.arbiter import decide

cases = [
    (None, None, None, "all None"),
    ({}, {}, {}, "all empty dicts"),
    ({"goal": None, "click": None}, {"hp_player": 1.0, "combat": False}, {"mini_active": False, "rod_banned": False}, "explicit false/none"),
    (None, {"castbar_active": False, "danger": False}, None, "explicit danger false"),
    ({"goal": [0.5, 0.5]}, {"combat": True}, {}, "goal without click -> fish"),
    ({}, {"combat": True, "enemy": True, "hp_player": 0.29}, {}, "hp 0.20-0.30 + combat -> AC retreat (NOT fish)"),
    ({}, {"combat": True, "enemy": False, "hp_player": 0.99}, {}, "no enemy -> fish"),
    ({}, {"hp_player": 0.19}, {}, "hp < 0.20 -> AC retreat (NOT fish)"),
]

ok = 0
bad = 0
for nav, combat, fishing, desc in cases:
    r = decide(nav, combat, fishing, t_ms=0)
    if "NOT fish" in desc:
        if r["owner"] == "AC" and r["action"] == "retreat":
            ok += 1
            print("ok [NEGATIVE] %s -> %s/%s" % (desc, r["owner"], r["action"]))
        else:
            bad += 1
            print("FAIL [NEGATIVE] %s -> %s/%s (expected AC/retreat)" % (desc, r["owner"], r["action"]))
    else:
        if r["owner"] == "O2" and r["action"] == "fish":
            ok += 1
            print("ok %s -> %s/%s" % (desc, r["owner"], r["action"]))
        else:
            bad += 1
            print("FAIL %s -> %s/%s (expected O2/fish)" % (desc, r["owner"], r["action"]))

print("GATE_MERGE_PROTOTYPE: ok=%d bad=%d" % (ok, bad))
sys.exit(0 if bad == 0 else 1)
