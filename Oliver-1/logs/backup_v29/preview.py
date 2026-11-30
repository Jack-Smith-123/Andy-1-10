"""OLIVER-PREVIEW v8: всё окно игры + активная зона + луч + РЕДАКТИРУЕМОЕ ВЫДЕЛЕНИЕ.
Кнопка «Редактировать» (вкл/выкл) защищает рамку от случайного сдвига.
Когда правка ВКЛ (режим SCAN): крестик в центре ROI тянет всё окно, кружки по
углам тянут размер (как трансформ-выделение в фотошопе), колесо меняет масштаб
рамки относительно центра. Курсор подсказывает, что сейчас потянется.
Колесо на X11 = Button-4/5 (MouseWheel там не приходит) — поэтому раньше молчало.
"""
import tkinter as tk
from tkinter import ttk
from PIL import Image
from ui import themes
from ui.image import to_tk
from ui.tokens import P
STATE_RU = {"calm": "покой", "bite": "под водой", "lost": "ПОТЕРЯ ЯКОРЯ",
            "noise": "мелкий якорь", "mini": "МИНИ-ИГРА",
            "aim": "ОЖИДАНИЕ ЗАБРОСА", "cast": "ЗАБРОС (полоса)"}
MODE_RU = {"scan": "SCAN · всё окно", "track": "TRACK · поплавок", "mini": "MINI · мини-игра"}
CORNERS = ("nw", "ne", "sw", "se")
CURSORS = {"nw": "top_left_corner", "ne": "top_right_corner",
           "sw": "bottom_left_corner", "se": "bottom_right_corner", "c": "fleur"}
