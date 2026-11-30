"""OLIVER-PATCH v09: боевой путь с ограничителями.
Mouse читает флаги вживую; release_all всегда реальный (защита).
Loop: реальный клик по воротам + фаза + стоимость VERIFY.
Main: паника подключена, тумблер ДЕЙСТВОВАТЬ включает ввод, лимит → авто-СТОП.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def edit(path, mark, pairs):
    src = open(path, encoding="utf-8").read()
    if mark in src:
        print(path, ": уже пропатчен — пропускаю")
        return
    for old, new in pairs:
        assert src.count(old) == 1, path + ": якорь не найден ровно один раз: " + old[:60]
        src = src.replace(old, new, 1)
    assert mark in src
    open(path, "w", encoding="utf-8").write(src)
    print(path, ": пропатчен")


edit("app/config.py", '"panic_key": "shift+F4"', [
    ('"panic_key": "Pause",', '"panic_key": "shift+F4",'),
])

edit("act/mouse.py", "OLIVER-MOUSE v1.1", [
    ("OLIVER-MOUSE v1 —", "OLIVER-MOUSE v1.1 —"),
    ('    def __init__(self, cfg, bus=None):\n        a = cfg.get("act", {})\n',
     '    def __init__(self, cfg, bus=None):\n        self.cfg = cfg\n        a = cfg.get("act", {})\n'),
    ("    def strike(self, sx, sy):\n        p = self.plan(sx, sy)\n",
     '    def strike(self, sx, sy):\n'
     '        a = self.cfg.get("act", {})\n'
     '        self.dry = bool(a.get("dry_run", True))\n'
     '        self.enabled = bool(a.get("enabled", False))\n'
     '        p = self.plan(sx, sy)\n'),
    ('    def release_all(self):\n'
     '        if self.dry:\n'
     '            self._log("СУХОЙ release_all: отпускать нечего", "dim")\n'
     '            return\n'
     '        from Xlib import X\n',
     '    def release_all(self):\n'
     '        """Всегда реальное отпускание: защитное действие, не клик."""\n'
     '        from Xlib import X\n'),
])

DRY_OLD = '''        if a.get("dry_run", True):
            if self.dry_strikes < int(a.get("limit", 3)):
                self.m.strike(sx, sy)
                self.dry_strikes += 1
                self.bus.log("act", "СУХОЙ ПРОГОН: план подсечки %d/%d, цель (%d,%d)"
                    % (self.dry_strikes, int(a.get("limit", 3)), sx, sy), "ok")
            else:
                self.bus.log("act", "лимит сухих подсечек исчерпан", "dim")
'''
DRY_NEW = '''        lim = int(a.get("limit", 3))
        armed = bool(a.get("enabled")) and not a.get("dry_run", True) and ok
        if armed:
            if self.real_strikes < lim:
                self.m.strike(sx, sy)
                self.real_strikes += 1
                self.phase = "struck"
                self.bus.log("act", "ПОДСЕЧКА %d/%d: клик (%d,%d)"
                    % (self.real_strikes, lim, sx, sy), "warn")
            else:
                self.bus.log("act", "лимит подсечек %d исчерпан" % lim, "warn")
        elif a.get("dry_run", True):
            if self.dry_strikes < lim:
                self.m.strike(sx, sy)
                self.dry_strikes += 1
                self.bus.log("act", "СУХОЙ ПРОГОН: план подсечки %d/%d, цель (%d,%d)"
                    % (self.dry_strikes, lim, sx, sy), "ok")
            else:
                self.bus.log("act", "лимит сухих подсечек исчерпан", "dim")
        else:
            self.bus.log("act", "клик запрещён воротами", "warn")
'''
VER_OLD = '''        self._verify_next = t_ms + float(self.cfg.get("act", {}).get("verify_every_ms", 150))
        try:
            im = cap.grab(self._verify_reg)
            b = verify.band(np.asarray(im.convert("RGB")),
                            **self.cfg.get("act", {}).get("verify", {}))
        except Exception as e:
            self.bus.log("verify", "ошибка: %s" % e, "err")
            return
        if b["found"]:
            self.bus.log("verify", "МИНИ-ИГРА подтверждена через %.0f мс (полоса %dx%d)"
                % (t_ms - self._verify_from, b["w"], b["h"]), "ok")
            self.verify_events.append((t_ms, "mini", b["w"], b["h"]))
            self._verify_from = 0.0
'''
VER_NEW = '''        self._verify_next = t_ms + float(self.cfg.get("act", {}).get("verify_every_ms", 150))
        v0 = time.perf_counter()
        try:
            im = cap.grab(self._verify_reg)
            b = verify.band(np.asarray(im.convert("RGB")),
                            **self.cfg.get("act", {}).get("verify", {}))
        except Exception as e:
            self.bus.log("verify", "ошибка: %s" % e, "err")
            return
        self.verify_ms = (time.perf_counter() - v0) * 1000.0
        if b["found"]:
            self.bus.log("verify", "МИНИ-ИГРА через %.0f мс · полоса %dx%d @%d,%d · проверка %.1f мс"
                % (t_ms - self._verify_from, b["w"], b["h"],
                   self._verify_reg["left"] + b["x0"],
                   self._verify_reg["top"] + b["y0"], self.verify_ms), "ok")
            self.verify_events.append((t_ms, "mini", b["w"], b["h"]))
            self._verify_from = 0.0
            self.phase = "minigame"
'''
edit("app/loop.py", "OLIVER-LOOP v3.2", [
    ("OLIVER-LOOP v3.1:", "OLIVER-LOOP v3.2:"),
    ("        self.win_rects = []\n",
     '        self.win_rects = []\n        self.verify_ms = 0.0\n'
     '        self.real_strikes = 0\n        self.phase = "idle"\n'),
    ("        self.dry_strikes = 0\n        self.gate_last = None\n        self.verify_events.clear()\n",
     "        self.dry_strikes = 0\n        self.gate_last = None\n        self.verify_events.clear()\n"
     '        self.real_strikes = 0\n        self.phase = "idle"\n'),
    (DRY_OLD, DRY_NEW),
    (VER_OLD, VER_NEW),
    ('            self.bus.log("vision", "поток остановлен: %d кадров, сухих подсечек %d"\n'
     '                % (self.frames, self.dry_strikes), "dim")',
     '            self.bus.log("vision", "поток остановлен: %d кадров, сухих %d, реальных %d"\n'
     '                % (self.frames, self.dry_strikes, self.real_strikes), "dim")'),
])

MODES = '''    def _disarm(self, why=""):
        a = self.cfg.setdefault("act", {})
        a["enabled"] = False
        a["dry_run"] = True
        self.ctx.permit = "wait"
        self.save_soon()
        try:
            self.b_wait.configure(style="On.TButton")
            self.b_act.configure(style="TButton")
        except tk.TclError:
            pass
        self.ctx.log("bot", "ЖДАТЬ: реальные клики запрещены%s"
                     % (" — " + why if why else ""), "dim")

    def _panic_hit(self):
        self._panic_flag = True

    def panic_stop(self):
        self._panic_flag = False
        self.ctx.log("bot", "ПАНИКА %s: мгновенный СТОП" % self.panic.key, "err")
        self._disarm("паника")
        try:
            if self.loop.m is not None:
                self.loop.m.release_all()
        except Exception as e:
            self.ctx.log("act", "release_all: %s" % e, "err")
        if self.loop.active:
            self.stop()

    def on_wait(self):
        self._disarm()

    def on_act(self):
        a = self.cfg.setdefault("act", {})
        if not self.panic.ready or self.panic.error:
            self.ctx.log("bot", "ДЕЙСТВОВАТЬ отклонён: паника не работает (%s)"
                         % (self.panic.error or "клавиша не захвачена"), "err")
            return
        if not self.loop.active:
            self.ctx.log("bot", "ДЕЙСТВОВАТЬ: сначала нажми СТАРТ", "warn")
            return
        a["enabled"] = True
        a["dry_run"] = False
        self.ctx.permit = "act"
        self.save_soon()
        self.b_wait.configure(style="TButton")
        self.b_act.configure(style="Stop.TButton")
        self.ctx.log("bot", "ДЕЙСТВОВАТЬ: РЕАЛЬНЫЕ КЛИКИ ВКЛЮЧЕНЫ · лимит %s · паника %s"
                     % (a.get("limit", 3), self.panic.key), "err")

'''
edit("ui/main_window.py", "OLIVER-MAIN v3", [
    ("OLIVER-MAIN v2:", "OLIVER-MAIN v3:"),
    ("from app.loop import Loop\n", "from app.loop import Loop\nfrom act.panic import Panic\n"),
    ("        self.loop = Loop(ctx.cfg, ctx.bus)\n",
     "        self.loop = Loop(ctx.cfg, ctx.bus)\n"
     "        self._panic_flag = False\n"
     '        self.panic = Panic(self.cfg.get("act", {}).get("panic_key", "shift+F4"),\n'
     "                           on_panic=self._panic_hit)\n"
     "        self.panic.start()\n"),
    ('        ttk.Button(pr, text="●  ЖДАТЬ", style="On.TButton",\n'
     '                   command=self.on_wait).pack(side="left", expand=True, fill="x", padx=(0, 2))\n'
     '        ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ",\n'
     '                   command=self.on_act).pack(side="left", expand=True, fill="x", padx=(2, 0))\n',
     '        self.b_wait = ttk.Button(pr, text="●  ЖДАТЬ", style="On.TButton",\n'
     '                                 command=self.on_wait)\n'
     '        self.b_wait.pack(side="left", expand=True, fill="x", padx=(0, 2))\n'
     '        self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ", command=self.on_act)\n'
     '        self.b_act.pack(side="left", expand=True, fill="x", padx=(2, 0))\n'),
    ('text="v0.7 — сухой движок: решения есть, кликов нет (dry_run)."',
     'text="v0.8 — ЖДАТЬ: кликов нет · ДЕЙСТВОВАТЬ: реальный клик, лимит 3, паника."'),
    ('    def on_wait(self):\n'
     '        self.ctx.log("bot", "режим ЖДАТЬ — единственный в v0.1", "dim")\n'
     '\n'
     '    def on_act(self):\n'
     '        self.ctx.log("bot", "ДЕЙСТВОВАТЬ пока запрещён: сухая сверка в игре, затем реальный клик", "warn")\n',
     MODES),
    ("    def stop(self):\n        self.loop.stop()\n",
     "    def stop(self):\n        self.loop.stop()\n"
     '        if self.ctx.permit == "act":\n'
     '            self._disarm("остановлено")\n'),
    ("        lp = self.loop\n        if lp.error:\n",
     "        if self._panic_flag:\n"
     "            self.panic_stop()\n"
     "        lp = self.loop\n"
     '        if (self.ctx.permit == "act"\n'
     '                and lp.real_strikes >= int(self.cfg.get("act", {}).get("limit", 3))):\n'
     '            self.ctx.log("bot", "ЛИМИТ подсечек исчерпан — авто-СТОП", "err")\n'
     '            self._disarm("лимит")\n'
     "            self.stop()\n"
     "        if lp.error:\n"),
    ("    def quit_app(self):\n        if self._aim_job:\n"
     "            self.after_cancel(self._aim_job)\n        self.loop.stop()\n",
     "    def quit_app(self):\n        if self._aim_job:\n"
     "            self.after_cancel(self._aim_job)\n"
     "        try:\n            self.panic.stop()\n"
     "        except Exception:\n            pass\n        self.loop.stop()\n"),
])

edit("ui/logs_window.py", "OLIVER-LOGS v3.1", [
    ("OLIVER-LOGS v3:", "OLIVER-LOGS v3.1:"),
    ('            live["dry_strikes"] = getattr(lp, "dry_strikes", 0)\n',
     '            live["dry_strikes"] = getattr(lp, "dry_strikes", 0)\n'
     '            live["real_strikes"] = getattr(lp, "real_strikes", 0)\n'
     '            live["phase"] = getattr(lp, "phase", "idle")\n'
     '            live["verify_ms"] = round(getattr(lp, "verify_ms", 0.0), 1)\n'),
])

edit("app/report.py", "OLIVER-REPORT v1.1", [
    ("OLIVER-REPORT v1 —", "OLIVER-REPORT v1.1 —"),
    ('sec("13. ХВОСТ ЖУРНАЛА logs/last.log (200 строк)")',
     'sec("13. ХВОСТ ЖУРНАЛА logs/journal.log (200 строк)")'),
    ('L.append(_tail(os.path.join(ROOT, "logs", "last.log"), 200))',
     'L.append(_tail(os.path.join(ROOT, "logs", "journal.log"), 200))'),
    ('        L.append("  сухих подсечек: %s" % live.get("dry_strikes"))',
     '        L.append("  сухих подсечек: %s · РЕАЛЬНЫХ: %s · фаза: %s"\n'
     '                 % (live.get("dry_strikes"), live.get("real_strikes"), live.get("phase")))\n'
     '        L.append("  стоимость проверки VERIFY: %s мс" % live.get("verify_ms"))'),
])

from app import config
cfg = config.load()
cfg.setdefault("act", {})["panic_key"] = "shift+F4"
cfg["act"]["enabled"] = False
cfg["act"]["dry_run"] = True
config.save(cfg)
print("config.json: паника =", cfg["act"]["panic_key"], "| клики запрещены")
