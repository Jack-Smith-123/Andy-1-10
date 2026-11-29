import time
import tkinter as tk
from tkinter import ttk

from app.hotkeys import Hotkeys
from app.recorder import Recorder
from audio.rec import AudioRec
from ui import busy
from ui import theme
from ui.widgets import flow
from ui.data_window import Data
from ui.preview import Preview
from ui.settings import Settings
from ui.bars_window import Bars
from ui.tokens import P, font
from ui.widgets import (check_button, choice_row, count_row, fit_window, num_row, scroll_pane,
                        style_compact, style_extras, topmost_ctl)
from data import folders
from vision import engine
from vision.capture import Capture

CELLS = (("frames", "КАДР"), ("fps", "FPS"), ("verdict", "СТАТУС"),
         ("grab", "GRAB"), ("analyze", "АНАЛ"), ("total", "ИТОГО"),
         ("mode", "РЕЖИМ"), ("buf", "БУФЕР"), ("rec", "ЗАПИСЬ"))
WINS = (("Превью", "open_preview"), ("Настройки", "open_settings"), ("Данные", "open_data"),
        ("Журнал", "open_logs"), ("Полосы", "open_bars"), ("HSV", "open_hsv"),
        ("Палитра", "open_pal"), ("Профиль", "open_profile"), ("Физика", "open_phys"))

