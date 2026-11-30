"""OLIVER-TRIGGER v2.2 — чистый автомат подтверждения клёва.

Время снаружи (t_ms, monotonic). Внутри нет часов, Tk, ввода.
Состояния кадра: calm / bite / lost / noise.
  lost  = детектор вернул None. НЕ покой: взвод не восстанавливает.
  noise = якорь мелкий (n < min_n). min_n=0 = выключен (замер group1).
K подряд bite -> fire, ОДИН на эпизод клёва.

v2: обратный взвод по ВРЕМЕНИ (rearm_ms), а не по кадрам.
Причина: 4 кадра ≈ 333 мс, а покой между нырками внутри одного клёва
~300-400 мс → 3-4 fire на один клёв (живой лог 30.11).
Пороги детектора не дублирует: r["bite"] берётся как есть.
v2.1: граница эпизода = покой >= rearm_ms, независимо от взвода
(иначе клёв без fire не закрывал эпизод и счётчик врал).
"""


class Trigger:
    def __init__(self, p=None):
        p = p or {}
        self.K = int(p.get("need_run", 3))
        self.need_ms = float(p.get("need_ms", 0))
        self.D = int(p.get("min_shift", 0))
        self.ref = max(1, int(p.get("ref", 8)))
        self.min_n = int(p.get("min_n", 0))
        self.rearm_ms = float(p.get("rearm_ms", 1200))
        self.reset()

    def reset(self):
        self.run = 0
        self._run_t0 = None
        self.max_run = 0
        self.calm_ms = 0.0
        self._calm_from = None
        self.armed = True
        self.base = None
        self._head = []
        self._in_ep = False
        self.events = []
        self.counts = {"calm": 0, "bite": 0, "lost": 0, "noise": 0}
        self.first_fire = None
        self.fires = 0
        self.episodes = 0

    def _median_head(self):
        h = sorted(self._head)
        m = len(h) // 2
        return int((h[m - 1] + h[m]) / 2) if len(h) % 2 == 0 else h[m]

    def feed(self, t_ms, r):
        t_ms = float(t_ms)
        if r is None:
            st = "lost"
        elif self.min_n and int(r.get("n", 0)) < self.min_n:
            st = "noise"
        else:
            by = int(r["by"])
            if self.base is None:
                self._head.append(by)
                if len(self._head) >= self.ref:
                    self.base = self._median_head()
            if self.D:
                ref = self.base if self.base is not None else by
                geom = (by - ref) >= self.D
            else:
                geom = True
            st = "bite" if (bool(r["bite"]) and geom) else "calm"

        if st == "bite":
            if not self._in_ep:
                self._in_ep = True
                self.episodes += 1
            if self.run == 0:
                self._run_t0 = t_ms
            self.run += 1
            self.max_run = max(self.max_run, self.run)
            self._calm_from = None
            self.calm_ms = 0.0
            run_ms = (t_ms - self._run_t0) if self._run_t0 is not None else 0.0
            if self.armed and self.run >= self.K and (
                    self.need_ms <= 0 or run_ms >= self.need_ms):
                self.armed = False
                self.fires += 1
                if self.first_fire is None:
                    self.first_fire = t_ms
                self.events.append((t_ms, "fire"))
        else:
            self.run = 0
            if st == "calm":
                if self._calm_from is None:
                    self._calm_from = t_ms
                self.calm_ms = t_ms - self._calm_from
                if self.calm_ms >= self.rearm_ms:
                    self._in_ep = False
                    if not self.armed:
                        self.armed = True
                        self.events.append((t_ms, "rearm"))
            else:
                self._calm_from = None
                self.calm_ms = 0.0
        self.counts[st] += 1
        return st
