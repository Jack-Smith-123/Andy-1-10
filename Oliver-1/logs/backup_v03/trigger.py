"""OLIVER-TRIGGER v1 — чистый автомат подтверждения клёва.

Время снаружи (t_ms). Внутри нет часов, Tk, ввода — только логика.
Состояния кадра: calm / bite / lost / noise.
  lost  = детектор вернул None (якоря нет). НЕ покой, отдельный счётчик.
  noise = якорь мелкий: n < min_n. Гейт качества, min_n=0 = выключен.
Пороги детектора НЕ дублирует: r["bite"] берётся как есть (детектор заморожен).
K подряд bite -> событие fire (один раз), обратный взвод после rearm_calm покоев.
D=0: канал сдвига by выключен (замер: режим d давал 2/6 ложных на покое).
База by копится онлайн из первых ref годных кадров; при D=0 ни на что не влияет.
"""


class Trigger:
    def __init__(self, p=None):
        p = p or {}
        self.K = int(p.get("need_run", 3))
        self.D = int(p.get("min_shift", 0))
        self.ref = max(1, int(p.get("ref", 8)))
        self.min_n = int(p.get("min_n", 0))
        self.rearm = int(p.get("rearm_calm", 4))
        self.reset()

    def reset(self):
        self.run = 0
        self.max_run = 0
        self.calm_run = 0
        self.armed = True
        self.base = None
        self._head = []
        self.events = []
        self.counts = {"calm": 0, "bite": 0, "lost": 0, "noise": 0}
        self.first_fire = None
        self.fires = 0

    def _median_head(self):
        h = sorted(self._head)
        m = len(h) // 2
        return int((h[m - 1] + h[m]) / 2) if len(h) % 2 == 0 else h[m]

    def feed(self, t_ms, r):
        """Один кадр. Возвращает состояние; события копятся в self.events."""
        if r is None:
            st = "lost"
            self.run = 0
            self.calm_run = 0
        elif self.min_n and int(r.get("n", 0)) < self.min_n:
            st = "noise"
            self.run = 0
            self.calm_run = 0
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
            if bool(r["bite"]) and geom:
                st = "bite"
                self.run += 1
                self.max_run = max(self.max_run, self.run)
                self.calm_run = 0
                if self.armed and self.run >= self.K:
                    self.armed = False
                    self.fires += 1
                    if self.first_fire is None:
                        self.first_fire = float(t_ms)
                    self.events.append((float(t_ms), "fire"))
            else:
                st = "calm"
                self.run = 0
                self.calm_run += 1
                if not self.armed and self.calm_run >= self.rearm:
                    self.armed = True
                    self.events.append((float(t_ms), "rearm"))
        self.counts[st] += 1
        return st
