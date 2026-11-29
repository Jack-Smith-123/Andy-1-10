import time
import tkinter as tk
from tkinter import ttk
from ui.widgets import check_button
from app.hotkeys import Hotkeys
from app.recorder import Recorder
from audio.rec import AudioRec
from ui import theme
from ui.data_window import Data
from ui.preview import Preview
from ui.bars_window import Bars
from ui.settings import Settings
from ui.tokens import P, font
from ui.widgets import count_row, topmost_ctl
from vision import engine
from vision.capture import Capture


class App(tk.Tk):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.cfg = ctx.cfg
        theme.apply(self, self.cfg)
        self.title("Andy-8")
        self.geometry("380x700+0+0")
        self.resizable(True, True)
        self.minsize(340, 560)
        self.attributes("-topmost", bool(self.cfg["app"].get("topmost", True)))
        self.cap = Capture()
        self.audio = AudioRec(self.cfg, ctx.log)
        self.rec = Recorder(ctx)
        self.hk = Hotkeys(ctx.log)
        self.preview = self.logs = self.settings = None
        self.bars = None
        self._last = 0.0
        self._rec_audio = False
        self.b_run = ttk.Button(self, text="▶  ЗАХВАТ", style="Go.TButton", command=self.toggle)
        self.b_run.pack(fill="x", padx=6, pady=(6, 2))
        self.b_rec = ttk.Button(self, text="●  ЗАПИСАТЬ", style="Dump.TButton",
                                command=self.rec_click)
        self.b_rec.pack(fill="x", padx=6, pady=2)
        mr = ttk.Frame(self)
        mr.pack(fill="x", padx=6, pady=2)
        self.b_aud = ttk.Button(mr, text="ЗВУК", command=lambda: self.set_mode("audio"))
        self.b_aud.pack(side="left", expand=True, fill="x", padx=(0, 2))
        self.b_vid = ttk.Button(mr, text="ВИДЕО", command=lambda: self.set_mode("video"))
        self.b_vid.pack(side="left", expand=True, fill="x", padx=(2, 0))
        self.b_mark = ttk.Button(self, text="◆  АКЦЕНТ   (зажми F3)", style="Cls.TButton")
        self.b_mark.pack(fill="x", padx=6, pady=2)
        self.b_mark.bind("<ButtonPress-1>", lambda e: self.set_mark(True, "кнопка"))
        self.b_mark.bind("<ButtonRelease-1>", lambda e: self.set_mark(False, "кнопка"))
        self.b_mark.bind("<Leave>", lambda e: self.set_mark(False, "кнопка"))
        cr = ttk.Frame(self)
        cr.pack(fill="x", padx=6, pady=2)
        self.b_idle = ttk.Button(cr, text="ПОКОЙ", style="Cls.TButton",
                                 command=lambda: self.set_cls("idle"))
        self.b_idle.pack(side="left", expand=True, fill="x", padx=(0, 2))
        self.b_bite = ttk.Button(cr, text="КЛЁВ", style="Cls.TButton",
                                 command=lambda: self.set_cls("bite"))
        self.b_bite.pack(side="left", expand=True, fill="x", padx=(2, 0))
        rc = self.cfg["record"]
        self.auto = tk.BooleanVar(value=bool(rc["auto"]))
        self.auto.trace_add("write", lambda *a: self.on_auto())
        check_button(self, "автокласс по ныркам", self.auto).pack(anchor="w", padx=8)
        self.recn = tk.IntVar(value=int(rc["n"]))
        count_row(self, self.cfg, "кадров", self.recn, 1, 600, length=110, lw=7)
        self.recn.trace_add("write", lambda *a: self.on_recn())
        self.pre_n = tk.IntVar(value=int(rc.get("pre", 24)))
        count_row(self, self.cfg, "предзапись", self.pre_n, 0, 240, length=110, lw=7)
        self.pre_n.trace_add("write", lambda *a: self.on_pre())
        ttk.Label(self, text="в поле можно вписать любое число", style="Dim.TLabel").pack(anchor="w", padx=8)
        wr = ttk.Frame(self)
        wr.pack(fill="x", padx=6, pady=(4, 2))
        for t, c in (("Превью", self.open_preview), ("Настройки", self.open_settings),
                     ("Данные", self.open_logs), ("Полосы", self.open_bars)):
            ttk.Button(wr, text=t, style="Cls.TButton", command=c).pack(
                side="left", expand=True, fill="x", padx=1)
        self.top = tk.BooleanVar(value=bool(self.cfg["app"].get("topmost", True)))
        self.top.trace_add("write", lambda *a: self.on_top())
        tr = ttk.Frame(self)
        tr.pack(fill="x", padx=6, pady=2)
        topmost_ctl(tr, self, self.top).pack(side="left", expand=True, fill="x")
        self.strip = tk.Canvas(self, height=16, bg=P["bg"], highlightthickness=0, bd=0)
        self.strip.pack(fill="x", padx=6, pady=(4, 0))
        self.st = tk.Label(self, text="выключено", bg=P["bg"], fg=P["muted"], anchor="w",
                           font=font(self.cfg, 0, mono=True))
        self.st.pack(fill="x", padx=6, pady=(4, 0))
        self.st2 = tk.Label(self, text="", bg=P["bg"], fg=P["muted"], anchor="w",
                            font=font(self.cfg, -1, mono=True))
        self.st2.pack(fill="x", padx=6, pady=(2, 6))
        self.paint_cls()
        self.paint_mode()
        self.hk_apply()
        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.after(150, self.tick)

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
            self.ctx.log("hotkeys", "получено: %r" % (item,), "warn")
            try:
                if isinstance(item, tuple):
                    if item[0] == "mark":
                        self.set_mark(bool(item[1]), "клавиша")
                elif item == "toggle":
                    self.toggle()
                    self.ctx.log("hotkeys", "захват теперь: %s" % self.ctx.running, "ok")
                elif item == "record":
                    self.rec_click()
                    self.ctx.log("hotkeys", "запись теперь: %s" % self.rec.active, "ok")
                else:
                    self.ctx.log("hotkeys", "неизвестная команда: %r" % (item,), "err")
            except Exception as e:
                self.ctx.log("hotkeys", "СБОЙ действия %r: %s" % (item, e), "err")

    def on_auto(self):
        self.cfg["record"]["auto"] = bool(self.auto.get())
        self.paint_cls()

    def on_recn(self):
        self.cfg["record"]["n"] = int(self.recn.get())

    def on_pre(self):
        self.cfg["record"]["pre"] = int(self.pre_n.get())

    def set_cls(self, c):
        self.cfg["record"]["manual"] = c
        self.auto.set(False)
        self.paint_cls()
        self.ctx.log("record", "класс вручную: " + ("покой" if c == "idle" else "клёв"), "warn")

    def paint_cls(self):
        rc = self.cfg["record"]
        c = rc["manual"]
        a = rc["auto"]
        self.b_idle.configure(style=("Auto.TButton" if a else "CalmOn.TButton")
                              if c == "idle" else "Cls.TButton")
        self.b_bite.configure(style=("Auto.TButton" if a else "BiteOn.TButton")
                              if c == "bite" else "Cls.TButton")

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
            c.create_rectangle(i * bw + 1, 2, (i + 1) * bw - 1, 11, fill=col, outline="")
            if i < len(mk) and mk[i]:
                c.create_rectangle(i * bw + 1, 12, (i + 1) * bw - 1, 15,
                                   fill=P["sand"], outline="")

    def open_preview(self):
        if self.preview:
            self.preview.close()
            return
        self.preview = Preview(self)
        self.preview.refresh()

    def open_logs(self):
        if self.logs:
            self.logs.close()
            return
        self.logs = Data(self)

    def open_bars(self):
        if self.bars:
            self.bars.close()
            return
        self.bars = Bars(self)

    def open_settings(self):
        if self.settings:
            self.settings.close()
            return
        self.settings = Settings(self)

    def toggle(self):
        ctx = self.ctx
        if ctx.running:
            if self.rec.active:
                self.stop_rec("захват остановлен")
            ctx.running = False
            self.b_run.configure(text="▶  ЗАХВАТ", style="Go.TButton")
            self.st.configure(text="выключено", fg=P["muted"])
            ctx.log("vision", "захват выключен")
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
        ctx.log("vision", "захват включён, монитор %s" % mon, "ok")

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
        self.b_rec.configure(text="■  ОТМЕНА  1/%d" % self.rec.rec["n"], style="Rec.TButton")
        ctx.log("record", "запись начата (%s), цель %d кадров"
                % (self.mode_text(), self.rec.rec["n"]), "ok")
        self.paint_strip()

    def stop_rec(self, note=""):
        info = self.audio.stop() if self._rec_audio else None
        self._rec_audio = False
        res = self.rec.finish(note, audio=info)
        self.b_rec.configure(text="●  ЗАПИСАТЬ", style="Dump.TButton")
        if res:
            self.ctx.log("record", "записано: %d кадров -> %s  нырков=%d  акцентов=%d  помечено=%d%s"
                         % (res["n"], res["path"], res["dives"], res["spans"],
                            res["marked"], "  +звук" if res["audio"] else ""), "ok")
            self.ctx.log("record", "флаги=" + res["flags"], "dim")
        self.paint_strip()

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
        tp = time.monotonic()
        ctx.pre.append((im, r, tp, bool(ctx.marks.marked_at(tp))))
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
        verdict = "КЛЁВ" if (r and r["bite"]) else ("покой" if r else "нет красного")
        if self.ctx.marks.active:
            verdict += " ◆АКЦЕНТ"
        self.st.configure(bg=P["bg"], text="%d кадров  %.1f fps  %s" % (ctx.frames, ctx.fps_real, verdict),
                          fg=P["clay"] if verdict.startswith("КЛЁВ") else P["muted"])
        self.st2.configure(text="grab %.0f + анализ %.0f = %.0f мс  [%s]  буфер %d/%d"
                           % (ctx.grab_ms, ctx.analyze_ms, ctx.frame_ms, self.mode_text(),
                              len(ctx.pre), int(self.cfg["record"].get("pre", 0))))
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