MIN_SPAN = 0.02
class Preview(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app; self.cfg = app.cfg
        self.title("Oliver-1 — Превью (всё окно игры)")
        self.geometry(self.cfg["windows"].get("preview", "760x600+660+40"))
        self.minsize(380, 320)
        self.protocol("WM_DELETE_WINDOW", self.close)
        top = ttk.Frame(self); top.pack(fill="x", padx=6, pady=4)
        self.detail = tk.BooleanVar(value=bool(self.cfg["preview"].get("detail", True)))
        ttk.Checkbutton(top, text="ПОДРОБНО", variable=self.detail,
                        command=self.on_detail).pack(side="left")
        self.b_edit = ttk.Button(top, text="✎ Редактировать", command=self.toggle_edit)
        self.b_edit.pack(side="left", padx=(10, 0))
        self.mode_lab = ttk.Label(top, text="scan", style="Status.TLabel")
        self.mode_lab.pack(side="left", padx=10)
        self.fps_lab = ttk.Label(top, text="— fps", style="Status.TLabel")
        self.fps_lab.pack(side="right")
        self.reg_lab = ttk.Label(self, text="", style="Dim.TLabel")
        self.reg_lab.pack(fill="x", padx=6)
        self.info = ttk.Label(self, text="захват выключен", style="Dim.TLabel")
        self.info.pack(fill="x", padx=6)
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0, bg=P["deep"])
        self.canvas.pack(fill="both", expand=True, padx=6, pady=(2, 6))
        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind("<ButtonPress-1>", self._down)
        self.canvas.bind("<B1-Motion>", self._move)
        self.canvas.bind("<ButtonRelease-1>", self._up)
        self.canvas.bind("<Motion>", self._hover)
        for seq in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
            self.canvas.bind(seq, self._wheel)
        self._img = None; self._last_t = None; self._last = None
        self._cg = None; self._handles = {}; self._drag = None
        self.edit = False
        themes.paint(self, self.cfg)
        self._paint_edit()
    def on_detail(self):
        self.cfg["preview"]["detail"] = bool(self.detail.get()); self.app.save_soon()
    def toggle_edit(self):
        self.edit = not self.edit
        self._drag = None
        self._paint_edit()
        if self._last is not None:
            self._render(*self._last)
        ctx = getattr(self.app, "ctx", None)
        if ctx is not None:
            ctx.log("ui", "превью: правка рамки %s" % ("ВКЛ — крестик двигает, углы тянут, колесо масштабирует"
                    if self.edit else "ВЫКЛ — рамка защищена от случайного сдвига"), "ok" if self.edit else "dim")
    def _paint_edit(self):
        try:
            self.b_edit.configure(text="✎ Редактирование ВКЛ" if self.edit else "✎ Редактировать",
                                  style="Stop.TButton" if self.edit else "TButton")
        except tk.TclError:
            pass
    def _on_resize(self, e):
        if self._last is not None:
            self._render(*self._last)
    def _frac(self, ex, ey):
        if not self._cg:
            return None
        z, px0, py0, breg = self._cg
        if z <= 0:
            return None
        return (ex - px0) / z / float(breg["width"]), (ey - py0) / z / float(breg["height"])
    def _rect(self):
        c = self.cfg.setdefault("cast", {})
        return [c.get("roi_x0", 0.28), c.get("roi_y0", 0.60),
                c.get("roi_x1", 0.75), c.get("roi_y1", 0.90)]
    def _write(self, r):
        c = self.cfg["cast"]
        c["roi_x0"], c["roi_y0"], c["roi_x1"], c["roi_y1"] = [round(v, 3) for v in r]
        self.app.save_soon()
    def _hit(self, x, y):
        if not self.edit:
            return None
        for k in CORNERS:
            hx, hy = self._handles.get(k, (1e9, 1e9))
            if (x - hx) ** 2 + (y - hy) ** 2 <= 9 ** 2:
                return k
        cx, cy = self._handles.get("c", (1e9, 1e9))
        if (x - cx) ** 2 + (y - cy) ** 2 <= 10 ** 2:
            return "c"
        return None
    def _down(self, e):
        if getattr(self.app.loop, "mode", "scan") != "scan":
            return
        k = self._hit(e.x, e.y)
        if not k:
            return
        f = self._frac(e.x, e.y)
        if not f:
            return
        self._drag = {"kind": k, "fx": f[0], "fy": f[1], "orig": self._rect()}
    def _move(self, e):
        if not self._drag:
            return
        f = self._frac(e.x, e.y)
        if not f:
            return
        fx = min(1.0, max(0.0, f[0])); fy = min(1.0, max(0.0, f[1]))
        o = self._drag["orig"]; k = self._drag["kind"]
        if k == "c":
            w = o[2] - o[0]; h = o[3] - o[1]
            x0 = min(max(0.0, o[0] + fx - self._drag["fx"]), 1.0 - w)
            y0 = min(max(0.0, o[1] + fy - self._drag["fy"]), 1.0 - h)
            r = [x0, y0, x0 + w, y0 + h]
        else:
            opp = {"nw": (o[2], o[3]), "ne": (o[0], o[3]),
                   "sw": (o[2], o[1]), "se": (o[0], o[1])}[k]
            x0, x1 = sorted((fx, opp[0])); y0, y1 = sorted((fy, opp[1]))
            if x1 - x0 < MIN_SPAN:
                if fx < opp[0]: x0 = max(0.0, x1 - MIN_SPAN)
                else: x1 = min(1.0, x0 + MIN_SPAN)
            if y1 - y0 < MIN_SPAN:
                if fy < opp[1]: y0 = max(0.0, y1 - MIN_SPAN)
                else: y1 = min(1.0, y0 + MIN_SPAN)
            r = [x0, y0, x1, y1]
        self._write(r)
        if self._last is not None:
            self._render(*self._last)
    def _up(self, e):
        if self._drag:
            self._drag = None
            self.app.save_soon()
    def _hover(self, e):
        k = self._hit(e.x, e.y) if getattr(self.app.loop, "mode", "scan") == "scan" else None
        cur = CURSORS.get(k, "")
        try:
            self.canvas.configure(cursor=cur)
        except tk.TclError:
            try:
                self.canvas.configure(cursor="hand2" if k else "")
            except tk.TclError:
                pass
    def _wheel(self, e):
        if not self.edit or getattr(self.app.loop, "mode", "scan") != "scan":
            return None
        up = (getattr(e, "num", 0) == 4) or (getattr(e, "delta", 0) > 0)
        f = 1.1 if up else 1 / 1.1
        x0, y0, x1, y1 = self._rect()
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        w = min(1.0, max(MIN_SPAN, (x1 - x0) * f))
        h = min(1.0, max(MIN_SPAN, (y1 - y0) * f))
        nx0 = min(max(0.0, cx - w / 2), 1.0 - w)
        ny0 = min(max(0.0, cy - h / 2), 1.0 - h)
        self._write([nx0, ny0, nx0 + w, ny0 + h])
        if self._last is not None:
            self._render(*self._last)
        return "break"
    def show(self, item, loop):
        self.fps_lab.configure(text="%.1f fps" % loop.fps)
        mode = getattr(loop, "mode", "scan")
        cs = getattr(loop, "cast_state", "")
        self.mode_lab.configure(text=MODE_RU.get(mode, mode) +
                                (" · %s" % cs if mode == "scan" and cs else ""))
        if item is None:
            return
        t_ms, r, im, st = item
        if self._last_t == t_ms:
            return
        self._last_t = t_ms
        reg = getattr(loop, "reg_now", None)
        base = getattr(loop, "pv_base", None)
        self._last = (r, im, st, reg, base, mode, loop)
        self._render(r, im, st, reg, base, mode, loop)
    def _render(self, r, im, st, reg, base, mode, loop):
        b_im, b_reg = base if base is not None else (im, reg)
        if b_im is None or b_reg is None:
            return
        ox = oy = 0
        frame = b_im
        if mode != "scan" and reg is not None and base is not None:
            ox = int(reg["left"]) - int(b_reg["left"])
            oy = int(reg["top"]) - int(b_reg["top"])
            if 0 <= ox and 0 <= oy and ox + im.width <= b_im.width and oy + im.height <= b_im.height:
                frame = b_im.copy(); frame.paste(im, (ox, oy))
        w, h = frame.size
        c = self.canvas
        cw = max(80, c.winfo_width()); ch = max(80, c.winfo_height())
        z = max(0.05, min(cw / float(w), ch / float(h)))
        nw, nh = max(1, int(w * z)), max(1, int(h * z))
        self._img = to_tk(frame.resize((nw, nh), Image.NEAREST if z >= 1 else Image.BILINEAR))
        c.delete("all")
        px0 = (cw - nw) // 2; py0 = (ch - nh) // 2
        c.create_image(px0, py0, image=self._img, anchor="nw")
        self._cg = (z, px0, py0, b_reg)
        g = getattr(loop, "geom", None)
        if g and mode == "scan" and self.cfg["preview"].get("show_ray", True):
            rc = self.cfg["preview"].get("ray_color", "#ffd24a")
            zc = self.cfg["preview"].get("zone_color", "#8fc9a9")
            pts = []
            for x, y in g["pts"]:
                pts.extend([px0 + (x - b_reg["left"]) * z, py0 + (y - b_reg["top"]) * z])
            c.create_polygon(*pts, outline=zc, fill="", width=2)
            c.create_line(px0 + (g["cx"] - b_reg["left"]) * z, py0 + (g["cy"] - b_reg["top"]) * z,
                          px0 + (g["px"] - b_reg["left"]) * z, py0 + (g["py"] - b_reg["top"]) * z,
                          fill=rc, width=2, dash=(6, 3))
        self._handles = {}
        if mode == "scan" and self.cfg["preview"].get("show_cast", True):
            cc = self.cfg["preview"].get("cast_color", "#ff5ce1")
            x0, y0, x1, y1 = self._rect()
            rx0 = px0 + x0 * b_reg["width"] * z; rx1 = px0 + x1 * b_reg["width"] * z
            ry0 = py0 + y0 * b_reg["height"] * z; ry1 = py0 + y1 * b_reg["height"] * z
            c.create_rectangle(rx0, ry0, rx1, ry1, outline=cc, width=2,
                               dash=() if self.edit else (4, 2))
            c.create_text(rx0 + 2, max(10, ry0 - 8), anchor="w", fill=cc,
                          font=("DejaVu Sans Mono", 9, "bold"),
                          text="ROI ЗАБРОСА" + (" · ПРАВКА" if self.edit else ""))
            cx, cy = (rx0 + rx1) / 2, (ry0 + ry1) / 2
            c.create_line(cx - 8, cy, cx + 8, cy, fill=cc, width=2)
            c.create_line(cx, cy - 8, cx, cy + 8, fill=cc, width=2)
            self._handles["c"] = (cx, cy)
            if self.edit:
                for k, hx, hy in (("nw", rx0, ry0), ("ne", rx1, ry0),
                                  ("sw", rx0, ry1), ("se", rx1, ry1)):
                    c.create_oval(hx - 5, hy - 5, hx + 5, hy + 5,
                                  fill=P["deep"], outline=cc, width=2)
                    self._handles[k] = (hx, hy)
                c.create_text(rx1, min(ch - 4, ry1 + 12), anchor="e", fill=cc,
                              font=("DejaVu Sans Mono", 9, "bold"),
                              text="%d×%d px" % (int((x1 - x0) * b_reg["width"]),
                                                 int((y1 - y0) * b_reg["height"])))
        cb = getattr(loop, "_cast_bar", None)
        if cb and cb.get("found") and mode == "scan":
            ca = self.cfg.get("cast", {})
            rx0 = px0 + ca.get("roi_x0", 0) * b_reg["width"] * z
            rx1 = px0 + ca.get("roi_x1", 1) * b_reg["width"] * z
            ry0 = py0 + ca.get("roi_y0", 0) * b_reg["height"] * z
            ry1 = py0 + ca.get("roi_y1", 1) * b_reg["height"] * z
            bx0 = px0 + (cb["x0"] - b_reg["left"]) * z; by0 = py0 + (cb["y0"] - b_reg["top"]) * z
            bx1 = px0 + (cb["x1"] - b_reg["left"]) * z; by1 = py0 + (cb["y1"] - b_reg["top"]) * z
            if bx0 < rx1 and bx1 > rx0 and by0 < ry1 and by1 > ry0:
                c.create_rectangle(bx0, by0, bx1, by1, outline="#ff4040", width=2)
                c.create_text(bx0, max(10, by0 - 8), anchor="w", fill="#ff4040",
                              font=("DejaVu Sans Mono", 9, "bold"), text="ЗАБРОС")
        if mode != "scan" and reg is not None:
            ac = self.cfg["preview"].get("active_color", "#ff8c1a")
            x0 = px0 + ox * z; y0 = py0 + oy * z
            x1 = x0 + reg["width"] * z; y1 = y0 + reg["height"] * z
            c.create_rectangle(x0, y0, x1, y1, outline=ac, width=3)
            c.create_text(x0 + 2, max(10, y0 - 10), anchor="w", fill=ac,
                          font=("DejaVu Sans Mono", 9, "bold"),
                          text="%s %dx%d" % (mode.upper(), reg["width"], reg["height"]))
        if r and self.detail.get() and reg is not None:
            ax = px0 + ox * z; ay = py0 + oy * z
            x0, y0, x1, y1 = r["box"]
            c.create_rectangle(ax + x0 * z, ay + y0 * z, ax + (x1 + 1) * z, ay + (y1 + 1) * z,
                               outline=P["clay"], width=2)
            rx0, ry0, rx1, ry1 = r["roi"]
            c.create_rectangle(ax + rx0 * z, ay + ry0 * z, ax + rx1 * z, ay + ry1 * z,
                               outline=P["accent"])
            cx, by = ax + r["cx"] * z + z / 2.0, ay + r["by"] * z + z / 2.0
            c.create_line(cx - 9, by, cx + 9, by, fill=P["sand"], width=2)
            c.create_line(cx, by - 9, cx, by + 9, fill=P["sand"], width=2)
        cb = cb or {}
        if cb.get("found"):
            cast_txt = "заброс: НАЙДЕН w=%d h=%d red=%d gray=%d" % (
                cb.get("w", 0), cb.get("h", 0), cb.get("red_in", 0), cb.get("gray_in", 0))
        else:
            cast_txt = "заброс: нет (rows=%d w=%d h=%d red=%d gray=%d run=%d)" % (
                cb.get("rows_max", 0), cb.get("w", 0), cb.get("h", 0),
                cb.get("red_in", 0), cb.get("gray_in", 0), cb.get("run", 0))
        edit_txt = (" · ПРАВКА ВКЛ: крестик=двигать, углы=размер, колесо=масштаб"
                    if self.edit else " · правка выкл (кнопка «Редактировать»)")
        self.reg_lab.configure(text="фон %dx%d · актив %s · зум %.2f · %s%s"
                               % (w, h, ("%dx%d" % (reg["width"], reg["height"])) if reg else "—",
                                  z, cast_txt, edit_txt if mode == "scan" else ""))
        name = STATE_RU.get(st, st)
        if r:
            self.info.configure(text="%s · n=%d total=%d blob=%d · grab %.1f + анализ %.1f мс"
                                % (name, r["n"], r["total"], r["blob"], loop.grab_ms, loop.analyze_ms))
        else:
            self.info.configure(text="%s · красного нет в активной зоне · кадр %.1f мс"
                                % (name, loop.work_ms))
    def close(self):
        self.cfg["windows"]["preview"] = self.geometry()
        self.app.save_soon(); self.app.preview = None
        self.destroy()
