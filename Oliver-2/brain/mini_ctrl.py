"""OLIVER-MINI-CTRL v2 — чистый автомат мини-игры + надёжный done-детект.
Время снаружи (t_ms). Внутри нет часов/Tk/ввода. Вход feed: m=mini.read(...) или None.
Состояния: play / lost / done / timeout. Команда: hold / release. hold_dir=+1 (замер+гайд).

done-детект v2 (замер 30.11): prog насыщается ~0.95 (центроид рыбки у жёлтого конца),
поэтому done_at=0.99 почти не срабатывает, а порог prog ловит глючный первый кадр.
Надёжно: ЗОНА ПРОПАЛА (m is None) и держится >= gone_ms ПОСЛЕ начала игры (_started).
 result = catch если prog_last >= done_prog иначе fail.
Короткая потеря (<gone_ms) = lost, не done. Потеря до игры = не done. release на lost/done/timeout.
"""

class MiniCtrl:
    def __init__(self, p=None):
        p = p or {}
        self.band = float(p.get("band", 0.35))
        self.lookahead_ms = float(p.get("lookahead_ms", 120))
        # RIGHT-BAND v1: сдвиг цели вправо, 0.0 = ничего не меняется
        self.target_shift = float(p.get("target_shift", 0.0))
        self.hold_dir = int(p.get("hold_dir", 1))
        self.done_at = float(p.get("done_at", 0.99))
        self.done_prog = float(p.get("done_prog", 0.85))
        self.gone_ms = float(p.get("gone_ms", 600))
        self.max_ms = float(p.get("max_ms", 45000))
        self.v_alpha = float(p.get("v_alpha", 0.5))
        self.v_gap_ms = float(p.get("v_gap_ms", 500))
        self.reset()

    def reset(self):
        self.cmd = "release"
        self.st = "lost"
        self.events = []
        self.counts = {"play": 0, "lost": 0, "done": 0, "timeout": 0}
        self.presses = 0
        self.releases = 0
        self.play_frames = 0
        self.inzone_frames = 0
        self.hold_frames = 0
        self.max_off = 0.0
        self.off_sum = 0.0
        self.v = None
        self.off_last = None
        self.prog_last = None
        self._x = None
        self._t = None
        self._t0 = None
        self._done = False
        self._timeout = False
        self._zg_since = None
        self._started = False
        self.result = None

    def _set_cmd(self, t_ms, cmd):
        if cmd == self.cmd:
            return
        self.cmd = cmd
        if cmd == "hold":
            self.presses += 1
            self.events.append((t_ms, "press"))
        else:
            self.releases += 1
            self.events.append((t_ms, "release"))

    def feed(self, t_ms, m):
        t_ms = float(t_ms)
        if self._t0 is None:
            self._t0 = t_ms
        if m is None:
            if self._zg_since is None:
                self._zg_since = t_ms
        else:
            self._zg_since = None
        if self._done:
            st = "done"
        elif self._timeout or (t_ms - self._t0) > self.max_ms:
            if not self._timeout:
                self._timeout = True
                self.events.append((t_ms, "timeout"))
            st = "timeout"
        elif m is None or m.get("marker") is None or m.get("zone") is None:
            st = "lost"
            self._x = None
            self._t = None
            self.v = None
        else:
            st = "play"
            x = float(m["marker"]["x"])
            x0, x1 = m["zone"]
            half = max(1.0, (x1 - x0) / 2.0)
            off = m.get("off")
            if off is None:
                off = (x - (x0 + x1) / 2.0) / half
            off = float(off)
            if self._x is not None and self._t is not None:
                dt = t_ms - self._t
                if dt > 0:
                    if dt > self.v_gap_ms:
                        self.v = None
                    else:
                        vi = (x - self._x) / dt
                        self.v = vi if self.v is None else (
                            self.v_alpha * vi + (1 - self.v_alpha) * self.v)
            self._x = x
            self._t = t_ms
            pred = off - self.target_shift + (0.0 if self.v is None else self.v * self.lookahead_ms / half)
            pred = max(-2.0, min(2.0, pred))
            if pred < -self.band:
                want = 1
            elif pred > self.band:
                want = -1
            else:
                want = 0
            if want == self.hold_dir:
                self._set_cmd(t_ms, "hold")
            elif want == -self.hold_dir:
                self._set_cmd(t_ms, "release")
            prog = m.get("prog")
            if prog is not None:
                self.prog_last = float(prog)
                if self.prog_last >= self.done_at:
                    self._done = True
                    self.result = "catch"
                    self.events.append((t_ms, "done"))
                    st = "done"
            self.play_frames += 1
            self.inzone_frames += 1 if m.get("inside") else 0
            self.off_sum += abs(off)
            self.max_off = max(self.max_off, abs(off))
            self.off_last = off
        if st == "play":
            self._started = True
        if (not self._done and not self._timeout and self._started
                and self._zg_since is not None
                and (t_ms - self._zg_since) >= self.gone_ms):
            self._done = True
            self.result = ("catch" if (self.prog_last is not None
                                       and self.prog_last >= self.done_prog) else "fail")
            self.events.append((t_ms, "done"))
            st = "done"
        if st in ("lost", "done", "timeout"):
            self._set_cmd(t_ms, "release")
        if st == "play" and self.cmd == "hold":
            self.hold_frames += 1
        self.counts[st] += 1
        self.st = st
        return st

    def stats(self):
        n = self.play_frames
        return dict(
            frames=sum(self.counts.values()), states=dict(self.counts),
            presses=self.presses, releases=self.releases,
            inzone=round(self.inzone_frames / n, 3) if n else None,
            hold=round(self.hold_frames / n, 3) if n else None,
            off_mean=round(self.off_sum / n, 3) if n else None,
            off_max=round(self.max_off, 3),
            prog=self.prog_last, done=self._done, timeout=self._timeout,
            result=self.result)
