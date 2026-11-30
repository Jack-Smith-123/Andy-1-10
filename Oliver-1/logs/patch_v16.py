import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def edit(path, mark, pairs):
    s = open(path, encoding="utf-8").read()
    if mark in s:
        print(path, ": уже — пропускаю"); return
    for old, new in pairs:
        assert s.count(old) == 1, path + ": якорь: " + old[:60]
        s = s.replace(old, new, 1)
    open(path, "w", encoding="utf-8").write(s)
    print(path, ": пропатчен")

edit("app/loop.py", "OLIVER-LOOP v6.2", [
    ("OLIVER-LOOP v6.1:", "OLIVER-LOOP v6.2:"),
    ("        self._gw = None; self._gw_ok = False; self._win = None; self._win_at = 0.0",
     "        self._gw = None; self._gw_ok = False; self._win = None; self._win_at = 0.0\n"
     "        self.pv_base = None; self._pv_at = 0.0"),
    ('        self.mode = "scan"\n        if self.focus is not None:',
     '        self.mode = "scan"\n        self.pv_base = None; self._pv_at = 0.0\n'
     '        if self.focus is not None:'),
    ("                with self._lock:\n                    self.latest = (t_ms, r, im, st)",
     '                if self.mode == "scan":\n'
     '                    self.pv_base = (im, reg)\n'
     '                else:\n'
     '                    pv_ms = float(self.cfg.get("preview", {}).get("pv_refresh_ms", 350))\n'
     '                    now_pv = time.monotonic()\n'
     '                    if self.pv_base is None or (now_pv - self._pv_at) * 1000.0 >= pv_ms:\n'
     '                        self._pv_at = now_pv\n'
     '                        try:\n'
     '                            wreg = self._wide_region(cap)\n'
     '                            self.pv_base = (cap.grab(wreg), wreg)\n'
     '                        except Exception:\n'
     '                            pass\n'
     "                with self._lock:\n                    self.latest = (t_ms, r, im, st)"),
])

edit("ui/tabs_bot/ray.py", "active_color", [
    ('color_row("zone_color", "цвет коридора", "#8fc9a9")',
     'color_row("zone_color", "цвет коридора", "#8fc9a9")\n'
     '    color_row("active_color", "цвет активной рамки", "#ff8c1a")'),
])

edit("ui/tabs_bot/capture.py", "pv_refresh_ms", [
    ('scale("макс. зум превью (track/mini)", 1, 8, "preview", "zoom_max")',
     'scale("обновление фона превью, мс", 150, 1000, "preview", "pv_refresh_ms")'),
])

from app import config
cfg = config.load()
pv = cfg.setdefault("preview", {})
pv["active_color"] = "#ff8c1a"
pv["pv_refresh_ms"] = 350
cfg.setdefault("focus", {})["mini_pad"] = 30   # чтобы в mini-ROI попала и синяя полоса с маркером
config.save(cfg)
print("config: active_color=#ff8c1a, pv_refresh_ms=350, mini_pad=30")
