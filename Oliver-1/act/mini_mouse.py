"""OLIVER-MINI-MOUSE v1: hold/release ЛКМ для мини-игры, ОТДЕЛЬНЫЙ от strike.
По умолчанию СУХОЙ (mini.dry_run=True): только состояние+лог, без X11.
Состояние кнопки отслеживается; release_all идемпотентен (паника/выход/Ctrl+C).
Реальные клики только если mini.dry_run=False (или --wet у mini_live).
"""
from Xlib import X, display
from Xlib.ext import xtest


class MiniMouse:
    def __init__(self, cfg, bus=None, dry=None):
        m = cfg.get("mini", {})
        self.dry = bool(m.get("dry_run", True)) if dry is None else bool(dry)
        self.bus = bus
        self.down = False
        self._d = None
        self.presses = 0
        self.releases = 0

    def _disp(self):
        if self._d is None:
            self._d = display.Display()
        return self._d

    def _log(self, msg, level="info"):
        if self.bus:
            self.bus.log("mini", msg, level)

    def hold(self):
        if self.down:
            return False
        self.down = True
        self.presses += 1
        if self.dry:
            self._log("DRY hold (ЛКМ была бы зажата)", "dim")
            return True
        d = self._disp()
        xtest.fake_input(d, X.ButtonPress, 1)
        d.sync()
        self._log("hold: ЛКМ зажата", "ok")
        return True

    def release(self):
        if not self.down:
            return False
        self.down = False
        self.releases += 1
        if self.dry:
            self._log("DRY release", "dim")
            return True
        d = self._disp()
        xtest.fake_input(d, X.ButtonRelease, 1)
        d.sync()
        self._log("release: ЛКМ отпущена", "ok")
        return True

    def release_all(self):
        if self.dry:
            self.down = False
            return
        try:
            d = self._disp()
            xtest.fake_input(d, X.ButtonRelease, 1)
            d.sync()
        except Exception as e:
            self._log("release_all: %s" % e, "err")
        self.down = False

    def close(self):
        self.release_all()
        if self._d is not None:
            try:
                self._d.close()
            except Exception:
                pass
            self._d = None
