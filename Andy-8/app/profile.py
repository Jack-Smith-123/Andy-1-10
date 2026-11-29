"""Текстовый профиль настроек: экспорт из Andy, приём и разбор в боте."""
import json
import time

MAGIC = "ANDY-PROFILE"
VER = 1
APPLY = ("detector", "signal", "record", "bars", "hsv", "table", "report")
KEEP = ("screen", "measure", "meta")


def measure_of(groups):
    gi = [g for g in groups if g["cls"] == "idle" and g["use"]]
    gc = [g for g in groups if g["cls"] == "bite" and g["use"]]
    m = dict(idle_sets=len(gi), bite_sets=len(gc),
             idle_frames=sum(g["st"]["n"] for g in gi),
             bite_frames=sum(g["st"]["n"] for g in gc))
    if gi:
        m["idle_false_frames"] = sum(g["st"]["zeros"] for g in gi)
        m["idle_max_run"] = max(g["st"]["maxrun"] for g in gi)
        m["idle_frac_max"] = max(g["st"]["frac"] for g in gi)
        m["idle_dives_max"] = max(g["st"]["dives"] for g in gi)
    if gc:
        m["bite_min_run"] = min(g["st"]["maxrun"] for g in gc)
        m["bite_frac_min"] = min(g["st"]["frac"] for g in gc)
        m["bite_dives_min"] = min(g["st"]["dives"] for g in gc)
    if gi and gc:
        m["gap_frac"] = round(m["bite_frac_min"] - m["idle_frac_max"], 3)
        m["gap_dives"] = m["bite_dives_min"] - m["idle_dives_max"]
    return m


def _flat(d, prefix=""):
    out = []
    for k, v in sorted(d.items(), key=lambda t: str(t[0])):
        key = prefix + str(k)
        if isinstance(v, dict):
            out += _flat(v, key + ".")
        else:
            out.append((key, json.dumps(v, ensure_ascii=False)))
    return out


def dump(cfg, measure=None, sections=None):
    secs = list(sections or APPLY)
    L = ["%s v%d" % (MAGIC, VER),
         "# создан %s" % time.strftime("%Y-%m-%d %H:%M:%S"),
         "# формат: [секция], затем key = значение (JSON)", ""]
    for s in secs:
        if s not in cfg:
            continue
        L.append("[%s]" % s)
        for k, v in _flat(cfg[s]):
            L.append("%s = %s" % (k, v))
        L.append("")
    if measure:
        L.append("[measure]")
        for k, v in _flat(measure):
            L.append("%s = %s" % (k, v))
        L.append("")
    return "\n".join(L) + "\n"


def parse(text):
    secs, errs = {}, []
    lines = (text or "").strip().splitlines()
    if not lines or not lines[0].startswith(MAGIC):
        errs.append("нет заголовка %s — это не профиль" % MAGIC)
    cur = None
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if not s or s.startswith("#") or s.startswith(MAGIC):
            continue
        if s.startswith("[") and s.endswith("]"):
            cur = s[1:-1].strip()
            secs.setdefault(cur, {})
            continue
        if "=" not in s or cur is None:
            errs.append("строка %d: не понял «%s»" % (i, s[:40]))
            continue
        k, v = s.split("=", 1)
        k, v = k.strip(), v.strip()
        try:
            val = json.loads(v)
        except Exception:
            val = v
        node = secs[cur]
        parts = k.split(".")
        for p in parts[:-1]:
            node = node.setdefault(p, {})
            if not isinstance(node, dict):
                errs.append("строка %d: конфликт ключа %s" % (i, k))
                break
        else:
            node[parts[-1]] = val
    return secs, errs


def _merge(dst, src):
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            _merge(dst[k], v)
        else:
            dst[k] = v


def apply(cfg, secs, want):
    log = []
    for name in want:
        if name not in secs:
            continue
        if name in APPLY:
            old = cfg.setdefault(name, {})
            before = json.dumps(old, sort_keys=True, ensure_ascii=False)
            _merge(old, secs[name])
            after = json.dumps(old, sort_keys=True, ensure_ascii=False)
            log.append("%-10s применено%s"                       % (name, "" if before != after else " (без изменений)"))
        else:
            cfg.setdefault("profile", {})[name] = secs[name]
            log.append("%-10s сохранено как справка (не применяется)" % name)
    return log
