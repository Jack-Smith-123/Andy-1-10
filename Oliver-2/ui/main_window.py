"""OLIVER-MAIN v6 NEUTRAL-UI: F1 старт/стоп, F2 ждать/действовать, F3 рыбалка, паника shift+F4.
Спокойная серая полоса = боевой режим. limit 0 = без лимита. СТОП не сбрасывает режим.
"""
import time
import sys  # ADD-SYS-IMPORT
import tkinter as tk
import subprocess
import signal
from tkinter import ttk
from app.loop import Loop
from act.panic import Panic
from act.hotkeys import Hotkeys
from ui import themes
from ui.logs_window import Logs
from ui.preview import Preview
from ui.settings_window import Settings
from ui.tokens import P
from app import winplace  # WIN-PLACE v1
CBKW = lambda: dict(bg=P.get("bg", "#14181d"), fg=P.get("ink", "#e8e8e8"), selectcolor=P.get("surf", "#1b2027"), activebackground=P.get("bg", "#14181d"), activeforeground=P.get("accent", "#8fc9a9"), highlightthickness=0, bd=0)  # UI-COLORS v7

STATE_COLOR = {"calm": "sage", "bite": "clay", "lost": "sand", "noise": "muted",
               "mini": "accent", "aim": "deep", "cast": "clay"}
STATE_RU = {"calm": "покой", "bite": "под водой", "lost": "ПОТЕРЯ ЯКОРЯ",
            "noise": "мелкий якорь", "mini": "МИНИ-ИГРА",
            "aim": "ждём заброс", "cast": "ЗАБРОС"}


