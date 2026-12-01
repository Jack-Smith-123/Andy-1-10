"""OLIVER-GAMEWIN v1: окно игры = область захвата. Только чтение X11.
Кэш 1.5 с: окно не прыгает каждый кадр, а опрос всех окон стоит дорого.
Один модуль для цикла, CLI и вкладки настроек.
"""
import time
from act import winfind


class GameWin:
    def __init__(self, cfg):
        self.cfg = cfg
        self._at = 0.0
        self._win = None
        self.miss = 0

    def get(self, force=False):
        now = time.monotonic()
        if force or now - self._at > 1.5:
            self._at = now
            try:
                ws = winfind.find(self.cfg.get("act", {}).get("focus_match", "albion"))
                w = ws[0] if ws else None
            except Exception:
                w = None
            if w is None:
                self.miss += 1
            self._win = w
        return self._win

    def region(self, mon):
        w = self.get()
        if not w:
            return None
        mw, mh = int(mon[0]), int(mon[1])
        x = max(0, min(int(w["x"]), mw - 1))
        y = max(0, min(int(w["y"]), mh - 1))
        return {"left": x, "top": y,
                "width": max(32, min(int(w["w"]), mw - x)),
                "height": max(32, min(int(w["h"]), mh - y))}