class App(tk.Tk):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.cfg = ctx.cfg
        theme.apply(self, self.cfg)
        style_extras(self)
        style_compact(self, self.cfg)
        self.title("Andy-8")
        self.attributes("-topmost", bool(self.cfg["app"].get("topmost", True)))
        self.cap = Capture()
        self.audio = AudioRec(self.cfg, ctx.log)
        self.rec = Recorder(ctx)
        self.hk = Hotkeys(ctx.log)
        self.preview = self.data = self.logs = self.settings = None
        self.bars = self.hsv = self.pal = self.prof = None
        self._last = 0.0
        self._rec_audio = False
        body, self.body_cv, attach = scroll_pane(self)
        self.body = body
        self.b_run = ttk.Button(body, text="▶  ЗАХВАТ", style="Go.TButton", command=self.toggle)
        self.b_run.pack(fill="x", padx=8, pady=(6, 2))
        self.b_rec = ttk.Button(body, text="●  ЗАПИСАТЬ", style="Dump.TButton", command=self.rec_click)
        self.b_rec.pack(fill="x", padx=8, pady=2)
        mr = ttk.Frame(body)
        mr.pack(fill="x", padx=8, pady=2)
        for j in (0, 1):
            mr.columnconfigure(j, weight=1, uniform="mode")
        self.b_aud = ttk.Button(mr, text="ЗВУК", command=lambda: self.set_mode("audio"))
        self.b_aud.grid(row=0, column=0, sticky="ew", padx=(0, 2))
        self.b_vid = ttk.Button(mr, text="ВИДЕО", command=lambda: self.set_mode("video"))
        self.b_vid.grid(row=0, column=1, sticky="ew", padx=(2, 0))
        self.b_mark = ttk.Button(body, text="◆  АКЦЕНТ   (зажми F3)", style="Cls.TButton")
        self.b_mark.pack(fill="x", padx=8, pady=2)
        self.b_mark.bind("<ButtonPress-1>", lambda e: self.set_mark(True, "кнопка"))
        self.b_mark.bind("<ButtonRelease-1>", lambda e: self.set_mark(False, "кнопка"))
        self.b_mark.bind("<Leave>", lambda e: self.set_mark(False, "кнопка"))
        self.cr = cr = ttk.Frame(body)
        cr.pack(fill="x", padx=8, pady=2)
        for j in (0, 1):
            cr.columnconfigure(j, weight=1, uniform="cls")
        self.b_idle = ttk.Button(cr, text="ПОКОЙ", style="Cls.TButton", command=lambda: self.set_cls("idle"))
        self.b_idle.grid(row=0, column=0, sticky="ew", padx=(0, 2))
        self.b_bite = ttk.Button(cr, text="КЛЁВ", style="Cls.TButton", command=lambda: self.set_cls("bite"))
        self.b_bite.grid(row=0, column=1, sticky="ew", padx=(2, 0))
        rc = self.cfg["record"]
        self.auto = tk.BooleanVar(value=bool(rc["auto"]))
        self.auto.trace_add("write", lambda *a: self.on_auto())
        check_button(body, "автокласс: нырки или погружение", self.auto).pack(anchor="w", padx=9, pady=(3, 0))
        self.runthr = tk.IntVar(value=int(rc.get("runthr", 12)))
        num_row(body, self.cfg, "погруж. кадров", self.runthr, 2, 120, length=132, lw=15)
        self.runthr.trace_add("write", lambda *a: self.on_runthr())
        self.grp = tk.StringVar(value=str(rc.get("group") or "нет"))
        choice_row(body, "группа записи", self.grp, ("нет",) + folders.GROUPS, lw=13)
        self.grp.trace_add("write", lambda *a: self.on_group())
        self.build_metrics(body)
        self.strip = tk.Canvas(body, height=14, bg=P["bg"], highlightthickness=0, bd=0)
        self.strip.pack(fill="x", padx=8, pady=(3, 0))
        self.st = tk.Label(body, text="выключено", bg=P["bg"], fg=P["muted"], anchor="w",
                             font=font(self.cfg, -2, mono=True))
        self.st.pack(fill="x", padx=10, pady=(1, 2))
        self.recn = tk.IntVar(value=int(rc["n"]))
        count_row(body, self.cfg, "кадров", self.recn, 1, 600, length=132, lw=11,
                  presets=(60, 120, 300, 600, 1200))
        self.recn.trace_add("write", lambda *a: self.on_recn())
        self.pre_n = tk.IntVar(value=int(rc.get("pre", 24)))
        count_row(body, self.cfg, "предзапись", self.pre_n, 0, 240, length=132, lw=11,
                  presets=(0, 12, 24, 60, 120))
        self.pre_n.trace_add("write", lambda *a: self.on_pre())
        self.on_pre()
        ttk.Label(body, text="в поле можно вписать любое число", style="Dim.TLabel",
                  font=font(self.cfg, -3)).pack(anchor="w", padx=10, pady=(0, 2))
        self.wr = wr = ttk.Frame(body)
        wr.pack(fill="x", padx=8, pady=(2, 2))
        for t, meth in WINS:
            ttk.Button(wr, text=t, style="Cls.TButton",
                       command=getattr(self, meth)).pack(side="left")
        flow(wr)
        self.top = tk.BooleanVar(value=bool(self.cfg["app"].get("topmost", True)))
        self.top.trace_add("write", lambda *a: self.on_top())
        self.topw = topmost_ctl(body, self, self.top)
        self.topw.pack(anchor="w", padx=9, pady=(2, 6))
        self.wr.pack_forget()
        self.wr.pack(fill="x", padx=8, pady=(4, 2), after=self.cr)
        self.topw.pack_forget()
        self.topw.pack(anchor="w", padx=9, pady=(2, 4), after=self.wr)
        attach(body)
        self.paint_cls()
        self.paint_mode()
        self.paint_metrics()
        self.paint_strip()
        self.hk_apply()
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        fit_window(self, body, want_w=468, min_w=420, min_h=470, gap=78)
        self.after(150, self.tick)

    def build_metrics(self, parent):
        box = ttk.Frame(parent, style="Cell.TFrame", padding=(8, 5))
        box.pack(fill="x", padx=8, pady=(5, 1))
        self.mv = {}
        for k, (key, cap) in enumerate(CELLS):
            r, c = divmod(k, 3)
            box.columnconfigure(c, weight=1, uniform="met")
            cell = ttk.Frame(box, style="Cell.TFrame")
            cell.grid(row=r, column=c, sticky="ew", padx=3, pady=1)
            cell.columnconfigure(1, weight=1)
            ttk.Label(cell, text=cap, style="Cap.TLabel",
                      font=font(self.cfg, -3)).grid(row=0, column=0, sticky="w")
            v = ttk.Label(cell, text="—", style="Val.TLabel",
                          font=font(self.cfg, -1, mono=True))
            v.grid(row=0, column=1, sticky="e", padx=(4, 0))
            self.mv[key] = v
        self.bufbar = ttk.Progressbar(box, style="Andy.Horizontal.TProgressbar",
                                      maximum=24, value=0)
        self.bufbar.grid(row=3, column=0, columnspan=3, sticky="ew", padx=3, pady=(4, 0))

    def paint_metrics(self):
        ctx = self.ctx
        r = ctx.result
        v = "КЛЁВ" if (r and r["bite"]) else ("покой" if r else "нет красного")
        if ctx.marks.active:
            v += " ◆"
        self.mv["frames"].configure(text=str(ctx.frames))
        self.mv["fps"].configure(text="%.1f" % ctx.fps_real)
        self.mv["verdict"].configure(text=v, foreground=P["clay"] if v.startswith("КЛЁВ") else (P["sage"] if r else P["sand"]))
        self.mv["grab"].configure(text="%.0f" % ctx.grab_ms)
        self.mv["analyze"].configure(text="%.0f" % ctx.analyze_ms)
        self.mv["total"].configure(text="%.0f" % ctx.frame_ms)
        self.mv["mode"].configure(text=self.mode_short())
        want = ctx.pre_want()
        self.mv["buf"].configure(text="%d/%d" % (len(ctx.pre), want),
                                 foreground=P["sage"] if want and len(ctx.pre) >= want else P["muted"])
        self.mv["rec"].configure(text=("%d/%d" % (self.rec.count, self.rec.rec["n"])) if self.rec.active else "—")
        self.bufbar.configure(maximum=max(1, want), value=len(ctx.pre))

    def on_top(self):
        v = bool(self.top.get())
        self.cfg["app"]["topmost"] = v
        try:
            self.attributes("-topmost", v)
        except Exception:
            pass

    def mode_text(self):
        rc = self.cfg["record"]
        a, v = bool(rc.get("audio")), bool(rc.get("video", True))
        return "звук+видео" if a and v else ("только звук" if a else "только видео")

    def mode_short(self):
        rc = self.cfg["record"]
        a, v = bool(rc.get("audio")), bool(rc.get("video", True))
        return "звук+видео" if a and v else ("звук" if a else "видео")

    def paint_mode(self):
        rc = self.cfg["record"]
        for b, k, name in ((self.b_aud, "audio", "ЗВУК"), (self.b_vid, "video", "ВИДЕО")):
            on = bool(rc.get(k))
            b.configure(text=("● " if on else "○ ") + name,
                        style="CalmOn.TButton" if on else "Cls.TButton")

    def set_mode(self, which):
        rc = self.cfg["record"]
        other = "video" if which == "audio" else "audio"
        if rc.get(which) and not rc.get(other):
            self.ctx.log("record", "хотя бы один вид записи должен быть включён", "warn")
            return
        rc[which] = not bool(rc.get(which))
        self.paint_mode()
        self.paint_metrics()
        self.ctx.log("record", "режим записи: " + self.mode_text(), "ok")

    def set_mark(self, on, src="F3"):
        if on == self.ctx.marks.active:
            return
        if on:
            self.ctx.marks.press()
        else:
            self.ctx.marks.release()
        self.b_mark.configure(text="◆  АКЦЕНТ   (ЗАЖАТО)" if on else "◆  АКЦЕНТ   (зажми F3)",
                              style="BiteOn.TButton" if on else "Cls.TButton")
        self.ctx.log("mark", "акцент %s (%s)" % ("начат" if on else "закончен", src), "warn")
        self.paint_strip()
        self.paint_metrics()

    def hk_apply(self):
        hk = self.cfg.get("hotkeys", {})
        if not hk.get("on", True):
            self.hk.stop()
            self.ctx.log("hotkeys", "выключены в настройках")
            return
        self.hk.start({hk.get("toggle", "F1"): "toggle", hk.get("record", "F2"): "record"},
                      {hk.get("mark", "F3"): "mark"})

    def hk_poll(self):
        for item in self.hk.drain():
            try:
                if isinstance(item, tuple):
                    if item[0] == "mark":
                        self.set_mark(bool(item[1]), "клавиша")
                elif item == "toggle":
                    self.toggle()
                elif item == "record":
                    self.rec_click()
            except Exception as e:
                self.ctx.log("hotkeys", "СБОЙ действия %r: %s" % (item, e), "err")

    def on_auto(self):
        self.cfg["record"]["auto"] = bool(self.auto.get())
        self.paint_cls()

    def on_recn(self):
        self.cfg["record"]["n"] = int(self.recn.get())

    def on_pre(self):
        self.cfg["record"]["pre"] = int(self.pre_n.get())
        self.paint_metrics()

    def on_group(self):
        v = self.grp.get()
        self.cfg["record"]["group"] = "" if v == "нет" else v

    def on_runthr(self):
        self.cfg["record"]["runthr"] = int(self.runthr.get())

    def set_cls(self, c):
        self.cfg["record"]["manual"] = c
        self.auto.set(False)
        self.paint_cls()
        self.ctx.log("record", "класс вручную: " + ("покой" if c == "idle" else "клёв"), "warn")

    def paint_cls(self):
        rc = self.cfg["record"]
        c, a = rc["manual"], rc["auto"]
        self.b_idle.configure(style=("Auto.TButton" if a else "CalmOn.TButton") if c == "idle" else "Cls.TButton")
        self.b_bite.configure(style=("Auto.TButton" if a else "BiteOn.TButton") if c == "bite" else "Cls.TButton")

    def paint_strip(self):
        c = self.strip
        c.configure(bg=P["bg"])
        c.delete("all")
        w = max(c.winfo_width(), 300)
        if self.rec.active:
            h, n = self.rec.rec["hist"], self.rec.rec["n"]
            mk = self.rec.rec["marked"]
        else:
            h, mk = list(self.ctx.hist), []
            n = max(2, len(h))
        bw = w / max(1, min(n, 600))
        for i in range(min(n, 600)):
            col = (P["clay"] if h[i] else P["sage"]) if i < len(h) else P["surf"]
            c.create_rectangle(i * bw + 1, 1, (i + 1) * bw - 1, 9, fill=col, outline="")
            if i < len(mk) and mk[i]:
                c.create_rectangle(i * bw + 1, 10, (i + 1) * bw - 1, 13, fill=P["sand"], outline="")

    def open_preview(self):
        if self.preview:
            self.preview.close()
            return
        self.preview = Preview(self)
        self.preview.refresh()

    def open_data(self):
        if self.data:
            self.data.close()
            return
        self.data = Data(self)

    def open_logs(self):
        if self.logs:
            self.logs.close()
            return
        from ui.logs import Logs
        self.logs = Logs(self)

    def open_phys(self):
        w = getattr(self, "phys", None)
        if w:
            w.close()
            return
        from ui.phys_window import Phys
        self.phys = Phys(self)

    def open_profile(self):
        if self.prof:
            self.prof.close()
            return
        from ui.profile_window import Profile
        self.prof = Profile(self)

    def open_pal(self):
        if self.pal:
            self.pal.close()
            return
        try:
            from ui.palette_window import Palette
        except Exception as e:
            self.ctx.log("ui", "окно Палитра ещё не установлено: %s" % e, "warn")
            return
        self.pal = Palette(self)

    def open_hsv(self):
        if self.hsv:
            self.hsv.close()
            return
        try:
            from ui.hsv_window import Hsv
        except Exception as e:
            self.ctx.log("ui", "окно HSV ещё не установлено: %s" % e, "warn")
            return
        self.hsv = Hsv(self)

    def open_settings(self):
        if self.settings:
            self.settings.close()
            return
        self.settings = Settings(self)

    def open_bars(self):
        if self.bars:
            self.bars.close()
            return
        self.bars = Bars(self)

    def toggle(self):
        ctx = self.ctx
        if ctx.running:
            if self.rec.active:
                self.stop_rec("захват остановлен")
            ctx.running = False
            self.b_run.configure(text="▶  ЗАХВАТ", style="Go.TButton")
            self.st.configure(text="выключено", fg=P["muted"])
            ctx.log("vision", "захват выключен")
            self.paint_metrics()
            return
        try:
            mon = self.cap.open()
        except Exception as e:
            ctx.log("vision", "захват недоступен: %s" % e, "err")
            return
        ctx.running = True
        ctx.frames = 0
        ctx.fps_real = 0.0
        ctx.pre.clear()
        self._last = 0.0
        self.b_run.configure(text="■  СТОП", style="Stop.TButton")
        self.st.configure(text="наблюдение", fg=P["sage"])
        ctx.log("vision", "захват включён, монитор %s" % mon, "ok")
        self.paint_metrics()

    def rec_click(self):
        ctx = self.ctx
        if self.rec.active:
            self.stop_rec("остановлено вручную")
            return
        if not ctx.running:
            self.toggle()
        if not ctx.running:
            return
        rc = self.cfg["record"]
        want_v, want_a = bool(rc.get("video", True)), bool(rc.get("audio", False))
        try:
            reg = self.cap.region(self.cfg)
            im = self.cap.grab(reg)
            r = engine.analyze(im, self.cfg)
        except Exception as e:
            ctx.log("record", "сбой захвата: %s" % e, "err")
            return
        self._rec_audio = self.audio.start() if want_a else False
        if want_a and not self._rec_audio and not want_v:
            return
        self.rec.start(im, r, self.recn.get(), self.cfg["screen"]["fps"], reg,
                       self.cfg["detector"], video=want_v)
        ctx.frame, ctx.result, ctx.region = im, r, reg
        self.b_rec.configure(text="■  ОТМЕНА  %d/%d"
                             % (self.rec.count, self.rec.rec["n"]), style="Rec.TButton")
        ctx.log("record", "предзапись: +%d кадров" % (self.rec.count - 1), "ok")
        ctx.log("record", "запись начата (%s), цель %d кадров"
                % (self.mode_text(), self.rec.rec["n"]), "ok")
        self.paint_strip()
        self.paint_metrics()

    def stop_rec(self, note=""):
        info = self.audio.stop() if self._rec_audio else None
        self._rec_audio = False
        res = self.rec.finish(note, audio=info)
        self.b_rec.configure(text="●  ЗАПИСАТЬ", style="Dump.TButton")
        if res:
            self.ctx.log("record", "записано: %d кадров -> %s  нырков=%d  акцентов=%d  помечено=%d%s"
                         % (res["n"], res["path"], res["dives"], res["spans"], res["marked"],
                            "  +звук" if res["audio"] else ""), "ok")
            self.ctx.log("record", "флаги=" + res["flags"], "dim")
        self.paint_strip()
        self.paint_metrics()

    def tick(self):
        delay = 120
        try:
            delay = self._tick() or 120
        except Exception as e:
            self.ctx.log("app", "СБОЙ цикла: %s" % e, "err")
        self.after(max(1, int(delay)), self.tick)

    def _tick(self):
        ctx = self.ctx
        self.hk_poll()
        recs = ctx.bus.drain()
        if self.logs:
            self.logs.feed(recs)
        if not ctx.running:
            return 120
        t0 = time.perf_counter()
        try:
            reg = self.cap.region(self.cfg)
            im = self.cap.grab(reg)
        except Exception as e:
            ctx.running = False
            self.b_run.configure(text="▶  ЗАХВАТ", style="Go.TButton")
            ctx.log("vision", "захват сорвался: %s" % e, "err")
            return 400
        t1 = time.perf_counter()
        try:
            r = engine.analyze(im, self.cfg)
        except Exception as e:
            r = None
            ctx.log("vision", "детектор: %s" % e, "err")
        t2 = time.perf_counter()
        ctx.grab_ms = (t1 - t0) * 1000.0
        ctx.analyze_ms = (t2 - t1) * 1000.0
        ctx.frame_ms = (t2 - t0) * 1000.0
        ctx.frame, ctx.result, ctx.region = im, r, reg
        ctx.frames += 1
        ctx.hist.append(bool(r and r["bite"]))
        ctx.push_pre(im, r)
        if self.rec.active:
            if self.rec.add(im, r):
                self.stop_rec("")
            else:
                self.b_rec.configure(text="■  ОТМЕНА  %d/%d"
                                     % (self.rec.count, self.rec.rec["n"]))
        now = time.perf_counter()
        if self._last:
            dt = now - self._last
            if dt > 0:
                inst = 1.0 / dt
                ctx.fps_real = inst if ctx.fps_real == 0 else ctx.fps_real * 0.85 + inst * 0.15
        self._last = now
        if self.preview:
            try:
                self.preview.refresh()
            except Exception as e:
                ctx.log("ui", "превью: %s" % e, "err")
        self.st.configure(text=("запись %d/%d" % (self.rec.count, self.rec.rec["n"])) if self.rec.active else "наблюдение",
                          fg=P["sand"] if self.rec.active else P["sage"])
        self.paint_metrics()
        self.paint_strip()
        target = max(1, int(self.cfg["screen"]["fps"]))
        return max(1, int(1000.0 / target - ctx.frame_ms))

    def quit_app(self):
        self.hk.stop()
        self.ctx.running = False
        if self.rec.active:
            self.stop_rec("приложение закрыто")
        self.ctx.save()
        self.destroy()
