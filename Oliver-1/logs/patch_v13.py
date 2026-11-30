"""OLIVER-PATCH v13: динамический захват SCAN/TRACK/MINI + need_ms в триггере."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def edit(path, mark, pairs):
    src = open(path, encoding="utf-8").read()
    if mark in src:
        print(path, ": уже пропатчен — пропускаю"); return
    for old, new in pairs:
        assert src.count(old) == 1, path + ": якорь не найден ровно один раз: " + old[:60]
        src = src.replace(old, new, 1)
    assert mark in src
    open(path, "w", encoding="utf-8").write(src)
    print(path, ": пропатчен")

# --- триггер v2.2: подтверждение по ВРЕМЕНИ (need_ms), K остаётся минимумом ---
edit("brain/trigger.py", "OLIVER-TRIGGER v2.2", [
    ("OLIVER-TRIGGER v2.1", "OLIVER-TRIGGER v2.2"),
    ('        self.K = int(p.get("need_run", 3))',
     '        self.K = int(p.get("need_run", 3))\n'
     '        self.need_ms = float(p.get("need_ms", 0))'),
    ("    def reset(self):\n        self.run = 0",
     "    def reset(self):\n        self.run = 0\n        self._run_t0 = None"),
    ("            self.run += 1",
     "            if self.run == 0:\n                self._run_t0 = t_ms\n"
     "            self.run += 1"),
    ("            if self.armed and self.run >= self.K:",
     "            run_ms = (t_ms - self._run_t0) if self._run_t0 is not None else 0.0\n"
     "            if self.armed and self.run >= self.K and (\n"
     "                    self.need_ms <= 0 or run_ms >= self.need_ms):"),
])

# --- конфиг v6: секция focus + need_ms ---
edit("app/config.py", "OLIVER-CONFIG v6", [
    ("OLIVER-CONFIG v5:", "OLIVER-CONFIG v6:"),
    ('    "hotkeys": {"on": True, "run": "F1", "mode": "F2"},',
     '    "hotkeys": {"on": True, "run": "F1", "mode": "F2"},\n'
     '    "focus": {"fps_scan": 8, "fps_track": 30, "fps_mini": 30,\n'
     '              "track_size": 96, "lost_ms": 500, "mini_gone_ms": 700, "mini_pad": 20},'),
    ('        "need_run": 3, "min_shift": 0, "ref": 8,',
     '        "need_run": 3, "need_ms": 140, "min_shift": 0, "ref": 8,'),
])

# --- цикл v5: фокус управляет областью и fps ---
p = "app/loop.py"
src = open(p, encoding="utf-8").read()
if "OLIVER-FOCUS-LIVE v1" in src:
    print(p, ": уже пропатчен — пропускаю")
else:
    def rep(old, new, name, cnt=1):
        global src
        n = src.count(old)
        assert n == cnt, "loop: %s (найдено %d, ждали %d): %r" % (name, n, cnt, old[:60])
        src = src.replace(old, new, cnt)
    src = re.sub(r"OLIVER-LOOP v[0-9.]+", "OLIVER-LOOP v5", src, count=1)
    rep("from app import gamewin",
        "from app import gamewin\nfrom app.focus import Focus", "import Focus")
    rep("    @property\n    def active(self):",
        '        self.focus = None\n        self.mode = "scan"\n'
        '        self.fps_now = 0\n        self._mini_band = None\n'
        '        self._r_now = None\n\n'
        "    @property\n    def active(self):", "init fields")
    rep("        self._stop.clear()",
        "        self.mode = \"scan\"; self._mini_band = None; self._r_now = None\n"
        "        if self.focus is not None:\n            self.focus.reset()\n"
        "        self._stop.clear()", "start reset")
    rep("    def _region(self, cap):",
        "    def _wide_region(self, cap):", "rename _region")
    REGION = '''    def _region(self, cap):
        """OLIVER-FOCUS-LIVE v1: SCAN окно / TRACK поплавок / MINI полоса."""
        wide = self._wide_region(cap)
        mon = [int(self.mon["width"]), int(self.mon["height"])]
        if self.focus is None:
            self.focus = Focus(self.cfg)
        anchor = None
        r0, reg0 = self._r_now, getattr(self, "reg_now", None)
        if r0 is not None and reg0:
            anchor = (reg0["left"] + int(r0["cx"]), reg0["top"] + int(r0["by"]))
        prev = self.focus.mode
        mode, reg, fps = self.focus.update(
            time.monotonic() * 1000.0, mon, wide,
            anchor=anchor, band=self._mini_band,
            verify_open=bool(self._verify_from))
        if prev == "mini" and mode != "mini":
            if self.tr is not None:
                self.tr.reset()
            self._prev_fires = 0
            self._mini_band = None
            self.phase = "idle"
            self.bus.log("vision", "мини-игра кончилась — ищу поплавок заново", "dim")
        if mode != prev:
            self.bus.log("vision", "фокус: %s -> %s (%s)" % (prev, mode, self.focus.why), "ok")
        self.mode, self.fps_now = mode, fps
        return reg or wide

'''
    rep("    def _overlap(self, sx, sy):", REGION + "    def _overlap(self, sx, sy):", "new _region")
    rep("                    self.reg_now = reg",
        "                    self.reg_now = reg\n"
        "                    if self.mode == \"mini\":\n"
        "                        b = verify.band(np.asarray(im.convert(\"RGB\")),\n"
        "                                        **self.cfg.get(\"act\", {}).get(\"verify\", {}))\n"
        "                        self._mini_band = (reg[\"left\"] + b[\"x0\"], reg[\"top\"] + b[\"y0\"],\n"
        "                                           reg[\"left\"] + b[\"x1\"], reg[\"top\"] + b[\"y1\"]) \\\n"
        "                            if b[\"found\"] else None", "mini band")
    rep("r = engine.analyze(im, self.cfg)",
        "r = None if self.mode == \"mini\" else engine.analyze(im, self.cfg)", "skip analyze in mini")
    rep("                if r is not None:\n                    r.pop(\"arr\", None)",
        "                if r is not None:\n                    r.pop(\"arr\", None)\n"
        "                self._r_now = r", "remember r")
    rep("st = self.tr.feed(t_ms, r)",
        "st = \"mini\" if self.mode == \"mini\" else self.tr.feed(t_ms, r)", "feed skip")
    rep("                self.session.add(t_ms, st, r)",
        "                if self.mode != \"mini\":\n                    self.session.add(t_ms, st, r)", "session skip")
    rep('period = 1.0 / max(1, int(self.cfg["screen"]["fps"]))',
        'period = 1.0 / max(1, int(getattr(self, "fps_now", 0) or self.cfg["screen"]["fps"]))', "dynamic fps")
    rep("            self.phase = \"minigame\"",
        "            self.phase = \"minigame\"\n"
        "            vr = self._verify_reg\n"
        "            self._mini_band = (vr[\"left\"] + b[\"x0\"], vr[\"top\"] + b[\"y0\"],\n"
        "                               vr[\"left\"] + b[\"x1\"], vr[\"top\"] + b[\"y1\"])", "verify band")
    assert "OLIVER-FOCUS-LIVE v1" in src
    open(p, "w", encoding="utf-8").write(src)
    print(p, ": пропатчен")

from app import config
cfg = config.load()
cfg.setdefault("focus", {}).update({"fps_scan": 8, "fps_track": 30, "fps_mini": 30,
    "track_size": 96, "lost_ms": 500, "mini_gone_ms": 700, "mini_pad": 20})
cfg.setdefault("trigger", {})["need_ms"] = 140
config.save(cfg)
print("config.json: focus + need_ms=140 записаны")
