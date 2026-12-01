"""OLIVER-ZONE-REF v1 — эталон зоны мини-игры на эпизод (деокклюзия левого края).
[ЗАМЕР 30.11, wet 204340/204825] зона статична (|Δ|<=2 px за 15-20 с), правый край
не менялся ни разу; левый сужается 694->704 ТОЛЬКО когда маркер у левого края
(плюмаж закрывает зелёные колонки): 42/53 кадров, inside неверен 29/33,
в зоне 0.757->0.852 и 0.784->0.868 при пересчёте по модальной зоне.
Правило: окклюзия только СУЖАЕТ -> эталон = самый широкий правдоподобный extent.
Расширение подтверждается ref_confirm кадрами (защита от глюк-кадра) и только
при большом пересечении (скачок зоны в другое место — не расширение, а relock).
Relock: сырая зона стабильна +-2 px и отличается от эталона >= ref_relock_ms ->
принять сырую [ГИП: зона стоит, это страховка на будущие прыгающие зоны].
Ни часов, ни Tk, ни X11: время снаружи. Сброс на новый эпизод делает MiniEp.
"""

class ZoneRef:
    def __init__(self, p=None):
        p = dict(p or {})
        self.min_w = int(p.get("ref_min_w", 80))
        self.max_w = int(p.get("ref_max_w", 260))
        self.confirm = max(1, int(p.get("ref_confirm", 2)))
        self.overlap = float(p.get("ref_overlap", 0.8))
        self.relock_ms = float(p.get("ref_relock_ms", 1500))
        self.reset()

    def reset(self):
        self.ref = None
        self.fixes = 0
        self.expands = 0
        self.relocks = 0
        self._pend = None
        self._pend_n = 0
        self._alt = None
        self._alt_from = None

    def feed(self, t_ms, zone):
        t = float(t_ms)
        if zone is None:
            self._alt = None
            self._alt_from = None
            return self.ref
        x0, x1 = int(zone[0]), int(zone[1])
        if not (self.min_w <= x1 - x0 <= self.max_w):
            return self.ref
        raw = (x0, x1)
        if self.ref is None:
            self.ref = raw
            return self.ref
        r0, r1 = self.ref
        overlap = min(r1, x1) - max(r0, x0)
        wide = (min(r0, x0), max(r1, x1))
        if (wide != self.ref and wide[1] - wide[0] <= self.max_w
                and overlap >= self.overlap * max(r1 - r0, x1 - x0)):
            if wide == self._pend:
                self._pend_n += 1
            else:
                self._pend = wide
                self._pend_n = 1
            if self._pend_n >= self.confirm:
                self.ref = wide
                self.expands += 1
                self._pend = None
                self._pend_n = 0
                self._alt = None
                self._alt_from = None
        if raw != self.ref and (abs(x0 - self.ref[0]) > 2
                                or abs(x1 - self.ref[1]) > 2):
            if (self._alt is not None and abs(x0 - self._alt[0]) <= 2
                    and abs(x1 - self._alt[1]) <= 2):
                if t - self._alt_from >= self.relock_ms:
                    self.ref = raw
                    self.relocks += 1
                    self._alt = None
                    self._alt_from = None
            else:
                self._alt = raw
                self._alt_from = t
        else:
            self._alt = None
            self._alt_from = None
        if raw != self.ref:
            self.fixes += 1
        return self.ref
