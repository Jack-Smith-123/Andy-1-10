"""AC-INTENT v1 — profil boevyh namerenij dlja ispolnitelja [OD].
Perevodit signaly policy (dodge/retreat/fight/idle) v komandy WASD.
Chistyj modul, bez X11/Tk. Vozvrashhaet slovari-komandy.
"""
import sys

AC_INTENT_V1 = "AC-INTENT v1"
AC_INTENT_LOUD_V1 = "AC-INTENT-LOUD v1"

# Keycodes iz [OD] act/keys.py v3 EXEC
KEY_W, KEY_A, KEY_S, KEY_D = 25, 38, 39, 40

def map_intent(decision):
    if "action" not in decision:
        raise ValueError("INTENT BAD: net kljucha action")
    action = decision["action"]
    if action == "dodge":
        return {"cmd": "press", "key": KEY_S, "dur_ms": 400}
    if action == "retreat":
        return {"cmd": "down", "key": KEY_S}
    if action in ("fight", "idle"):
        return {"cmd": "release_all"}
    raise ValueError("INTENT BAD: neizvestnyj action %r" % (action,))

def _selftest():
    ok = True
    def chk(name, cond):
        nonlocal ok
        print(("ok " if cond else "FAIL ") + name)
        ok = ok and bool(cond)

    chk("dodge -> press S 400ms", map_intent({"action": "dodge"}) == {"cmd": "press", "key": KEY_S, "dur_ms": 400})
    chk("retreat -> down S", map_intent({"action": "retreat"}) == {"cmd": "down", "key": KEY_S})
    chk("fight -> release_all", map_intent({"action": "fight"}) == {"cmd": "release_all"})
    chk("idle -> release_all", map_intent({"action": "idle"}) == {"cmd": "release_all"})
    def raises(d):
        try:
            map_intent(d)
        except ValueError:
            return True
        return False
    chk("net kljucha action -> gromkij otkaz", raises({}))
    chk("neizvestnyj action -> gromkij otkaz", raises({"action": "jump"}))
    
    if not ok:
        print("INTENT SELFTEST FAILED")
        raise SystemExit(1)
    print("INTENT SELFTEST OK")

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(AC_INTENT_V1)
