"""AC-ROTATION v1 — konfiguracija rotacii skillov: shema, defolty, validator.
Chistyj modul (bez Tk/X11/chasov). Kljuchi konfiga = kljuchi kontrakta
dlja budushhej vkladki nastaek [O2].
"""
import copy
import json
import os
import sys

AC_ROTATION_V1 = "AC-ROTATION v1"

DEFAULT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "rotation_config.json")

ALLOWED_KEYS = ("1", "2", "3", "4", "6")


def default_config():
    skills = {}
    for k in ALLOWED_KEYS:
        skills[k] = {"cooldown_ms": 2000, "cast_ms": 0, "jitter_ms": 150}
    return {
        "enabled": True,
        "order": "12346",
        "pre_spam_ms": 300,
        "spam_step_ms": 180,
        "tap_ms": 100,
        "skills": skills,
    }


def validate(cfg):
    e = []
    if not isinstance(cfg, dict):
        return ["config ne dict"]
    if not isinstance(cfg.get("enabled"), bool):
        e.append("enabled ne bool")
    order = cfg.get("order")
    if not isinstance(order, str) or not order:
        e.append("order pustaja ili ne stroka")
    skills = cfg.get("skills")
    if not isinstance(skills, dict) or not skills:
        e.append("skills pusty ili ne dict")
        return e
    for name in ("pre_spam_ms", "spam_step_ms", "tap_ms"):
        v = cfg.get(name)
        if not isinstance(v, int) or v < 0:
            e.append(name + " ne int >= 0")
    if isinstance(cfg.get("spam_step_ms"), int) and cfg["spam_step_ms"] <= 0:
        e.append("spam_step_ms <= 0")
    if isinstance(cfg.get("tap_ms"), int) and cfg["tap_ms"] <= 0:
        e.append("tap_ms <= 0")
    if isinstance(order, str):
        for ch in order:
            if ch not in skills:
                e.append("order kljuch " + ch + " net v skills")
        if len(set(order)) != len(order):
            e.append("order s dubljami")
        if set(order) != set(skills.keys()):
            e.append("order i skills raznye mnozhestva")
    for k, s in skills.items():
        if not isinstance(s, dict):
            e.append("skill " + k + " ne dict")
            continue
        cd = s.get("cooldown_ms")
        cm = s.get("cast_ms")
        j = s.get("jitter_ms")
        for nm, v in (("cooldown_ms", cd), ("cast_ms", cm), ("jitter_ms", j)):
            if not isinstance(v, int) or v < 0:
                e.append("skill " + k + ": " + nm + " ne int >= 0")
        if isinstance(cd, int) and isinstance(j, int) and j > cd // 2:
            e.append("skill " + k + ": jitter > cooldown/2")
        if isinstance(cd, int) and isinstance(cm, int) and cm > cd:
            e.append("skill " + k + ": cast > cooldown")
    return e


def load_config(path=None):
    p = path or DEFAULT_PATH
    with open(p, encoding="utf-8") as f:
        cfg = json.load(f)
    e = validate(cfg)
    if e:
        raise ValueError("ROTATION CFG BAD: " + "; ".join(e))
    return cfg


def show(cfg):
    lines = ["enabled=%s order=%s pre_spam=%d spam_step=%d tap=%d" % (
        cfg["enabled"], cfg["order"], cfg["pre_spam_ms"],
        cfg["spam_step_ms"], cfg["tap_ms"])]
    for k in cfg["order"]:
        s = cfg["skills"][k]
        lines.append("  skill %s: cooldown=%d cast=%d jitter=%d" % (
            k, s["cooldown_ms"], s["cast_ms"], s["jitter_ms"]))
    return "\n".join(lines)


def _selftest():
    ok = True
    e = validate(default_config())
    print(("ok " if not e else "FAIL ") + "default valid")
    ok = ok and (not e)
    cases = [
        ("jitter > cd/2", lambda c: c["skills"]["1"].update(jitter_ms=1500)),
        ("cast > cd", lambda c: c["skills"]["2"].update(cast_ms=5000)),
        ("order musornyj kljuch", lambda c: c.update(order="123467")),
        ("order s dubljami", lambda c: c.update(order="112346")),
        ("skill vne order", lambda c: c["skills"].update(
            {"9": {"cooldown_ms": 100, "cast_ms": 0, "jitter_ms": 0}})),
        ("spam_step <= 0", lambda c: c.update(spam_step_ms=0)),
        ("enabled ne bool", lambda c: c.update(enabled="yes")),
    ]
    for name, mut in cases:
        c = copy.deepcopy(default_config())
        mut(c)
        e2 = validate(c)
        print(("ok " if e2 else "FAIL ") + name + " -> otvergnut")
        ok = ok and bool(e2)
    if not ok:
        print("SELFTEST FAILED")
        raise SystemExit(1)
    print("SELFTEST OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(show(load_config()))
        print("ROTATION CFG OK")
