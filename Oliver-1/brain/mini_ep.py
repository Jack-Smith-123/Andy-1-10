"""OLIVER-MINI-EP v1 — менеджер эпизодов мини-игры поверх brain/mini_ctrl.MiniCtrl.
[ЗАМЕР 30.11, mini_live v1] 707 кадров за 60 с, из них 544 'done': MiniCtrl одноразовый,
после конца первой игры он навсегда done, хотя на экране уже новая игра (маркер виден).
Здесь только логика перезапуска: ни часов, ни Tk, ни X11 (время снаружи, t_ms monotonic).
Правило: эпизод завершён (done/timeout) -> зона ИСЧЕЗЛА на >= ep_gap_ms ->
зона ПОЯВИЛАСЬ на >= ep_confirm_ms -> новый MiniCtrl, ep += 1.
Блип зоны посреди игры не перезапускает. Один модуль для CLI и GUI (loop.py позже).
"""
from brain.mini_ctrl import MiniCtrl


class MiniEp:
    def __init__(self, p=None):
        p = dict(p or {})
        self.p = p
        self.gap_ms = float(p.get("ep_gap_ms", 400))
        self.confirm_ms = float(p.get("ep_confirm_ms", 150))
        self.ctrl = MiniCtrl(p)
        self.ep = 1
        self.episodes = []
        self.st = "lost"
        self.cmd = "release"
        self._abs0 = None
        self._pres0 = None
        self._gap_ok = False
        self._saved = False

    def _archive(self):
        if not self._saved:
            s = dict(self.ctrl.stats())
            s["ep"] = self.ep
            self.episodes.append(s)
            self._saved = True

    def feed(self, t_ms, m):
        t = float(t_ms)
        present = bool(m and m.get("zone") is not None)
        if present:
            self._abs0 = None
            if self._pres0 is None:
                self._pres0 = t
        else:
            self._pres0 = None
            if self._abs0 is None:
                self._abs0 = t
        st = self.ctrl.feed(t, m)
        if st in ("done", "timeout"):
            self._archive()
            if self._abs0 is not None and (t - self._abs0) >= self.gap_ms:
                self._gap_ok = True
            if (self._gap_ok and present and self._pres0 is not None
                    and (t - self._pres0) >= self.confirm_ms):
                self.ctrl = MiniCtrl(self.p)
                self.ep += 1
                self._gap_ok = False
                self._saved = False
                st = self.ctrl.feed(t, m)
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
            detail=eps)
