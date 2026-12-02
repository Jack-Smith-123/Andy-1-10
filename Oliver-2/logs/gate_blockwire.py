import json
from act.human import Human
def sl(path, sp, ep, cut):
    s = open(path, encoding="utf-8").read().splitlines()
    a = next(i for i, l in enumerate(s) if sp(l.strip()))
    b = next(i for i in range(a + 1, len(s)) if ep(s[i].strip()))
    return chr(10).join(l[cut:] for l in s[a:b + 1])
N = "tools/cycle_live.py"
O = "logs/backup_gui/cycle_live_pre_blockwire.py"
e = lambda t: t.startswith('stat["joys"]')
pn = sl(N, lambda t: t == "if joy_on:", e, 20)
po = sl(O, lambda t: t == "joy_plan = hum.joy_plan()", e, 20)
def run(code, on, seed):
    h = Human({}, seed=seed)
    ns = dict(hum=h, joy_on=on, stat=dict(joys=[]))
    exec(code, ns)
    return ns["joy_plan"], h.debt_ms, h.rng.getstate()
same = sum(run(po, True, s) == run(pn, True, s) for s in range(500))
print("ВКЛ: old==new", same, "/ 500")
assert same == 500, "ПОВЕДЕНИЕ ИЗМЕНИЛОСЬ"
off = [run(pn, False, s) for s in range(500)]
assert all(p["mode"] == "off" and p["actions"] == [] and d == 0.0 for p, d, r in off)
z = [p["sleep_ms"] for p, d, r in off]
print("ВЫКЛ: mode=off · тапов 0 · долг 0 · ждём %.0f..%.0f мс" % (min(z), max(z)))
assert 2600 <= min(z) and max(z) <= 3600
j = lambda p: sl(p, lambda t: t == 'elif state == "JOY":', lambda t: t == 'state = "CAST"', 8)
print("JOY-исполнитель идентичен:", j(N) == j(O))
assert j(N) == j(O), "исполнитель изменился"
c = json.load(open("config.json", encoding="utf-8"))
w = lambda d: bool((d.get("auto_cycle") or {}).get("joy", True))
print("провод: joy=%s -> %s | нет ключа -> %s | false -> %s" % (c.get("auto_cycle", {}).get("joy"), w(c), w({}), w({"auto_cycle": {"joy": False}})))
assert w({}) and not w({"auto_cycle": {"joy": False}})
print("BLOCK-WIRE-GATE_OK")
