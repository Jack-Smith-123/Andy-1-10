import json
from act.human import Human
cy = json.load(open("config.json", encoding="utf-8"))["cycle"]
h = Human(cy, seed=7)
ps = [h.joy_plan()["pause_ms"] for _ in range(500)]
print("пауза: %.0f..%.0f мс · все в 60..220: %s" % (min(ps), max(ps), all(60 <= p <= 220 for p in ps)))
assert all(60 <= p <= 220 for p in ps)
h2 = Human(cy, seed=11)
pr = [p for p in (h2.joy_plan() for _ in range(500)) if p["mode"] == "tap_pair"]
eq = all(p["actions"][0][1] == p["actions"][1][1] for p in pr)
print("spread=0 -> S и W одинаковые:", eq, "| пар:", len(pr))
assert eq and len(pr) > 50
src = open("tools/cycle_live.py", encoding="utf-8").read().splitlines()
i = next(k for k, l in enumerate(src) if l.strip() == 'elif state == "JOY":')
j = next(k for k in range(i + 1, len(src)) if src[k].strip() == 'state = "CAST"')
code = chr(10).join(l[8:] for l in src[i:j + 1]).replace("elif", "if", 1)
class T:
    def __init__(self): self.s = 0.0
    def sleep(self, x): self.s += x
class IO:
    def __init__(self): self.k = []
    def key(self, k, ms): self.k.append((k, round(ms, 1)))
t, io = T(), IO()
ns = dict(time=t, io=io, say=lambda *a: None, state="JOY",
          joy_plan=dict(mode="tap_pair", actions=[("s", 60.0, 0.0), ("w", 60.0, 0.0)], sleep_ms=0.0, pause_ms=140.0))
exec(code, ns)
print("JOY пауза 140: ждём %.0f мс · тапы %s · -> %s" % (t.s * 1000.0, io.k, ns["state"]))
assert 270 <= t.s * 1000.0 <= 300 and ns["state"] == "CAST"
print("BLOCK-PAUSE-ON_OK")
