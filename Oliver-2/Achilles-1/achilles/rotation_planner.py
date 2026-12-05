"""AC-ROTATION-PLANNER v1 — shag rotacii: chistaja funkcija.
Vremja (t_ms) i RNG podajutsja snaruzhi. Bez Tk/X11/chasov.
Nichego ne nazhimaet: vozvrashhaet PLAN pressa dlja ispolnitelja [OD].
"""
import copy
import random
import sys

AC_ROTATION_PLANNER_V1 = "AC-ROTATION-PLANNER v1"


def initial_state():
    return {"ready_at": {}, "busy_until": 0, "next_spam": {},
            "n_fire": 0, "n_spam": 0}


def step(cfg, st, t_ms, intent, rng):
    s = copy.deepcopy(st)
    out = {"press": None, "state": s, "reason": "wait_cooldown"}
    if not cfg["enabled"]:
        out["reason"] = "disabled"
        return out
    if intent != "fight":
        out["reason"] = "not_fight"
        return out
    if t_ms < s["busy_until"]:
        out["reason"] = "casting"
        return out
    for k in cfg["order"]:
        if t_ms >= s["ready_at"].get(k, 0):
            sk = cfg["skills"][k]
            j = sk["jitter_ms"]
            d = rng.randint(-j, j) if j > 0 else 0
            s["ready_at"][k] = t_ms + sk["cooldown_ms"] + d
            s["busy_until"] = t_ms + sk["cast_ms"]
            s["n_fire"] += 1
            out["press"] = {"key": k, "t_ms": t_ms, "kind": "fire",
                            "tap_ms": cfg["tap_ms"]}
            out["reason"] = "fire_ready"
            return out
    pre = cfg["pre_spam_ms"]
    if pre > 0:
        for k in cfg["order"]:
            r = s["ready_at"].get(k, 0)
            if r - pre <= t_ms < r and t_ms >= s["next_spam"].get(k, 0):
                s["next_spam"][k] = t_ms + cfg["spam_step_ms"]
                s["n_spam"] += 1
                out["press"] = {"key": k, "t_ms": t_ms, "kind": "spam",
                                "tap_ms": cfg["tap_ms"]}
                out["reason"] = "pre_spam"
                return out
    return out


def _selftest():
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, root)
    from achilles.rotation import default_config
    ok = True

    def chk(name, cond):
        nonlocal ok
        print(("ok " if cond else "FAIL ") + name)
        ok = ok and bool(cond)

    cfg = default_config()
    r = random.Random(7)
    s0 = initial_state()
    snap = copy.deepcopy(s0)
    o = step(cfg, s0, 0, "fight", r)
    chk("t0 fire kljuch 1", o["press"] is not None
        and o["press"]["key"] == "1" and o["press"]["kind"] == "fire")
    ra = o["state"]["ready_at"]["1"]
    chk("jitter v granicah cd+-150", 1850 <= ra <= 2150)
    chk("cast 0 -> busy_until 0", o["state"]["busy_until"] == 0)
    chk("chistota: vhod ne izmenen", s0 == snap)
    for it in ("dodge", "retreat", "idle"):
        o2 = step(cfg, s0, 0, it, r)
        chk("intent " + it + " -> pressov net", o2["press"] is None)
    c2 = copy.deepcopy(cfg)
    c2["enabled"] = False
    chk("enabled False -> pressov net",
        step(c2, s0, 0, "fight", r)["press"] is None)
    c3 = copy.deepcopy(cfg)
    c3["skills"]["1"]["cast_ms"] = 600
    o3 = step(c3, initial_state(), 0, "fight", random.Random(1))
    chk("cast 600 -> busy_until 600", o3["state"]["busy_until"] == 600)
    o4 = step(c3, o3["state"], 300, "fight", random.Random(1))
    chk("t300 kast blokirujet", o4["press"] is None
        and o4["reason"] == "casting")
    o5 = step(c3, o3["state"], 600, "fight", random.Random(1))
    chk("t600 -> fire kljuch 2", o5["press"] is not None
        and o5["press"]["key"] == "2")
    st = initial_state()
    st["ready_at"] = {"1": 5000, "2": 0, "3": 0, "4": 0, "6": 0}
    o6 = step(cfg, st, 1000, "fight", random.Random(2))
    chk("porjadok: pervyj gotovyj = 2", o6["press"]["key"] == "2")
    st2 = initial_state()
    st2["ready_at"] = {"1": 1000, "2": 5000, "3": 5000,
                       "4": 5000, "6": 5000}
    o7 = step(cfg, st2, 800, "fight", random.Random(3))
    chk("pre-spam v okne 700..1000", o7["press"] is not None
        and o7["press"]["kind"] == "spam" and o7["press"]["key"] == "1")
    chk("spam ne sbrosil kd", o7["state"]["ready_at"]["1"] == 1000)
    chk("next_spam = 800+180", o7["state"]["next_spam"]["1"] == 980)
    o8 = step(cfg, o7["state"], 900, "fight", random.Random(3))
    chk("t900 rate-limit spam", o8["press"] is None)
    o9 = step(cfg, o7["state"], 980, "fight", random.Random(3))
    chk("t980 spam snova", o9["press"] is not None
        and o9["press"]["kind"] == "spam")
    o10 = step(cfg, st2, 1000, "fight", random.Random(3))
    chk("t1000 = fire, ne spam", o10["press"]["kind"] == "fire")
    devs = []
    st3 = initial_state()
    rr = random.Random(11)
    for i in range(200):
        t = i * 2000
        st3["ready_at"]["1"] = t
        oo = step(cfg, st3, t, "fight", rr)
        devs.append(oo["state"]["ready_at"]["1"] - t - 2000)
    chk("200 fire: |dev| <= 150", all(abs(d) <= 150 for d in devs))
    chk("dzhitter ne nulevoj (ne vakuum)", any(d != 0 for d in devs))

    def run(seed):
        s = initial_state()
        rq = random.Random(seed)
        ev = []
        for i in range(400):
            oo2 = step(cfg, s, i * 50, "fight", rq)
            s = oo2["state"]
            if oo2["press"]:
                ev.append((oo2["press"]["key"], oo2["press"]["t_ms"],
                           oo2["press"]["kind"]))
        return ev

    a = run(7)
    b = run(7)
    c = run(8)
    chk("determinizm: seed 7 == seed 7", a == b)
    chk("raznye seed -> raznye lenty", a != c)
    chk("400 tikov: pressov <= 400", len(a) <= 400)
    chk("net dvuh pressov v odin tik", len(set(x[1] for x in a)) == len(a))
    if not ok:
        print("PLANNER SELFTEST FAILED")
        raise SystemExit(1)
    print("PLANNER SELFTEST OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(AC_ROTATION_PLANNER_V1)
        print("API: step(cfg, st, t_ms, intent, rng) -> press/state/reason")
