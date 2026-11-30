"""OLIVER-FOCUS v1: динамический захват — SCAN → TRACK → MINI.
Без X11/Tk/часов: время и находки приходят снаружи. Один модуль CLI+GUI.
SCAN  = широкое окно игры, редкий fps — ищем поплавок.
TRACK = маленький квадрат вокруг якоря, высокий fps — следим.
MINI  = полоса мини-игры + отступ, высокий fps — смотрим только её.
Пороги снаружи [ГИП до замера]. Детектор НЕ меняется: кусок кадра, не масштаб.
"""

def _clamp_box(x0, y0, x1, y1, mon):
    mw, mh = int(mon[0]), int(mon[1])
    x0 = max(0, min(int(x0), mw - 8)); y0 = max(0, min(int(y0), mh - 8))
    x1 = max(x0 + 8, min(int(x1), mw)); y1 = max(y0 + 8, min(int(y1), mh))
    return {"left": x0, "top": y0, "width": x1 - x0, "height": y1 - y0}

def box_around(x, y, size, mon):
    """Квадрат size×size вокруг якоря, центр чуть выше кончика (поплавок сверху)."""
    s = max(48, int(size))
    cx, cy = int(x), int(y - s * 0.35)
    return _clamp_box(cx - s // 2, cy - s // 2, cx + s // 2, cy + s // 2, mon)

def pad_box(band, pad, mon):
    x0, y0, x1, y1 = band
    p = int(pad)
    return _clamp_box(x0 - p, y0 - p, x1 + p, y1 + p, mon)

class Focus:
    def __init__(self, cfg):
        self.cfg = cfg
        self.mode = "scan"
        self.reg = None
        self.fps = 12
        self.why = ""
        self.switches = 0
        self._anchor = None
        self._band = None
        self._lost_at = None
        self._gone_at = None

    def reset(self):
        self.mode = "scan"; self.reg = None; self.why = ""
        self._anchor = self._band = None
        self._lost_at = self._gone_at = None

    def _fps(self, name):
        f = self.cfg.get("focus", {})
        return int(f.get("fps_" + name, self.cfg.get("screen", {}).get("fps", 12)))

    def update(self, t_ms, mon, wide, anchor=None, band=None, verify_open=False):
        f = self.cfg.get("focus", {})
        size = int(f.get("track_size", 96))
        lost_ms = float(f.get("lost_ms", 500))
        gone_ms = float(f.get("mini_gone_ms", 700))
        pad = int(f.get("mini_pad", 20))
        prev = self.mode

        if self.mode == "mini":
            if band:
                self._gone_at = None; self._band = band
                self.reg = pad_box(band, pad, mon)
            else:
                if self._gone_at is None: self._gone_at = t_ms
                if t_ms - self._gone_at >= gone_ms:
                    self.mode = "scan"; self.reg = wide
                    self._band = None; self.why = "полоса исчезла"
                else:
                    self.reg = pad_box(self._band, pad, mon) if self._band else wide
        elif self.mode == "track":
            if band:
                self.mode = "mini"; self._band = band
                self.reg = pad_box(band, pad, mon); self.why = "мини-игра"
            elif anchor:
                self._lost_at = None; self._anchor = anchor
                self.reg = box_around(anchor[0], anchor[1], size, mon)
            else:
                if self._lost_at is None: self._lost_at = t_ms
                if not verify_open and t_ms - self._lost_at >= lost_ms:
                    self.mode = "scan"; self.reg = wide; self.why = "якорь потерян"
                else:
                    self.reg = box_around(self._anchor[0], self._anchor[1], size, mon) \
                        if self._anchor else wide
        else:  # scan
            self.reg = wide
            if band:
                self.mode = "mini"; self._band = band
                self.reg = pad_box(band, pad, mon); self.why = "мини-игра"
            elif anchor:
                self.mode = "track"; self._anchor = anchor
                self.reg = box_around(anchor[0], anchor[1], size, mon)
                self.why = "поплавок найден"

        if self.mode != prev:
            self.switches += 1
        self.fps = self._fps(self.mode)
        return self.mode, self.reg, self.fps
