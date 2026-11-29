import tkinter as tk
from tkinter import ttk
from ui.widgets import check_button

from PIL import ImageTk

from ui import busy
from ui import theme
from ui.widgets import flow
from ui.tokens import P, font
from ui.widgets import num_row, topmost_ctl
from vision import engine, render


class Preview(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        self.cfg = app.ctx.cfg
        theme.apply(self, self.cfg)
        self.title("Andy-8 — Превью")
        self.resizable(False, False)
        self.img = None
        self.px = tk.PhotoImage(width=1, height=1)
        self.arrows = []
        self._holds = []
        self._syncing = False
        self._grab_job = None
        self._size = None
        pv = self.cfg["preview"]
        self.detail = tk.BooleanVar(value=bool(pv["detail"]))
        self.top = tk.BooleanVar(value=bool(pv["topmost"]))
        self.vars = {}
        for k in ("roi", "box", "white"):
            self.vars[k] = tk.BooleanVar(value=bool(pv[k]))
            self.vars[k].trace_add("write", lambda *a, kk=k: self.save_flag(kk))
        self.top.trace_add("write", lambda *a: pv.__setitem__("topmost", bool(self.top.get())))

        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=6, pady=(6, 2))
        self.b_detail = ttk.Button(bar, text="Подробно", style="Mini.TButton", command=self.toggle_detail)
        self.b_detail.pack(side="left")
        self.fps = ttk.Label(bar, text="0.0 fps", style="Dim.TLabel")
        self.fps.pack(side="right")
        flow(bar)

        self.panel = ttk.Frame(self)
        row = ttk.Frame(self.panel)
        row.pack(fill="x", padx=6)
        for k, t in (("roi", "окно"), ("box", "bbox"), ("white", "белое")):
            check_button(row, t, self.vars[k]).pack(side="left", padx=4)
        topmost_ctl(row, self, self.top).pack(side="right")
        flow(row)
        self.info = tk.Label(self.panel, text="", bg=P["panel"], fg=P["muted"], anchor="w",
                             justify="left", font=font(self.cfg, -1, mono=True))
        self.info.pack(fill="x", padx=6, pady=(2, 4))

        padrow = ttk.Frame(self.panel)
        padrow.pack(fill="x", padx=6, pady=(0, 4))
        pad = ttk.Frame(padrow)
        pad.pack(side="left")
        cross = {}
        for key, txt, r, c in (("u", "▲", 0, 1), ("l", "◀", 1, 0), ("c", "◎", 1, 1),
                               ("r", "▶", 1, 2), ("d", "▼", 2, 1)):
            b = self.sq(pad, txt, fg=P["sand"] if key == "c" else P["sage"])
            b.grid(row=r, column=c, padx=2, pady=2)
            cross[key] = b
        cross["c"].configure(command=self.center_screen)
        for key, dx, dy in (("u", 0, -1), ("l", -1, 0), ("r", 1, 0), ("d", 0, 1)):
            self.bind_hold(cross[key], dx, dy)
        side = ttk.Frame(padrow)
        side.pack(side="left", fill="both", expand=True, padx=(10, 0))
        ttk.Label(side, text="СДВИГ КАДРА · ◎ — в центр экрана", style="Head.TLabel").pack(anchor="w")
        self.step = tk.IntVar(value=int(pv.get("step", 6)))
        num_row(side, self.cfg, "шаг, пк", self.step, 1, 40, length=90, lw=8)
        self.step.trace_add("write", lambda *a: pv.__setitem__("step", int(self.step.get())))
        s = self.cfg["screen"]
        self.rv = {}
        for k, name, lo, hi in (("w", "ширина", 80, 1920), ("h", "высота", 60, 1080),
                                ("x", "X", 0, 4000), ("y", "Y", 0, 3000)):
            var = tk.IntVar(value=int(s.get(k, lo)))
            self.rv[k] = var
            num_row(side, self.cfg, name, var, lo, hi, length=90, lw=8)
            var.trace_add("write", lambda *a, kk=k: self.row_changed(kk))
        pr = ttk.Frame(self.panel)
        pr.pack(fill="x", padx=6, pady=(0, 2))
        for w, h in ((200, 160), (320, 240), (480, 320)):
            ttk.Button(pr, text="%dx%d" % (w, h), style="Mini.TButton",
                       command=lambda a=w, b=h: self.set_size(a, b)).pack(side="left", padx=2)

        self.imgwrap = ttk.Frame(self)
        self.imgwrap.pack(fill="x", pady=(0, 4))
        self.imgbox = ttk.Frame(self.imgwrap)
        self.imgbox.pack(side="left", anchor="w", padx=6)
        self.pic = tk.Label(self.imgbox, bg=P["panel"], bd=0)
        self.pic.grid(row=1, column=1)
        self.pic.bind("<Button-1>", self.pick)
        for txt, r, c, dx, dy in (("▲", 0, 1, 0, -1), ("◀", 1, 0, -1, 0),
                                  ("▶", 1, 2, 1, 0), ("▼", 2, 1, 0, 1)):
            b = self.sq(self.imgbox, txt)
            b.grid(row=r, column=c, padx=2, pady=2)
            self.bind_hold(b, dx, dy)
            self.arrows.append(b)

        zr = ttk.Frame(self)
        zr.pack(fill="x", padx=6, pady=(0, 6))
        ttk.Label(zr, text="масштаб:", style="Dim.TLabel").pack(side="left", padx=(0, 4))
        for z in (50, 100, 150, 200, 300):
            ttk.Button(zr, text="%d%%" % z, style="Mini.TButton",
                       command=lambda v=z: self.set_zoom(v)).pack(side="left", padx=1)
        self.apply_detail()
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def sq(self, parent, text, fg=None, size=30):
        return tk.Button(parent, text=text, image=self.px, compound="center",
                         width=size, height=size, bg=P["surf"], fg=fg or P["sage"],
                         activebackground=P["line"], activeforeground=P["fg"],
                         relief="flat", bd=0, highlightthickness=0, padx=0, pady=0,
                         takefocus=0, font=font(self.cfg, 0))

    def bind_hold(self, btn, dx, dy):
        st = {"a": None, "b": None}

        def repeat():
            self.nudge(dx, dy)
            st["b"] = self.after(60, repeat)

        def start(e=None):
            self.nudge(dx, dy)
            st["a"] = self.after(320, repeat)

        def stop(e=None):
            for k in ("a", "b"):
                if st[k]:
                    try:
                        self.after_cancel(st[k])
                    except Exception:
                        pass
                    st[k] = None

        btn.bind("<ButtonPress-1>", start)
        btn.bind("<ButtonRelease-1>", stop)
        btn.bind("<Leave>", stop)
        self._holds.append(stop)

    def place(self):
        try:
            self.update_idletasks()
            h = self.winfo_reqheight()
            sh = self.winfo_screenheight()
            gap = int(self.cfg["preview"].get("bottom_gap", 40))
            self.geometry("+0+%d" % max(0, sh - h - gap))
        except Exception:
            pass

    def clamp(self):
        s = self.cfg["screen"]
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        s["w"] = max(40, min(int(s["w"]), sw))
        s["h"] = max(30, min(int(s["h"]), sh))
        s["x"] = max(0, min(int(s["x"]), sw - int(s["w"])))
        s["y"] = max(0, min(int(s["y"]), sh - int(s["h"])))

    def sync_rows(self):
        self._syncing = True
        try:
            for k, var in self.rv.items():
                var.set(int(self.cfg["screen"][k]))
        finally:
            self._syncing = False

    def schedule_grab(self):
        if self._grab_job:
            try:
                self.after_cancel(self._grab_job)
            except Exception:
                pass
        self._grab_job = self.after(60, self.grab_once)

    def grab_once(self):
        self._grab_job = None
        if self.ctx.running:
            return
        cap = self.app.cap
        try:
            if cap.mon is None:
                cap.open()
            reg = cap.region(self.cfg)
            im = cap.grab(reg)
            r = engine.analyze(im, self.cfg)
            self.ctx.frame, self.ctx.result, self.ctx.region = im, r, reg
        except Exception as e:
            self.ctx.log("ui", "разовый захват: %s" % e, "err")
        self.refresh()

    def nudge(self, dx, dy):
        s = self.cfg["screen"]
        s["x"] = int(s["x"]) + dx * int(self.step.get())
        s["y"] = int(s["y"]) + dy * int(self.step.get())
        s["use_region"] = True
        self.clamp()
        self.sync_rows()
        self.schedule_grab()

    def center_screen(self):
        s = self.cfg["screen"]
        s["x"] = (self.winfo_screenwidth() - int(s["w"])) // 2
        s["y"] = (self.winfo_screenheight() - int(s["h"])) // 2
        s["use_region"] = True
        self.clamp()
        self.sync_rows()
        self.schedule_grab()
        self.ctx.log("ui", "кадр в центре экрана: %d,%d" % (s["x"], s["y"]), "ok")

    def set_size(self, w, h):
        s = self.cfg["screen"]
        s["w"], s["h"] = w, h
        s["use_region"] = True
        self.clamp()
        self.sync_rows()
        self.schedule_grab()

    def row_changed(self, k):
        if self._syncing:
            return
        try:
            self.cfg["screen"][k] = int(self.rv[k].get())
        except Exception:
            return
        self.cfg["screen"]["use_region"] = True
        self.clamp()
        self.sync_rows()
        self.schedule_grab()

    def pick(self, e):
        if self.ctx.frame is None or self.ctx.region is None:
            return
        s, reg, im = self.cfg["screen"], self.ctx.region, self.ctx.frame
        z = self.eff_zoom(im) / 100.0
        s["x"] = int(reg["left"] + e.x / z - int(s["w"]) / 2)
        s["y"] = int(reg["top"] + e.y / z - int(s["h"]) / 2)
        s["use_region"] = True
        self.clamp()
        self.sync_rows()
        self.schedule_grab()

    def eff_zoom(self, im):
        return min(float(self.cfg["preview"]["zoom"]),
                   900.0 / max(1, im.width) * 100.0,
                   360.0 / max(1, im.height) * 100.0)

    def save_flag(self, k):
        self.cfg["preview"][k] = bool(self.vars[k].get())

    def set_zoom(self, v):
        self.cfg["preview"]["zoom"] = v
        self.refresh()

    def toggle_detail(self):
        self.detail.set(not self.detail.get())
        self.cfg["preview"]["detail"] = bool(self.detail.get())
        self.apply_detail()

    def apply_detail(self):
        if self.detail.get():
            self.panel.pack(fill="x", before=self.imgwrap)
            for b in self.arrows:
                b.grid()
            self.b_detail.configure(style="MiniOn.TButton")
        else:
            self.panel.pack_forget()
            for b in self.arrows:
                b.grid_remove()
            self.b_detail.configure(style="Mini.TButton")
        self.place()

    def refresh(self):
        ctx = self.ctx
        self.fps.configure(text="%.1f fps · %.0f мс" % (ctx.fps_real, ctx.frame_ms))
        if ctx.frame is None:
            return
        pv = self.cfg["preview"]
        im = ctx.frame
        out = render.picture(im, ctx.result, self.cfg["detector"], pv, self.eff_zoom(im))
        self.img = ImageTk.PhotoImage(out)
        self.pic.configure(image=self.img)
        r, reg = ctx.result, (ctx.region or {})
        if r:
            txt = "cx=%d by=%d красн=%d всего=%d 3x3=%d %s\nкадр %dx%d @%d,%d" % (
                r["cx"], r["by"], r["n"], r["total"], r["blob"],
                "КЛЁВ" if r["bite"] else "покой",
                im.width, im.height, reg.get("left", 0), reg.get("top", 0))
        else:
            txt = "КРАСНОЕ НЕ НАЙДЕНО\nкадр %dx%d @%d,%d" % (
                im.width, im.height, reg.get("left", 0), reg.get("top", 0))
        self.info.configure(text=txt)
        if self._size != out.size:
            self._size = out.size
            self.place()

    def close(self):
        for s in list(self._holds):
            try:
                s()
            except Exception:
                pass
        if self._grab_job:
            try:
                self.after_cancel(self._grab_job)
            except Exception:
                pass
        self.app.preview = None
        self.destroy()
