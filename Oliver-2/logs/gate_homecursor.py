import importlib.util, json
from act.human import Human as NEW
sp = importlib.util.spec_from_file_location("old_h", "logs/backup_gui/human_pre_homecursor.py")
OLD = importlib.util.module_from_spec(sp); sp.loader.exec_module(OLD)
hs = open("act/human.py", encoding="utf-8").read()
cs = open("tools/cycle_live.py", encoding="utf-8").read()
ps = open("ui/tabs_bot/params.py", encoding="utf-8").read()
assert 'self.home_cursor = tuple(p.get("home_cursor_px", (0.0, 0.0)))' in hs, "нет параметра"
assert 'say("дом курсора' in cs, "нет телеметрии"
assert ps.count('hscale("') == 2, "ползунков не 2"
print("структура: параметр + телеметрия + 2 ползунка OK")
same = tot = 0
for seed in range(500):
    a = OLD.Human({}, seed=seed); b = NEW({}, seed=seed)
    for i in range(4):
        tot += 1
        same += (a.cast_point((640, 400)) == b.cast_point((640, 400)) and a.cast_hold_ms() == b.cast_hold_ms() and a.next_drift() == b.next_drift() and a.joy_plan() == b.joy_plan())
print("old==new при 0:", same, "/", tot)
assert same == tot, "ПОВЕДЕНИЕ ИЗМЕНИЛОСЬ"
home = (640, 400)
h = NEW({"cast_jitter_px": 200.0, "home_cursor_px": [60.0, 40.0]}, seed=3)
pts = [h.cast_point(home) for _ in range(2000)]
mx = max(abs(p[0] - home[0]) for p in pts)
my = max(abs(p[1] - home[1]) for p in pts)
print("зажим ±60/±40 при джиттере 200: макс |dx|=%.1f |dy|=%.1f" % (mx, my))
assert mx <= 60.0 + 1e-9 and my <= 40.0 + 1e-9, "ВЫШЕЛ ЗА ГРАНИЦЫ"
a = OLD.Human({"cast_jitter_px": 8.0}, seed=5)
b = NEW({"cast_jitter_px": 8.0, "home_cursor_px": [200.0, 200.0]}, seed=5)
eq = all(a.cast_point(home) == b.cast_point(home) for _ in range(500))
print("большой дом не съедает джиттер:", eq)
assert eq
cy = json.load(open("config.json", encoding="utf-8"))["cycle"]
print("провод config.cycle -> Human:", NEW(cy).home_cursor)
src = ps.splitlines()
i = next(k for k, l in enumerate(src) if "HOME-CURSOR v1" in l)
code = chr(10).join(l[4:] for l in src[i:])
SC = []
class L:
    def __init__(self, **k): pass
    def pack(self, **k): pass
    def configure(self, **k): pass
class S:
    def __init__(self, **k): self.cmd = k.get("command")
    def set(self, v): pass
    def pack(self, **k): pass
class TK:
    def Scale(self, parent, **k):
        s = S(**k); SC.append(s); return s
class TT:
    def Label(self, parent, **k): return L(**k)
class APP:
    def __init__(self): self.n = 0
    def save_soon(self): self.n += 1
c2 = {}; app = APP()
exec(code, dict(_ttk=TT(), _tk=TK(), cy=c2, app=app, parent=None))
assert len(SC) == 2, "ползунков создано %d" % len(SC)
SC[0].cmd("60"); SC[1].cmd("40")
print("ползунки пишут:", c2["home_cursor_px"], "| save_soon", app.n)
assert c2["home_cursor_px"] == [60.0, 40.0] and app.n >= 2
SC[0].cmd("20"); SC[1].cmd("150")
assert c2["home_cursor_px"] == [20.0, 150.0], "оси зависимы"
print("оси независимы (X=20 < Y=150):", c2["home_cursor_px"])
h = NEW(c2)
print("доехало до Human:", h.home_cursor)
assert h.home_cursor == (20.0, 150.0)
print("HOME-CURSOR-GATE_OK")
