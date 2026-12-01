"""OLIVER-MINI-EP v2.3 — менеджер эпизодов + эталон зоны (brain/zone_ref).
v1: перезапуск эпизода по gap/confirm (544 'done' кадров в mini_live v1).
v2 [ЗАМЕР 30.11]: перед MiniCtrl зона/zw/off/inside пересчитываются по эталону
эпизода (окклюзия левого края плюмажем: 29/33 ложных inside, в зоне
0.757->0.852). vision/mini v6 НЕ меняется; prog/вердикты не трогаются (они от трека).
Сырая зона сохраняется в m['zone_raw'] для диагностики. Ни часов, ни Tk, ни X11.
"""
from brain.mini_ctrl import MiniCtrl
from brain.zone_ref import ZoneRef

class MiniEp:
    def __init__(self, p=None):
        p = dict(p or {})
        self.p = p
        self.gap_ms = float(p.get("ep_gap_ms", 400))
        self.confirm_ms = float(p.get("ep_confirm_ms", 150))
        self.ctrl = MiniCtrl(p)
        self.zref = ZoneRef(p)
        self.ep = 1
        self.episodes = []
        self.st = "lost"
        self.cmd = "release"
        self.last = None
        self._abs0 = None
        self._pres0 = None
        self._gap_ok = False
        self._saved = False
        self._fixes_acc = 0
        self._ended = False
        self._relocks_acc = 0

    def _archive(self):
        if not self._saved:
            s = dict(self.ctrl.stats())
            s["ep"] = self.ep
            self.episodes.append(s)
            self._saved = True

    def _refit(self, t, m):
        if not m or m.get("zone") is None:
            self.zref.feed(t, None)
            return m
        ref = self.zref.feed(t, m["zone"])
        z = m["zone"]
        if ref is None or (ref[0] == z[0] and ref[1] == z[1]):
            return m
        m2 = dict(m)
        x0, x1 = int(ref[0]), int(ref[1])
        m2["zone_raw"] = tuple(z)
        m2["zone"] = (x0, x1)
        m2["zw"] = x1 - x0
        mk = m.get("marker")
        if mk:
            c = (x0 + x1) / 2.0
            h = max(1.0, (x1 - x0) / 2.0)
            m2["off"] = round((mk["x"] - c) / h, 3)
            m2["inside"] = bool(x0 <= mk["x"] <= x1)
        return m2

    def feed(self, t_ms, m):
        t = float(t_ms)
        present = bool(m and m.get("zone") is not None)
        play = bool(present and m.get("marker") is not None and m.get("prog") is not None)
        if play:
            self._abs0 = None
            if self._pres0 is None:
                self._pres0 = t
        else:
            self._pres0 = None
            if self._abs0 is None:
                self._abs0 = t
        m2 = self._refit(t, m)
        self.last = m2
        st = self.ctrl.feed(t, m2 if play else None)
        if st in ("done", "timeout"):
            self._archive()
            self._ended = True
        if self._ended and self._abs0 is not None and (t - self._abs0) >= self.gap_ms:
            self._gap_ok = True
        if (self._gap_ok and play and self._pres0 is not None
                and (t - self._pres0) >= self.confirm_ms):
            self._fixes_acc += self.zref.fixes
            self._relocks_acc += self.zref.relocks
            self.zref.reset()
            self.ctrl = MiniCtrl(self.p)
            self.ep += 1
            self._gap_ok = False
            self._saved = False
            self._ended = False
            m2 = self._refit(t, m)
            self.last = m2
            st = self.ctrl.feed(t, m2)
        self.st = st
        self.cmd = self.ctrl.cmd
        return st

    def stats(self):
        eps = list(self.episodes)
        if not self._saved:
            s = dict(self.ctrl.stats())
            s["ep"] = self.ep
            eps.append(s)
        return dict(
            episodes=len(eps),
            catch=sum(1 for e in eps if e.get("result") == "catch"),
            fail=sum(1 for e in eps if e.get("result") == "fail"),
            timeout=sum(1 for e in eps if e.get("timeout")),
            presses=sum(e.get("presses", 0) for e in eps),
            releases=sum(e.get("releases", 0) for e in eps),
            zone_fixes=self._fixes_acc + self.zref.fixes,
            zone_relocks=self._relocks_acc + self.zref.relocks,
            detail=eps)