class App(tk.Tk):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx; self.cfg = ctx.cfg
        self.loop = Loop(ctx.cfg, ctx.bus)
        self._panic_flag = False
        self.panic = Panic(self.cfg.get("act", {}).get("panic_key", "shift+F4"),
                           on_panic=self._panic_hit)
        self.panic.start()
        self._hk_run = self._hk_mode = self._hk_panic = False
        self._hk_auto = False  # HK-AUTO v4
        self._hk_logged = False
        hk = self.cfg.get("hotkeys", {})
        self.hotkeys = Hotkeys({"run": hk.get("run", "F1"), "mode": hk.get("mode", "F2"),
                                "panic": hk.get("panic", "shift+F4"),
                                "auto": hk.get("auto", "F3")}, on_key=self._hk_hit)  # HK-AUTO v4
        if hk.get("on", True):
            self.hotkeys.start()
        self.logs = self.settings = self.preview = None
        self.backlog = []
        self._save_job = None; self._flash = 0.0; self._fires = 0; self._seen_ev = 0
        self._overlap_sig = None; self._guard_at = 0.0
        self.title("Oliver-2")
        self.geometry(self.cfg["windows"].get("main", "420x580+40+60"))
        self.minsize(360, 520)
        themes.apply(self, self.cfg)
        self.region_var = tk.StringVar(); self.region_update()
        # Notebook для вкладок
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=6, pady=(8, 2))
        
        # Вкладка 1: Основная
        self.tab_main = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_main, text="Основная")
        
        self.b_run = ttk.Button(self.tab_main, text="▶  СТАРТ  (F1)", style="Go.TButton", command=self.toggle)
        self.b_run.pack(fill="x", padx=6, pady=(8, 2))
        pr = ttk.Frame(self.tab_main); pr.pack(fill="x", padx=6, pady=2)
        self.b_wait = ttk.Button(pr, text="●  ЖДАТЬ (F2)", style="On.TButton", command=self.on_wait)
        self.b_wait.pack(side="left", expand=True, fill="x", padx=(0, 2))
        self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ (F2)", command=self.on_act)
        self.b_act.pack(side="left", expand=True, fill="x", padx=(2, 0))
        
        # Кнопка АВТОРЫБАЛКА (запуск cycle_live.py как subprocess)
        self.auto_proc = None
        self.b_auto = ttk.Button(self, text="🎣 АВТОРЫБАЛКА", command=self.toggle_auto)
        self.b_auto.pack(fill="x", padx=6, pady=(8, 2))
        self._auto_job = None
        self._auto_label()  # AUTO-MODE v3
        
        # Вкладка 2: Авторыбалка
        self.tab_auto = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_auto, text="Авторыбалка (цикл)")
        
        ac = self.cfg.setdefault("auto_cycle", {})
        self.auto_cast = tk.BooleanVar(value=bool(ac.get("cast", True)))
        self.auto_strike = tk.BooleanVar(value=bool(ac.get("strike", True)))
        self.auto_mini = tk.BooleanVar(value=bool(ac.get("mini", True)))
        self.auto_joy = tk.BooleanVar(value=bool(ac.get("joy", True)))
        
        ttk.Label(self.tab_auto, text="Элементы цикла (вкл/выкл):", font=("DejaVu Sans", 10, "bold")).pack(anchor="w", padx=8, pady=(8, 4))
        tk.Checkbutton(self.tab_auto, text="Заброс", variable=self.auto_cast, command=self.save_auto_cycle, **CBKW()).pack(anchor="w", padx=16, pady=2)
        tk.Checkbutton(self.tab_auto, text="Подсечка", variable=self.auto_strike, command=self.save_auto_cycle, **CBKW()).pack(anchor="w", padx=16, pady=2)
        tk.Checkbutton(self.tab_auto, text="Мини-игра", variable=self.auto_mini, command=self.save_auto_cycle, **CBKW()).pack(anchor="w", padx=16, pady=2)
        tk.Checkbutton(self.tab_auto, text="Блок (радость)", variable=self.auto_joy, command=self.save_auto_cycle, **CBKW()).pack(anchor="w", padx=16, pady=2)
        
        ttk.Label(self.tab_auto, text="Пауза перед стартом:", font=("DejaVu Sans", 10, "bold")).pack(anchor="w", padx=8, pady=(10, 2))  # DELAY-UI v7
        dr = ttk.Frame(self.tab_auto); dr.pack(fill="x", padx=16, pady=2)
        self.auto_delay_on = tk.BooleanVar(value=bool(ac.get("delay_on", True)))
        self.auto_delay_s = tk.StringVar(value=str(int(ac.get("delay_s", 5))))
        tk.Checkbutton(dr, text="делать паузу", variable=self.auto_delay_on, command=self.save_auto_delay, **CBKW()).pack(side="left")
        ttk.Entry(dr, textvariable=self.auto_delay_s, width=4).pack(side="left", padx=(10, 4))
        ttk.Label(dr, text="сек (0 = сразу)").pack(side="left")
        self.auto_delay_s.trace_add("write", lambda *a: self.save_auto_delay())
        ttk.Label(self.tab_auto, text="💡 Совет: отключите 'Заброс', чтобы искать рыбу вручную, но пусть бот сам играет в мини.", wraplength=320, justify="left").pack(anchor="w", padx=8, pady=(12, 8))
        self.mode_lab = tk.Label(self, text="", anchor="w")
        # строка режима скрыта  # UI-TIDY v8
        ttk.Label(self, style="Dim.TLabel", justify="left",
                  text="F1 старт/стоп · F2 ждать/действовать · F3 рыбалка · паника shift+F4").pack(  # NEUTRAL-UI v6
            anchor="w", padx=8, pady=(0, 4))
        wr = ttk.Frame(self); wr.pack(fill="x", padx=6, pady=2)
        ttk.Button(wr, text="ПРЕВЬЮ", command=self.open_preview).pack(side="left", expand=True, fill="x", padx=1)
        ttk.Button(wr, text="НАСТРОЙКИ", command=self.open_settings).pack(side="left", expand=True, fill="x", padx=1)
        ttk.Button(wr, text="ДАННЫЕ", command=self.open_logs).pack(side="left", expand=True, fill="x", padx=1)
        self.top_var = tk.BooleanVar(value=bool(self.cfg["app"].get("topmost", False)))
        tk.Checkbutton(self, text="поверх всех окон", variable=self.top_var, command=self.on_top, **CBKW()).pack(anchor="w", padx=8)  # UI-TIDY v8
        self.attributes("-topmost", self.top_var.get())
        self.strip = tk.Canvas(self, height=16, highlightthickness=0, bd=0)
        self.strip.pack(fill="x", padx=6, pady=(4, 0))
        self.st1 = tk.Label(self, text="остановлено", anchor="w"); self.st1.pack(fill="x", padx=8, pady=(4, 0))
        self.st2 = tk.Label(self, text="", anchor="w"); self.st2.pack(fill="x", padx=8, pady=(2, 8))
        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        self._paint_mode()
        self._place_all()  # WIN-PLACE v1
        self.after(120, self.tick)

    def region_update(self):
        s = self.cfg["screen"]
        reg = getattr(self.loop, "reg_now", None)
        mode = getattr(self.loop, "mode", "scan")
        if reg:
            self.region_var.set("%d,%d  %d×%d  %s  [%s]"
                                % (reg["left"], reg["top"], reg["width"], reg["height"],
                                   mode, s.get("source", "window")))
        else:
            self.region_var.set("%d,%d  %d×%d  [%s]"
                                % (int(s["x"]), int(s["y"]), int(s["w"]), int(s["h"]),
                                   s.get("source", "window")))

    def save_soon(self):
        if self._save_job:
            self.after_cancel(self._save_job)
        self._save_job = self.after(400, self._save_now)

    def _save_now(self):
        self._save_job = None; self.ctx.save()

    def on_top(self):
        v = bool(self.top_var.get())
        self.cfg["app"]["topmost"] = v
        self.attributes("-topmost", v); self.save_soon()

    def _paint_mode(self):
        a = self.cfg.get("act", {})
        armed = bool(a.get("enabled")) and not a.get("dry_run", True)
        lim = int(a.get("limit", 0))
        try:
            self.mode_lab.configure(
                text=("БОЕВОЙ РЕЖИМ · кликов %d%s · паника shift+F4"
                      % (self.loop.real_strikes, "" if lim <= 0 else "/%d" % lim))
                if armed else "РЕЖИМ ЖДАТЬ · кликов нет · нажми F2",
                fg=P.get("ink", "#e8e8e8") if armed else P["muted"],  # NEUTRAL-UI v6
                bg=P.get("steel", "#3f4a57") if armed else P["bg"],  # NEUTRAL-UI v6
                font=("DejaVu Sans Mono", max(8, int(self.cfg["app"]["font"]) - 1)))
            self.b_wait.configure(style="Mute.TButton" if armed else "On.TButton")
            self.b_act.configure(style="Go.TButton" if armed else "Mute.TButton")
        except tk.TclError:
            pass

    def _disarm(self, why=""):
        a = self.cfg.setdefault("act", {})
        a["enabled"] = False; a["dry_run"] = True
        self.ctx.permit = "wait"; self.save_soon()
        self.ctx.log("bot", "ЖДАТЬ: реальные клики запрещены%s"
                     % (" — " + why if why else ""), "dim")
        self._paint_mode()

    def _panic_hit(self):
        self._panic_flag = True

    def panic_stop(self):
        if getattr(self, "auto_proc", None) is not None:  # AUTO-RUN v2
            self._auto_stop()
        self._panic_flag = False
        self.ctx.log("bot", "ПАНИКА: мгновенный СТОП", "err")
        self._disarm("паника")
        try:
            if self.loop.m is not None:
                self.loop.m.release_all()
        except Exception as e:
            self.ctx.log("act", "release_all: %s" % e, "err")
        if self.loop.active:
            self.stop()

    def on_wait(self):
        if self.auto_proc is not None or getattr(self, "_auto_job", None) is not None:  # AUTO-MODE v3
            self._auto_stop()
            self.ctx.log("bot", "АВТОРЫБАЛКА остановлена: режим ЖДАТЬ", "ok")
        self._disarm()

    def on_act(self):
        a = self.cfg.setdefault("act", {})
        if not self.panic.ready or self.panic.error:
            self.ctx.log("bot", "ДЕЙСТВОВАТЬ отклонён: паника не работает (%s)"
                         % (self.panic.error or "клавиша не захвачена"), "err")
            return
        a["enabled"] = True; a["dry_run"] = False
        self.ctx.permit = "act"; self.save_soon()
        self.ctx.log("bot", "ДЕЙСТВОВАТЬ: РЕАЛЬНЫЕ КЛИКИ ВКЛЮЧЕНЫ · лимит %s · паника shift+F4"
                     % a.get("limit", 0), "err")
        self._paint_mode()

    def _hk_hit(self, name):
        if name == "run":
            self._hk_run = True
        elif name == "mode":
            self._hk_mode = True
        elif name == "panic":
            self._hk_panic = True
        elif name == "auto":
            self._hk_auto = True  # HK-AUTO v4

    def toggle_mode(self):
        if self.ctx.permit == "act":
            self.on_wait()
        else:
            self.on_act()

    def toggle(self):
        if bool(self.cfg.get("auto_cycle", {}).get("enabled", False)):  # AUTO-MODE v3
            if self.auto_proc is not None or getattr(self, "_auto_job", None) is not None:
                self._auto_stop()
            else:  # HK-AUTO v4: F1 работает всегда, F2 решает dry/wet
                self._auto_begin()
            return
        if self.loop.active:
            self.stop(); return
        self._fires = 0; self._seen_ev = 0
        self.loop.start()
        self.b_run.configure(text="■  СТОП  (F1)", style="Go.TButton")
        self.ctx.log("bot", "СТАРТ: режим %s"
                     % ("БОЕВОЙ — будут клики" if self.ctx.permit == "act"
                        else "ЖДАТЬ — ни одного клика"), "ok")
        self.check_overlap(force=True)

    def stop(self):
        self._auto_stop()  # AUTO-MODE v3
        self.loop.stop()
        self.b_run.configure(text="▶  СТАРТ  (F1)", style="Mute.TButton")
        self.st1.configure(text="остановлено", fg=P["muted"])
        self.ctx.log("bot", "СТОП", "dim")

    def publish_rects(self):
        rects = []
        for name, w in (("main", self), ("preview", self.preview),
                        ("logs", self.logs), ("settings", self.settings)):
            if w is None:
                continue
            try:
                if not w.winfo_ismapped():
                    continue
                x0, y0 = w.winfo_rootx(), w.winfo_rooty()
                rects.append((name, x0, y0, x0 + w.winfo_width(), y0 + w.winfo_height()))
            except tk.TclError:
                continue
        self.loop.win_rects = rects

    def check_overlap(self, force=False):
        if not self.cfg["guard"].get("overlap", True):
            return
        tgt = getattr(self.loop, "target", None)
        if not tgt:
            return
        rx0, ry0, rx1, ry1 = tgt[0] - 24, tgt[1] - 24, tgt[0] + 24, tgt[1] + 24
        bad = []
        for name, w in (("главное", self), ("превью", self.preview),
                        ("данные", self.logs), ("настройки", self.settings)):
            if w is None:
                continue
            try:
                if not w.winfo_ismapped():
                    continue
                x0, y0 = w.winfo_rootx(), w.winfo_rooty()
                x1, y1 = x0 + w.winfo_width(), y0 + w.winfo_height()
            except tk.TclError:
                continue
            if x0 < rx1 and x1 > rx0 and y0 < ry1 and y1 > ry0:
                bad.append(name)
        sig = ",".join(bad)
        if bad and (force or sig != self._overlap_sig):
            self.ctx.log("guard", "окно перекрывает цель: %s — отодвинь" % sig, "warn")
        self._overlap_sig = sig if bad else None

    def open_preview(self):
        if self.preview:
            self.preview.lift(); return
        self.preview = Preview(self)
        winplace.place(self.preview, self.cfg, "preview")  # WIN-PLACE v1
        self.save_soon()

    def open_logs(self):
        if self.logs:
            self.logs.lift(); return
        self.logs = Logs(self); self.logs.feed(self.backlog)
        winplace.place(self.logs, self.cfg, "logs")  # WIN-PLACE v1
        self.save_soon()

    def save_auto_cycle(self):
        ac = self.cfg.setdefault("auto_cycle", {})
        ac["cast"] = self.auto_cast.get()
        ac["strike"] = self.auto_strike.get()
        ac["mini"] = self.auto_mini.get()
        ac["joy"] = self.auto_joy.get()
        self.save_soon()

    def _auto_cfg(self):  # AUTO-MODE v3
        return self.cfg.setdefault("auto_cycle", {})

    def _auto_label(self):  # AUTO-MODE v3
        try:
            on = bool(self._auto_cfg().get("enabled", False))
            run = self.auto_proc is not None or getattr(self, "_auto_job", None) is not None
            if not on:
                self.b_auto.configure(text="🎣 АВТОРЫБАЛКА: ВЫКЛ", style="Mute.TButton")
            elif run:
                self.b_auto.configure(text="🎣 АВТОРЫБАЛКА: ВКЛ · ИДЁТ", style="Go.TButton")
            else:
                self.b_auto.configure(text="🎣 АВТОРЫБАЛКА: ВКЛ", style="Go.TButton")
            if on:  # HK-AUTO v4
                self.b_run.configure(text=("■  СТОП  (F1)" if run else "▶  СТАРТ  (F1)"),
                                     style=("Go.TButton" if run else "Mute.TButton"))  # UI-COLORS v7
            elif not self.loop.active:
                self.b_run.configure(text="▶  СТАРТ  (F1)", style="Mute.TButton")
        except Exception:
            pass

    def toggle_auto(self):  # AUTO-MODE v3 — только режим
        ac = self._auto_cfg()
        ac["enabled"] = not bool(ac.get("enabled", False))
        self.save_soon()
        if ac["enabled"]:
            self.ctx.log("bot", "АВТОРЫБАЛКА: режим ВКЛ — выбери ДЕЙСТВОВАТЬ (F2), потом СТАРТ (F1)", "ok")
        else:
            self._auto_stop()
            self.ctx.log("bot", "АВТОРЫБАЛКА: режим ВЫКЛ", "ok")
        self._auto_label()

    def _place_all(self):  # WIN-PLACE v1
        for w, name in ((self, "main"), (self.preview, "preview"), (self.logs, "logs"), (self.settings, "settings")):
            if w is None:
                continue
            try:
                winplace.place(w, self.cfg, name)
            except Exception:
                pass
        self.save_soon()

    def _auto_begin(self):  # AUTO-DELAY v7
        if self.loop.active:
            self.loop.stop()
            self.ctx.log("bot", "АВТОРЫБАЛКА: GUI-цикл остановлен", "ok")
        ac = self._auto_cfg()
        d = int(ac.get("delay_s", 5)) if bool(ac.get("delay_on", True)) else 0
        self._place_all()  # WIN-PLACE v1
        self._auto_left = max(0, min(60, d))
        self._auto_count()

    def _auto_count(self):  # AUTO-DELAY v7
        n = int(getattr(self, "_auto_left", 0))
        if n <= 0:
            self._auto_job = None
            self._auto_start()
            return
        self.b_auto.configure(text="⏳ %d с: курсор на дом + Alt+Tab" % n, style="Go.TButton")
        self.b_run.configure(text="■  СТОП  (F1)", style="Go.TButton")
        self.ctx.log("bot", "АВТОРЫБАЛКА: старт через %d с" % n, "dim")
        self._auto_left = n - 1
        self._auto_job = self.after(1000, self._auto_count)

    def save_auto_delay(self):  # AUTO-DELAY v7
        ac = self._auto_cfg()
        ac["delay_on"] = bool(self.auto_delay_on.get())
        try:
            v = int(str(self.auto_delay_s.get()).strip() or "0")
        except Exception:
            v = 5
        ac["delay_s"] = max(0, min(60, v))
        self.save_soon()

    def _auto_start(self):  # AUTO-MODE v3
        import os
        self._auto_job = None
        ac = self._auto_cfg()
        if not bool(ac.get("enabled", False)):  # HK-AUTO v4
            self.ctx.log("bot", "АВТОРЫБАЛКА: отменена (режим ВЫКЛ)", "err")
            self._auto_label()
            return
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        script = os.path.join(root, "tools", "cycle_live.py")
        secs = str(int(ac.get("secs", 3600)))
        wet = "--wet" if self.ctx.permit == "act" else "--dry"  # HK-AUTO v4
        cmd = [sys.executable, "-u", script, "--secs", secs, wet, "--human"]
        try:
            self.auto_proc = subprocess.Popen(cmd, cwd=root)
        except Exception as e:
            self.auto_proc = None
            self.ctx.log("bot", "АВТОРЫБАЛКА: ошибка %s: %s" % (type(e).__name__, e), "err")
            self._auto_label()
            return
        self.ctx.log("bot", "АВТОРЫБАЛКА запущена PID %d · лимит %s с" % (self.auto_proc.pid, secs), "ok")
        self._auto_label()
        self.after(2000, self._auto_poll)

    def _auto_poll(self):  # AUTO-MODE v3
        if self.auto_proc is None:
            return
        if self.auto_proc.poll() is not None:
            rc = self.auto_proc.returncode
            self.auto_proc = None
            self.ctx.log("bot", "АВТОРЫБАЛКА завершена (код %s)" % rc, "ok")
            self._auto_label()
            return
        self.after(2000, self._auto_poll)

    def _auto_stop(self):  # AUTO-MODE v3
        if getattr(self, "_auto_job", None) is not None:
            try:
                self.after_cancel(self._auto_job)
            except Exception:
                pass
            self._auto_job = None
        pr = self.auto_proc
        self.auto_proc = None
        if pr is not None:
            try:
                pr.send_signal(signal.SIGINT)
                pr.wait(timeout=5)
                self.ctx.log("bot", "АВТОРЫБАЛКА остановлена", "ok")
            except Exception:
                try:
                    pr.kill()
                except Exception:
                    pass
                self.ctx.log("bot", "АВТОРЫБАЛКА: процесс убит принудительно", "err")
        self._auto_label()

    def open_settings(self):
        if self.settings:
            self.settings.lift(); return
        self.settings = Settings(self)
        winplace.place(self.settings, self.cfg, "settings")  # WIN-PLACE v1
        self.save_soon()

    def paint_strip(self):
        c = self.strip; c.delete("all")
        w = max(c.winfo_width(), 300)
        st = list(self.loop.states)[-300:]
        bw = w / 300.0
        for i, s in enumerate(st):
            c.create_rectangle(i * bw + 1, 2, (i + 1) * bw - 1, 12,
                               fill=P[STATE_COLOR.get(s, "muted")], outline="")

    def status(self):
        lp = self.loop
        st = lp.states[-1] if lp.states else "calm"
        flash = time.monotonic() < self._flash
        tr = lp.tr
        self.st1.configure(
            text="%d кадров  %.1f fps  %s  серия %d/%d  подсечек %d"
                 % (lp.frames, lp.fps, STATE_RU.get(st, st), tr.run if tr else 0,
                    int(self.cfg["trigger"]["need_run"]), self._fires),
            fg=P["clay"] if flash else P["ink"],
            font=("DejaVu Sans Mono", int(self.cfg["app"]["font"]) - 1))
        self.st2.configure(
            text="grab %.1f + анализ %.1f мс · %s · вне коридора %d"
                 % (lp.grab_ms, lp.analyze_ms, self.region_var.get(), lp.outside),
            fg=P["muted"], font=("DejaVu Sans Mono", int(self.cfg["app"]["font"]) - 2))

    def tick(self):
        try:
            self._tick()
        except Exception as e:
            self.ctx.log("app", "СБОЙ цикла UI: %s" % e, "err")
        self.after(60, self.tick)

    def _tick(self):
        recs = self.ctx.bus.drain()
        if recs:
            self.backlog.extend(recs)
            if len(self.backlog) > 2000:
                del self.backlog[:len(self.backlog) - 2000]
            if self.logs:
                self.logs.feed(recs)
        if self._panic_flag or self._hk_panic:
            self._hk_panic = False
            self.panic_stop()
        if self._hk_run:
            self._hk_run = False; self.toggle()
        if self._hk_mode:
            self._hk_mode = False; self.toggle_mode()
        if getattr(self, "_hk_auto", False):
            self._hk_auto = False; self.toggle_auto()  # HK-AUTO v4
        if not self._hk_logged and (self.hotkeys.backend or self.hotkeys.error):
            self._hk_logged = True
            if self.hotkeys.backend:
                self.ctx.log("ui", "хоткеи (%s): %s" % (self.hotkeys.backend,
                    ", ".join("%s=%s" % (k, v) for k, v in self.hotkeys.bound.items())), "ok")
            else:
                self.ctx.log("ui", "хоткеи не встали: %s" % self.hotkeys.error, "err")
        lp = self.loop
        lim = int(self.cfg.get("act", {}).get("limit", 0))
        if (self.ctx.permit == "act" and lim > 0 and lp.real_strikes >= lim):
            self.ctx.log("bot", "ЛИМИТ подсечек исчерпан — авто-СТОП", "err")
            self._disarm("лимит"); self.stop()
        if lp.error:
            self.ctx.log("vision", lp.error, "err"); lp.error = None; self.stop()
        item = lp.take()
        if self.preview:
            try:
                self.preview.show(item, lp)
            except Exception as e:
                self.ctx.log("ui", "превью: %s" % e, "err")
        while self._seen_ev < len(lp.events):
            t_ms, name = lp.events[self._seen_ev]; self._seen_ev += 1
            if name == "fire":
                self._fires += 1; self._flash = time.monotonic() + 1.5
        self.publish_rects(); self.region_update(); self._paint_mode()
        if lp.active:
            self.paint_strip(); self.status()
            now = time.monotonic()
            if now - self._guard_at > 2.0:
                self._guard_at = now; self.check_overlap()

    def quit_app(self):
        try:
            self.panic.stop()
        except Exception:
            pass
        try:
            self.hotkeys.stop()
        except Exception:
            pass
        self.loop.stop()
        try:
            self.cfg["windows"]["main"] = self.geometry()
            for key, w in (("logs", self.logs), ("settings", self.settings),
                           ("preview", self.preview)):
                if w is not None:
                    self.cfg["windows"][key] = w.geometry()
        except tk.TclError:
            pass
        self.ctx.save(); self.destroy()
