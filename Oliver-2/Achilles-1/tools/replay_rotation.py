"""AC-ROTATION-REPLAY v1 — sudja rotacii na sinteticheskoj lente 20 s.
Nichego ne nazhimaet. Vremja iz lenty, RNG snaruzhi.
Sudit DRUGOJ instrument, ne planirovshhik. Kody: OK 0 / FAIL 1.
Berjot default_config(), a ne polzovatelskij JSON.
"""
import copy
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from achilles.rotation import default_config
from achilles.rotation_planner import initial_state, step

AC_ROTATION_REPLAY_V1 = "AC-ROTATION-REPLAY v1"
TICK_MS = 50
DUR_MS = 20000
SEG = [(0, 2000, "idle"), (2000, 8000, "fight"), (8000, 9000, "dodge"),
       (9000, 10000, "retreat"), (10000, 18000, "fight"),
       (18000, 20000, "idle")]


def tape():
    out = []
    for i in range(DUR_MS // TICK_MS):
        t = i * TICK_MS
        it = "idle"
        for a, b, name in SEG:
            if a <= t < b:
                it = name
        out.append((t, it))
    return out


def run(cfg, seed):
    st = initial_state()
    rng = random.Random(seed)
    rec = []
    for t, it in tape():
        before = dict(st["ready_at"])
        busy0 = st["busy_until"]
        o = step(cfg, st, t, it, rng)
        st = o["state"]
        rec.append({"t": t, "intent": it, "press": o["press"],
                    "before": before, "after": dict(st["ready_at"]),
                    "busy0": busy0, "busy1": st["busy_until"]})
    return rec, st


def judge(cfg, rec, st):
    v = {}

    def add(name, msg):
        v.setdefault(name, []).append(msg)

    fires = [r for r in rec if r["press"] and r["press"]["kind"] == "fire"]
    spams = [r for r in rec if r["press"] and r["press"]["kind"] == "spam"]
    presses = [r for r in rec if r["press"]]
    for r in presses:
        if r["intent"] != "fight":
            add("no_press_outside_fight", "t=%d %s" % (r["t"], r["intent"]))
    ts = [r["t"] for r in presses]
    if len(set(ts)) != len(ts):
        add("one_press_per_tick", "dupli tikov")
    last = {}
    for r in fires:
        k = r["press"]["key"]
        sk = cfg["skills"][k]
        if k in last:
            gap = r["t"] - last[k]
            if gap < sk["cooldown_ms"] - sk["jitter_ms"]:
                add("cooldown_lower_bound", "%s gap=%d" % (k, gap))
        last[k] = r["t"]
    for r in fires:
        cm = cfg["skills"][r["press"]["key"]]["cast_ms"]
        if cm > 0:
            for q in presses:
                if r["t"] < q["t"] < r["t"] + cm:
                    add("cast_respected", "fire=%d press=%d" % (r["t"], q["t"]))
    for r in fires:
        exp = None
        for k in cfg["order"]:
            if r["t"] >= r["before"].get(k, 0):
                exp = k
                break
        if exp != r["press"]["key"]:
            add("order_priority", "t=%d got=%s exp=%s" % (
                r["t"], r["press"]["key"], exp))
    devs = []
    for r in fires:
        k = r["press"]["key"]
        sk = cfg["skills"][k]
        got = r["after"].get(k)
        if got is None:
            add("jitter_bounds", "%s net ready_at" % k)
            continue
        d = got - r["t"] - sk["cooldown_ms"]
        devs.append(d)
        if abs(d) > sk["jitter_ms"]:
            add("jitter_bounds", "%s d=%d" % (k, d))
    if devs and all(d == 0 for d in devs):
        add("jitter_bounds", "vse otklonenija nulevye")
    for r in spams:
        k = r["press"]["key"]
        rd = r["before"].get(k, 0)
        if not (rd - cfg["pre_spam_ms"] <= r["t"] < rd):
            add("spam_window", "%s t=%d ready=%d" % (k, r["t"], rd))
        if any(r["t"] >= r["before"].get(q, 0) for q in cfg["order"]):
            add("spam_only_when_none_ready", "t=%d" % r["t"])
        if r["after"].get(k) != rd or r["busy1"] != r["busy0"]:
            add("spam_never_resets", "t=%d" % r["t"])
    lasts = {}
    for r in spams:
        k = r["press"]["key"]
        if k in lasts and r["t"] - lasts[k] < cfg["spam_step_ms"]:
            add("spam_rate", "%s gap=%d" % (k, r["t"] - lasts[k]))
        lasts[k] = r["t"]
    if st["n_fire"] != len(fires):
        add("counters", "n_fire %d != %d" % (st["n_fire"], len(fires)))
    if st["n_spam"] != len(spams):
        add("counters", "n_spam %d != %d" % (st["n_spam"], len(spams)))
    return v


CHECKS = ["no_press_outside_fight", "one_press_per_tick",
          "cooldown_lower_bound", "cast_respected", "order_priority",
          "jitter_bounds", "spam_window", "spam_only_when_none_ready",
          "spam_never_resets", "spam_rate", "counters"]


def report(tag, cfg, rec, st):
    v = judge(cfg, rec, st)
    for name in CHECKS:
        if name in v:
            print("FAIL %s %s: %s" % (tag, name, v[name][0]))
        else:
            print("ok %s %s" % (tag, name))
    return len(v)


def ev(rec):
    return [(r["press"]["key"], r["t"], r["press"]["kind"])
            for r in rec if r["press"]]


def negatives(cfgA, recA, stA, cfgB, recB):
    bad = 0
    cases = []
    r1 = copy.deepcopy(recA)
    for r in r1:
        if r["intent"] == "dodge":
            r["press"] = {"key": "1", "t_ms": r["t"], "kind": "spam"}
            break
    cases.append(("press vne fight", cfgA, r1, stA, "no_press_outside_fight"))
    r2 = copy.deepcopy(recA)
    f = [r for r in r2 if r["press"] and r["press"]["kind"] == "fire"
         and r["press"]["key"] == "1"]
    if len(f) >= 2:
        f[1]["t"] = f[0]["t"] + 100
    cases.append(("ranse kda", cfgA, r2, stA, "cooldown_lower_bound"))
    r3 = copy.deepcopy(recB)
    f3 = [r for r in r3 if r["press"] and r["press"]["kind"] == "fire"
          and cfgB["skills"][r["press"]["key"]]["cast_ms"] > 0]
    if f3:
        tf = f3[0]["t"]
        for r in r3:
            if r["t"] == tf + TICK_MS:
                r["press"] = {"key": "2", "t_ms": r["t"], "kind": "spam"}
                break
    cases.append(("press vnutri kasta", cfgB, r3, stA, "cast_respected"))
    r4 = copy.deepcopy(recA)
    for r in r4:
        if r["press"] and r["press"]["kind"] == "fire":
            r["press"] = dict(r["press"])
            r["press"]["key"] = "6"
            break
    cases.append(("nevernyj porjadok", cfgA, r4, stA, "order_priority"))
    r5 = copy.deepcopy(recA)
    for r in r5:
        if r["press"] and r["press"]["kind"] == "spam":
            k = r["press"]["key"]
            r["before"][k] = r["t"] + 5000
            break
    cases.append(("spam vne okna", cfgA, r5, stA, "spam_window"))
    s6 = copy.deepcopy(stA)
    s6["n_fire"] = s6["n_fire"] + 1
    cases.append(("bitye schetchiki", cfgA, recA, s6, "counters"))
    for name, cfg, rec, st, want in cases:
        v = judge(cfg, rec, st)
        if want in v:
            print("ok negativ " + name + " -> pojman")
        else:
            print("FAIL negativ " + name + " -> NE pojman")
            bad += 1
    return bad


def main():
    print(AC_ROTATION_REPLAY_V1)
    tp = tape()
    nf = len([1 for t, i in tp if i == "fight"])
    print("lenta: tikov=%d fight=%d ne_fight=%d" % (len(tp), nf, len(tp) - nf))
    cfgA = default_config()
    recA, stA = run(cfgA, 7)
    cfgB = copy.deepcopy(cfgA)
    cfgB["skills"]["1"]["cast_ms"] = 600
    cfgB["skills"]["3"]["cast_ms"] = 300
    recB, stB = run(cfgB, 7)
    print("A: fire=%d spam=%d | B: fire=%d spam=%d" % (
        stA["n_fire"], stA["n_spam"], stB["n_fire"], stB["n_spam"]))
    bad = report("A", cfgA, recA, stA) + report("B", cfgB, recB, stB)
    recA2, _ = run(cfgA, 7)
    rec8, _ = run(cfgA, 8)
    same = ev(recA) == ev(recA2)
    diff = ev(recA) != ev(rec8)
    print(("ok " if same else "FAIL ") + "determinizm seed 7 == seed 7")
    print(("ok " if diff else "FAIL ") + "raznye seed -> raznye lenty")
    bad += 0 if same else 1
    bad += 0 if diff else 1
    cfgC = copy.deepcopy(cfgA)
    cfgC["enabled"] = False
    recC, stC = run(cfgC, 7)
    off = len(ev(recC)) == 0
    print(("ok " if off else "FAIL ") + "enabled False -> 0 pressov")
    bad += 0 if off else 1
    bad += negatives(cfgA, recA, stA, cfgB, recB)
    if bad:
        print("ROTATION REPLAY FAILED: %d" % bad)
        raise SystemExit(1)
    print("ROTATION REPLAY OK")


if __name__ == "__main__":
    main()
