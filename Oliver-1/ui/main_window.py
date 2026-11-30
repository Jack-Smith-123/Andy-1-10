"""OLIVER-MAIN v3: захват + превью + живой триггер в режиме ЖДАТЬ.
Ввода нет: модуля act/ не существует. Решения только логируются.
"""
import time
import tkinter as tk
from tkinter import ttk

from app import aim
from app.loop import Loop
from act.panic import Panic
from ui import themes
from ui.logs_window import Logs
from ui.preview import Preview
from ui.settings_window import Settings
from ui.tokens import P

STATE_COLOR = {"calm": "sage", "bite": "clay", "lost": "sand", "noise": "muted"}
STATE_RU = {"calm": "покой", "bite": "под водой",
            "lost": "ПОТЕРЯ ЯКОРЯ", "noise": "мелкий якорь"}


class App(tk.Tk):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.cfg = ctx.cfg
        self.loop = Loop(ctx.cfg, ctx.bus)
        self._panic_flag = False
        self.panic = Panic(self.cfg.get("act", {}).get("panic_key", "shift+F4"),
                           on_panic=self._panic_hit)
        self.panic.start()
        self.logs = self.settings = self.preview = None
        self.backlog = []
        self._save_job = None
        self._aim_job = None
        self._aim_left = 0
        self._flash = 0.0
        self._fires = 0
        self._seen_ev = 0
        self._overlap_sig = None
        self._guard_at = 0.0
        self.title("Oliver-1")
        self.geometry(self.cfg["windows"].get("main", "400x520+40+60"))
        self.minsize(360, 470)
        themes.apply(self, self.cfg)
        self.region_var = tk.StringVar()
        self.region_update()
        self.b_run = ttk.Button(self, text="▶  СТАРТ", style="Go.TButton", command=self.toggle)
        self.b_run.pack(fill="x", padx=6, pady=(8, 2))
        self.b_aim = ttk.Button(self, text="◎  ПРИЦЕЛ", command=self.aim)
        # OLIVER-MAIN-NOAIM v1: прицел убран — захват идёт по окну игры
        pr = ttk.Frame(self)
        pr.pack(fill="x", padx=6, pady=2)
        self.b_wait = ttk.Button(pr, text="●  ЖДАТЬ", style="On.TButton",
                                 command=self.on_wait)
        self.b_wait.pack(side="left", expand=True, fill="x", padx=(0, 2))
        self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ", command=self.on_act)
        self.b_act.pack(side="left", expand=True, fill="x", padx=(2, 0))
        ttk.Label(self, style="Dim.TLabel", justify="left",
                  text="v0.8 — ЖДАТЬ: кликов нет · ДЕЙСТВОВАТЬ: реальный клик, лимит 3, паника.").pack(
            anchor="w", padx=8, pady=(0, 4))
        wr = ttk.Frame(self)
        wr.pack(fill="x", padx=6, pady=2)
        ttk.Button(wr, text="ПРЕВЬЮ", command=self.open_preview).pack(
            side="left", expand=True, fill="x", padx=1)
        ttk.Button(wr, text="НАСТРОЙКИ", command=self.open_settings).pack(
            side="left", expand=True, fill="x", padx=1)
        ttk.Button(wr, text="ДАННЫЕ", command=self.open_logs).pack(
            side="left", expand=True, fill="x", padx=1)
        self.top_var = tk.BooleanVar(value=bool(self.cfg["app"].get("topmost", False)))
        ttk.Checkbutton(self, text="поверх всех окон", variable=self.top_var,
                        command=self.on_top).pack(anchor="w", padx=8)
        self.attributes("-topmost", self.top_var.get())
        self.strip = tk.Canvas(self, height=16, highlightthickness=0, bd=0)
        self.strip.pack(fill="x", padx=6, pady=(4, 0))
        ttk.Label(self, style="Dim.TLabel",
                  text="полоска: зелёный покой · оранжевый под водой · жёлтый потеря якоря").pack(
            anchor="w", padx=8)
        self.st1 = tk.Label(self, text="остановлено", anchor="w")
        self.st1.pack(fill="x", padx=8, pady=(4, 0))
        self.st2 = tk.Label(self, text="", anchor="w")
        self.st2.pack(fill="x", padx=8, pady=(2, 8))
        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.after(120, self.tick)

    def region_update(self):
        s = self.cfg["screen"]
        reg = getattr(self.loop, "reg_now", None)
        src = s.get("source", "window")
        if reg:
            self.region_var.set("%d,%d  %d×%d  %d fps  [%s]"
                                % (reg["left"], reg["top"], reg["width"], reg["height"],
                                   int(s["fps"]), src))
        else:
            self.region_var.set("%d,%d  %d×%d  %d fps  [%s]"
                                % (int(s["x"]), int(s["y"]), int(s["w"]), int(s["h"]),
                                   int(s["fps"]), src))

    def save_soon(self):
        if self._save_job:
            self.after_cancel(self._save_job)
        self._save_job = self.after(400, self._save_now)

    def _save_now(self):
        self._save_job = None
        self.ctx.save()

    def on_top(self):
        v = bool(self.top_var.get())
        self.cfg["app"]["topmost"] = v
        self.attributes("-topmost", v)
        self.save_soon()

    def _disarm(self, why=""):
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


    def toggle(self):
        if self.loop.active:
            self.stop()
            return
        self._fires = 0
        self._seen_ev = 0
        self.loop.start()
        self.b_run.configure(text="■  СТОП", style="Stop.TButton")
        self.ctx.log("bot", "СТАРТ: режим ЖДАТЬ — ни одного клика", "ok")
        self.check_overlap(force=True)

    def stop(self):
        self.loop.stop()
        if self.ctx.permit == "act":
            self._disarm("остановлено")
        self.b_run.configure(text="▶  СТАРТ", style="Go.TButton")
        self.st1.configure(text="остановлено", fg=P["muted"])
        self.ctx.log("bot", "СТОП", "dim")

    def aim(self):
        if self._aim_job:
            return
        self._aim_left = 3
        self._aim_step()

    def _aim_step(self):
        if self._aim_left > 0:
            self.b_aim.configure(text="◎  НАВЕДИ НА ПОПЛАВОК… %d" % self._aim_left)
            self._aim_left -= 1
            self._aim_job = self.after(1000, self._aim_step)
            return
        self._aim_job = None
        self.b_aim.configure(text="◎  ПРИЦЕЛ")
        try:
            x, y = aim.pointer_xy()
        except Exception as e:
            self.ctx.log("aim", "курсор не прочитан: %s" % e, "err")
            return
        s = self.cfg["screen"]
        mon = s.get("mon") or [1280, 800]
        w, h = int(s["w"]), int(s["h"])
        s["x"] = max(0, min(int(x - w // 2), int(mon[0]) - w))
        s["y"] = max(0, min(int(y - h // 2), int(mon[1]) - h))
        self.region_update()
        self.save_soon()
        self.ctx.log("aim", "прицел: курсор %d,%d → область %s" % (x, y, self.region_var.get()), "ok")
        self.check_overlap(force=True)

    def publish_rects(self):
        """Живые прямоугольники окон для ворот overlap в рабочем потоке."""
        rects = []
        for name, w in (("main", self), ("preview", self.preview),
                        ("logs", self.logs), ("settings", self.settings)):
            if w is None:
                continue
            try:
                if not w.winfo_ismapped():
                    continue
                x0, y0 = w.winfo_rootx(), w.winfo_rooty()
                rects.append((name, x0, y0,
                              x0 + w.winfo_width(), y0 + w.winfo_height()))
            except tk.TclError:
                continue
        self.loop.win_rects = rects

    def check_overlap(self, force=False):
        if not self.cfg["guard"].get("overlap", True):
            return
        s = self.cfg["screen"]
        tgt = getattr(self.loop, "target", None)
        if s.get("source", "window") == "window":
            if not tgt:
                return
            rx0, ry0 = tgt[0] - 24, tgt[1] - 24
            rx1, ry1 = tgt[0] + 24, tgt[1] + 24
        else:
            rx0, ry0 = int(s["x"]), int(s["y"])
            rx1, ry1 = rx0 + int(s["w"]), ry0 + int(s["h"])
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
            self.ctx.log("guard", "окно перекрывает область захвата: %s — отодвинь окно" % sig,
                         "warn")
        self._overlap_sig = sig if bad else None

    def open_preview(self):
        if self.preview:
            self.preview.lift()
            return
        self.preview = Preview(self)

    def open_logs(self):
        if self.logs:
            self.logs.lift()
            return
        self.logs = Logs(self)
        self.logs.feed(self.backlog)
        themes.apply(self, self.cfg)

    def open_settings(self):
        if self.settings:
            self.settings.lift()
            return
        self.settings = Settings(self)

    def paint_strip(self):
        c = self.strip
        c.delete("all")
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
        verdict = "КЛЁВ! сейчас бы подсёк" if flash else STATE_RU.get(st, st)
        tr = lp.tr
        self.st1.configure(
            text="%d кадров  %.1f fps  %s  серия %d/%d  подсечек %d"
                 % (lp.frames, lp.fps, verdict, tr.run if tr else 0,
                    int(self.cfg["trigger"]["need_run"]), self._fires),
            fg=P["clay"] if flash else P["ink"], font=("DejaVu Sans Mono",
                                                      int(self.cfg["app"]["font"]) - 1))
        self.st2.configure(text="grab %.1f + анализ %.1f = %.1f мс · %s · lost %d"
                                % (lp.grab_ms, lp.analyze_ms, lp.work_ms, self.region_var.get(),
                                   tr.counts["lost"] if tr else 0),
                           fg=P["muted"], font=("DejaVu Sans Mono",
                                                int(self.cfg["app"]["font"]) - 2))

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
        if self._panic_flag:
            self.panic_stop()
        lp = self.loop
        if (self.ctx.permit == "act"
                and lp.real_strikes >= int(self.cfg.get("act", {}).get("limit", 3))):
            self.ctx.log("bot", "ЛИМИТ подсечек исчерпан — авто-СТОП", "err")
            self._disarm("лимит")
            self.stop()
        if lp.error:
            self.ctx.log("vision", lp.error, "err")
            lp.error = None
            self.stop()
        item = lp.take()
        if self.preview:
            try:
                self.preview.show(item, lp)
            except Exception as e:
                self.ctx.log("ui", "превью: %s" % e, "err")
        while self._seen_ev < len(lp.events):
            t_ms, name = lp.events[self._seen_ev]
            self._seen_ev += 1
            if name == "fire":
                self._fires += 1
                self._flash = time.monotonic() + 1.5
        self.publish_rects()
        self.region_update()
        if lp.active:
            self.paint_strip()
            self.status()
            now = time.monotonic()
            if now - self._guard_at > 2.0:
                self._guard_at = now
                self.check_overlap()

    def quit_app(self):
        if self._aim_job:
            self.after_cancel(self._aim_job)
        try:
            self.panic.stop()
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
        self.ctx.save()
        self.destroy()
