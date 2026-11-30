"""OLIVER-MOUSE v1.1 — подсечка через XTest. ПО УМОЛЧАНИЮ СУХОЙ ПРОГОН.
Реальные события только при dry_run=False И enabled=True (плюс permit в gates).
Сейчас оба флага запрещают ввод — кликов не существует.
Движение плавное 80–150 мс (2–4 шага, ease-out), пауза 120–250 мс, ЛКМ tap.
"""
import random
import time

class Mouse:
    def __init__(self, cfg, bus=None):
        self.cfg = cfg
        a = cfg.get("act", {})
        self.dry = bool(a.get("dry_run", True))
        self.enabled = bool(a.get("enabled", False))
        self.move_ms = tuple(a.get("move_ms", (80, 150)))
        self.pause_ms = tuple(a.get("pause_ms", (120, 250)))
        self.bus = bus
        self._d = None

    def _log(self, msg, lv="info"):
        if self.bus:
            self.bus.log("act", msg, lv)
        else:
            print("[act]", msg)

    def plan(self, sx, sy):
        from app.aim import pointer_xy
        try:
            x0, y0 = pointer_xy()
        except Exception:
            x0, y0 = sx, sy
        dur = random.uniform(*self.move_ms)
        pause = random.uniform(*self.pause_ms)
        steps = random.randint(2, 4)
        pts = []
        for i in range(1, steps + 1):
            k = 1 - (1 - i / float(steps)) ** 2
            pts.append((int(round(x0 + (sx - x0) * k)),
                        int(round(y0 + (sy - y0) * k))))
        return dict(target=(int(sx), int(sy)), start=(x0, y0), pts=pts,
                    move_ms=dur, pause_ms=pause)

    def strike(self, sx, sy):
        a = self.cfg.get("act", {})
        self.dry = bool(a.get("dry_run", True))
        self.enabled = bool(a.get("enabled", False))
        p = self.plan(sx, sy)
        if self.dry:
            self._log("СУХОЙ КЛИК: (%d,%d) из (%d,%d), %d шага за %.0f мс, пауза %.0f мс, ЛКМ"
                      % (sx, sy, p["start"][0], p["start"][1],
                         len(p["pts"]), p["move_ms"], p["pause_ms"]), "ok")
            return p
        if not self.enabled:
            raise RuntimeError("реальные клики запрещены: act.enabled=False")
        self._real(p)
        return p

    def _display(self):
        if self._d is None:
            from Xlib import display
            self._d = display.Display()
            if not self._d.has_extension("XTEST"):
                raise RuntimeError("нет расширения XTEST")
        return self._d

    def _real(self, p):
        from Xlib import X
        from Xlib.ext import xtest
        d = self._display()
        t0 = time.monotonic()
        n = len(p["pts"])
        for i, (x, y) in enumerate(p["pts"]):
            xtest.fake_input(d, X.MotionNotify, x=x, y=y)
            d.sync()
            left = p["move_ms"] / 1000.0 * (i + 1) / n - (time.monotonic() - t0)
            if left > 0:
                time.sleep(left)
        time.sleep(p["pause_ms"] / 1000.0)
        x, y = p["target"]
        xtest.fake_input(d, X.ButtonPress, 1, x=x, y=y)
        d.sync()
        time.sleep(random.uniform(0.04, 0.08))
        xtest.fake_input(d, X.ButtonRelease, 1, x=x, y=y)
        d.sync()
        self._log("КЛИК: (%d,%d)" % (x, y), "warn")

    def release_all(self):
        """Всегда реальное отпускание: защитное действие, не клик."""
        from Xlib import X
        from Xlib.ext import xtest
        d = self._display()
        for b in (1, 3):
            xtest.fake_input(d, X.ButtonRelease, b)
        d.sync()

    def close(self):
        if self._d is not None:
            try:
                self._d.close()
            except Exception:
                pass
            self._d = None

def _selftest():
    from app import config
    cfg = config.load()
    m = Mouse(cfg)
    assert m.dry, "dry_run должен быть True"
    assert not m.enabled, "enabled должен быть False"
    p = m.strike(640, 400)
    assert p["pts"][-1] == (640, 400)
    print("САМОТЕСТ OK: dry_run=%s enabled=%s, X-событий отправлено: 0" % (m.dry, m.enabled))

if __name__ == "__main__":
    _selftest()
