"""MH-NORMALIZE-TEST v1 — гейт слоя AC->арбитр + негативный контроль OLD.
Запуск: ~/Apps/Oliver-2/Achilles-1/venv/bin/python marshall/test_normalize.py
Критерий ДО: ok=16 bad=0, код выхода 0. Негативы ЗА границей правила.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalize import combat_from_ac, OUT_KEYS
from arbiter import decide

ok = 0
bad = 0


def check(name, cond, detail=""):
    global ok, bad
    if cond:
        ok += 1
        print("ok %s %s" % (name, detail))
    else:
        bad += 1
        print("FAIL %s %s" % (name, detail))


def st(combat=False, enemy=False, hp=1.0):
    return {"combat": combat, "enemy": enemy, "hp_player_pct": hp, "skills_ready": []}


def zn(red=False):
    return {"red_zones_present": red}


m1 = combat_from_ac(st(), zn(), False)
check("map_idle", m1 == {"castbar_active": False, "danger": False, "hp_player": 1.0,
                        "combat": False, "enemy": False}, str(sorted(m1)))
m2 = combat_from_ac(st(True, True, 0.92), zn(), True)
check("map_cast", m2 == {"castbar_active": True, "danger": False, "hp_player": 0.92,
                        "combat": True, "enemy": True}
      and tuple(sorted(m2)) == tuple(sorted(OUT_KEYS)), str(sorted(m2)))

ARB = [
    ("arb_cast", st(True, True, 0.92), zn(), True, "AC", "retreat"),
    ("arb_red", st(True, True, 0.52), zn(True), False, "AC", "retreat"),
    ("arb_lowhp", st(False, False, 0.19), zn(), False, "AC", "retreat"),
    ("arb_fight", st(True, True, 0.50), zn(), False, "AC", "fight"),
    ("arb_idle", st(), zn(), False, "O2", "fish"),
]
for name, s, z, cb, owner, act in ARB:
    r = decide(None, combat_from_ac(s, z, cb), None, t_ms=0)
    check(name, r["owner"] == owner and r["action"] == act,
          "-> %s/%s" % (r["owner"], r["action"]))

r20 = decide(None, combat_from_ac(st(False, False, 0.20), zn(), False), None, t_ms=0)
check("bound_020_not_hp", r20["reason"] != "hp_below_20", r20["reason"])
r199 = decide(None, combat_from_ac(st(False, False, 0.199), zn(), False), None, t_ms=0)
check("bound_0199_hp", r199["reason"] == "hp_below_20", r199["reason"])

BAD = [
    ("bad_no_pct", {"combat": False, "enemy": False, "hp_player": 0.1}, zn(), False),
    ("bad_no_red", st(), {"danger": False}, False),
    ("bad_hp_high", st(False, False, 1.5), zn(), False),
    ("bad_hp_neg", st(False, False, -0.1), zn(), False),
    ("bad_state_none", None, zn(), False),
    ("bad_cb_none", st(), zn(), None),
]
for name, s, z, cb in BAD:
    try:
        combat_from_ac(s, z, cb)
    except (KeyError, TypeError, ValueError) as e:
        check(name, True, type(e).__name__)
    else:
        check(name, False, "NO RAISE")

raw = dict(st(True, True, 0.92))
raw.update(zn())
raw["castbar_present"] = True
r_raw = decide(None, raw, None, t_ms=0)
r_new = decide(None, combat_from_ac(st(True, True, 0.92), zn(), True), None, t_ms=0)
check("control_old_vs_new", r_raw["action"] == "fight" and r_new["action"] == "retreat",
      "raw=%s new=%s" % (r_raw["action"], r_new["action"]))

print("NORMALIZE_GATE: ok=%d bad=%d" % (ok, bad))
sys.exit(0 if bad == 0 else 1)
