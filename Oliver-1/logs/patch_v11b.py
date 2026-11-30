"""OLIVER-PATCH v11b: поиск по лучу, отрисовка коридора, F1/F2, без авто-стопов."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def edit(path, mark, pairs):
    src = open(path, encoding="utf-8").read()
    if mark in src:
        print(path, ": уже — пропускаю")
        return
    for old, new in pairs:
        assert src.count(old) == 1, path + ": якорь не найден: " + old[:60]
        src = src.replace(old, new, 1)
    assert mark in src
    open(path, "w", encoding="utf-8").write(src)
    print(path, ": пропатчен")


OLD_LOOP = '''                w0 = time.perf_counter()
                try:
                    reg = cap.region(self.cfg)
                    im = cap.grab(reg)
                except Exception as e:
                    self.error = "захват сорвался: %s" % e
                    break
                w1 = time.perf_counter()
                try:
                    r = engine.analyze(im, self.cfg)
                except Exception as e:
                    r = None
                    self.bus.log("vision", "детектор: %s" % e, "err")
                w2 = time.perf_counter()
                if r is not None:
                    r.pop("arr", None)
                t_ms = (time.monotonic() - t0) * 1000.0
                ptr = xr.pointer()
                if ptr:
                    if self.bot_moving:
                        self._last_ptr = ptr
                    else:
                        if self._last_ptr is None or abs(ptr[0]-self._last_ptr[0])+abs(ptr[1]-self._last_ptr[1]) > 2:
                            self._last_move_ms = t_ms
                        self._last_ptr = ptr
'''
NEW_LOOP = '''                w0 = time.perf_counter()
                t_ms = (time.monotonic() - t0) * 1000.0
                ptr = xr.pointer()
                if ptr:
                    if self.bot_moving:
                        self._last_ptr = ptr
                    else:
                        if self._last_ptr is None or abs(ptr[0]-self._last_ptr[0])+abs(ptr[1]-self._last_ptr[1]) > 2:
                            self._last_move_ms = t_ms
                        self._last_ptr = ptr
                try:
                    reg = self._region(cap)
                    im = cap.grab(reg)
                except Exception as e:
                    self.error = "захват сорвался: %s" % e
                    break
                w1 = time.perf_counter()
                try:
                    r = engine.analyze(im, self.cfg)
                except Exception as e:
                    r = None
                    self.bus.log("vision", "детектор: %s" % e, "err")
                w2 = time.perf_counter()
                if r is not None:
                    r.pop("arr", None)
                g = self.geom
                if r is not None and g:
                    ok = ray.inside(reg["left"] + r["cx"], reg["top"] + r["by"],
                                    g["cx"], g["cy"], g["ux"], g["uy"],
                                    g["d0"], g["d1"], g["width"])
                    self._outside = not ok
                    if not ok:
                        self.outside += 1
                        r = None
                else:
                    self._outside = False
'''
REGION = '''    def _region(self, cap):
        """Коридор вдоль луча; если луч не построился — прежняя область."""
        mon = [int(self.mon["width"]), int(self.mon["height"])]
        now = time.monotonic()
        if self.cfg.get("ray", {}).get("center") == "window" and now - self._win_at > 2.0:
            self._win_at = now
            try:
                ws = winfind.find(self.cfg.get("act", {}).get("focus_match", "albion"))
                self._win = ws[0] if ws else None
            except Exception:
                self._win = None
        g = ray.solve(self.cfg, mon, self._last_ptr, self._win)
        self.geom = g
        return g["reg"] if g else cap.region(self.cfg)

'''
edit("app/loop.py", "OLIVER-LOOP v4", [
    ("OLIVER-LOOP v3.3:", "OLIVER-LOOP v4:"),
    ("from act import gates, mouse, verify, winfind, xstate\n",
     "from act import gates, mouse, verify, winfind, xstate\nfrom app import ray\n"),
    ("        self.dt_fast = 0\n\n    @property",
     "        self.dt_fast = 0\n        self.geom = None\n        self.outside = 0\n"
     "        self._outside = False\n        self._win = None\n        self._win_at = 0.0\n\n    @property"),
    ("        self.dt_fast = 0\n        self._verify_from = 0.0\n",
     "        self.dt_fast = 0\n        self.geom = None\n        self.outside = 0\n"
     "        self._outside = False\n        self._verify_from = 0.0\n"),
    ("    def _region_placeholder", "    def _region_placeholder"),
    ("    def _overlap(self, sx, sy):", REGION + "    def _overlap(self, sx, sy):"),
    (OLD_LOOP, NEW_LOOP),
    ('                "ПОТЕРЯ ЯКОРЯ: красного нет" if st == "lost" else "мелкий якорь: n < min_n",',
     '                ("ВНЕ КОРИДОРА: чужой поплавок или UI" if self._outside\n'
     '                 else "ПОТЕРЯ ЯКОРЯ: красного нет") if st == "lost" else "мелкий якорь: n < min_n",'),
])

edit("ui/preview.py", "OLIVER-PREVIEW v2", [
    ("OLIVER-PREVIEW v1:", "OLIVER-PREVIEW v2:"),
    ('        z = max(1, int(self.cfg["preview"].get("zoom", 2)))\n        w, h = im.size\n',
     '        w, h = im.size\n'
     '        z = max(1, min(int(self.cfg["preview"].get("zoom", 2)), max(1, 620 // max(w, h))))\n'),
    ('        c.create_image(0, 0, image=self._img, anchor="nw")\n',
     '        c.create_image(0, 0, image=self._img, anchor="nw")\n'
     '        g = getattr(loop, "geom", None)\n'
     '        if g and self.cfg["preview"].get("show_ray", True):\n'
     '            ox, oy = g["reg"]["left"], g["reg"]["top"]\n'
     '            rc = self.cfg["preview"].get("ray_color", "#d9b26a")\n'
     '            zc = self.cfg["preview"].get("zone_color", "#8fc9a9")\n'
     '            pts = []\n'
     '            for x, y in g["pts"]:\n'
     '                pts.extend([(x - ox) * z, (y - oy) * z])\n'
     '            c.create_polygon(*pts, outline=zc, fill="", width=2)\n'
     '            c.create_line((g["cx"] - ox) * z, (g["cy"] - oy) * z,\n'
     '                          (g["px"] - ox) * z, (g["py"] - oy) * z,\n'
     '                          fill=rc, width=1, dash=(5, 3))\n'
     '            c.create_oval((g["px"] - ox) * z - 4, (g["py"] - oy) * z - 4,\n'
     '                          (g["px"] - ox) * z + 4, (g["py"] - oy) * z + 4,\n'
     '                          outline=rc, width=2)\n'),
])

edit("ui/settings_window.py", "OLIVER-SETTINGS v4", [
    ("OLIVER-SETTINGS v3:", "OLIVER-SETTINGS v4:"),
    ("from ui.tabs_bot import act, capture, params",
     "from ui.tabs_bot import act, capture, params, ray"),
    ("TABS = (params, capture, act, appearance)",
     "TABS = (params, capture, ray, act, appearance)"),
])

HK = '''    def _hk_hit(self, name):
        if name == "run":
            self._hk_run = True
        elif name == "mode":
            self._hk_mode = True

    def toggle_mode(self):
        if self.ctx.permit == "act":
            self.on_wait()
        else:
            self.on_act()

'''
edit("ui/main_window.py", "OLIVER-MAIN v4", [
    ("OLIVER-MAIN v3.1:", "OLIVER-MAIN v4:"),
    ("from act.panic import Panic\n", "from act.panic import Panic\nfrom act.hotkeys import Hotkeys\n"),
    ("        self.panic.start()\n",
     "        self.panic.start()\n"
     "        self._hk_run = self._hk_mode = False\n"
     "        self._hk_logged = False\n"
     '        hk = self.cfg.get("hotkeys", {})\n'
     '        self.hotkeys = Hotkeys({"run": hk.get("run", "F1"),\n'
     '                                "mode": hk.get("mode", "F2")}, on_key=self._hk_hit)\n'
     "        self.hotkeys.start()\n"),
    ('text="▶  СТАРТ", style="Go.TButton", command=self.toggle',
     'text="▶  СТАРТ  (F1)", style="Go.TButton", command=self.toggle'),
    ('self.b_run.configure(text="■  СТОП", style="Stop.TButton")',
     'self.b_run.configure(text="■  СТОП  (F1)", style="Stop.TButton")'),
    ('self.b_run.configure(text="▶  СТАРТ", style="Go.TButton")',
     'self.b_run.configure(text="▶  СТАРТ  (F1)", style="Go.TButton")'),
    ('self.b_wait = ttk.Button(pr, text="●  ЖДАТЬ", style="On.TButton",',
     'self.b_wait = ttk.Button(pr, text="●  ЖДАТЬ (F2)", style="On.TButton",'),
    ('self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ", command=self.on_act)',
     'self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ (F2)", command=self.on_act)'),
    ("    def _panic_hit(self):", HK + "    def _panic_hit(self):"),
    ("    def stop(self):\n        self.loop.stop()\n"
     '        if self.ctx.permit == "act":\n'
     '            self._disarm("остановлено")\n',
     "    def stop(self):\n        self.loop.stop()\n"),
    ('        if (self.ctx.permit == "act"\n'
     '                and lp.real_strikes >= int(self.cfg.get("act", {}).get("limit", 3))):\n'
     '            self.ctx.log("bot", "ЛИМИТ подсечек исчерпан — авто-СТОП", "err")\n'
     '            self._disarm("лимит")\n'
     "            self.stop()\n", ""),
    ("        if self._panic_flag:\n            self.panic_stop()\n",
     "        if self._panic_flag:\n            self.panic_stop()\n"
     "        if self._hk_run:\n            self._hk_run = False\n            self.toggle()\n"
     "        if self._hk_mode:\n            self._hk_mode = False\n            self.toggle_mode()\n"
     "        if not self._hk_logged and (self.hotkeys.backend or self.hotkeys.error):\n"
     "            self._hk_logged = True\n"
     "            if self.hotkeys.backend:\n"
     '                self.ctx.log("ui", "хоткеи (%s): %s" % (self.hotkeys.backend,\n'
     '                    ", ".join("%s=%s" % (k, v) for k, v in self.hotkeys.bound.items())), "ok")\n'
     "            else:\n"
     '                self.ctx.log("ui", "хоткеи не встали: %s" % self.hotkeys.error, "err")\n'),
    ('        except tk.TclError:\n            pass\n\n    def _hk_hit(self, name):',
     '            self.ctx.permit = "act" if armed else "wait"\n'
     '            self.b_wait.configure(style="TButton" if armed else "On.TButton")\n'
     '            self.b_act.configure(style="Stop.TButton" if armed else "TButton")\n'
     '        except tk.TclError:\n            pass\n\n    def _hk_hit(self, name):'),
    ("        try:\n            self.panic.stop()\n        except Exception:\n            pass\n",
     "        try:\n            self.panic.stop()\n        except Exception:\n            pass\n"
     "        try:\n            self.hotkeys.stop()\n        except Exception:\n            pass\n"),
])
print("патч завершён")
