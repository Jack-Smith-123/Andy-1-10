src = open("ui/tabs_bot/params.py", encoding="utf-8").read().splitlines()
a = next(i for i, l in enumerate(src) if "BLOCK-SLIDERS v1" in l)
code = chr(10).join(l[4:] for l in src[a:])
class L:
    def __init__(self, **k): self.t = k.get("text", "")
    def pack(self, **k): pass
    def configure(self, **k): self.t = k.get("text", self.t)
SC = []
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
cy = {}; app = APP()
def mscale(title, key, lo, hi, default, step, fmt):
    return TK().Scale(None, command=lambda v: cy.__setitem__(key, round(float(v), 3)))
ns = dict(_ttk=TT(), _tk=TK(), cy=cy, app=app, parent=None, mscale=mscale)
exec(code, ns)
print("ползунков BLOCK создано:", len(SC))
assert len(SC) == 3, "ползунков неполно: %d" % len(SC)
lo, hi, sp = SC
hi.cmd("220"); lo.cmd("60")
assert cy["block_pause_ms"] == [60.0, 220.0]
lo.cmd("400")
print("зажим мин<=макс:", cy["block_pause_ms"])
assert cy["block_pause_ms"] == [220.0, 220.0]
lo.cmd("60"); sp.cmd("0.25")
from act.human import Human
h = Human(cy)
print("пауза %s · разброс %s · save_soon %d" % (h.block_pause, h.block_tap_spread, app.n))
assert h.block_pause == (60.0, 220.0) and h.block_tap_spread == 0.25 and app.n >= 4
print("BLOCK-SLIDERS-GATE_OK")
