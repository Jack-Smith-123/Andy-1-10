"""OLIVER-PREVIEW v6: всегда ПОЛНОЕ окно игры, авто-масштаб под окно превью.
Бот анализирует маленький ROI (экономия), превью показывает весь кадр:
фон обновляется редко, активная зона (поплавок/мини-игра) вставляется живьём
и обводится оранжевой рамкой. Масштаб следует за размером окна (resize).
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


class Preview(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app; self.cfg = app.cfg
        self.title("Oliver-1 — Превью (всё окно игры)")
        self.geometry(self.cfg["windows"].get("preview", "760x600+660+40"))
        self.minsize(360, 300)
        self.protocol("WM_DELETE_WINDOW", self.close)
        top = ttk.Frame(self); top.pack(fill="x", padx=6, pady=4)
        self.detail = tk.BooleanVar(value=bool(self.cfg["preview"].get("detail", True)))
        ttk.Checkbutton(top, text="ПОДРОБНО", variable=self.detail,
                        command=self.on_detail).pack(side="left")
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
        self._img = None; self._last_t = None; self._last = None
        themes.paint(self, self.cfg)

    def on_detail(self):
        self.cfg["preview"]["detail"] = bool(self.detail.get()); self.app.save_soon()

    def _on_resize(self, e):
        if self._last is not None:
            self._render(*self._last)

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
            cxp, cyp = px0 + (g["px"] - b_reg["left"]) * z, py0 + (g["py"] - b_reg["top"]) * z
            c.create_oval(cxp - 6, cyp - 6, cxp + 6, cyp + 6, outline=rc, width=2)
        cb = getattr(loop, "_cast_bar", None)
        if cb and cb.get("found") and mode == "scan" and base is not None:
            bx0 = px0 + (cb["x0"] - b_reg["left"]) * z; by0 = py0 + (cb["y0"] - b_reg["top"]) * z
            bx1 = px0 + (cb["x1"] - b_reg["left"]) * z; by1 = py0 + (cb["y1"] - b_reg["top"]) * z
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
        self.reg_lab.configure(text="фон %dx%d · актив %s · зум %.2f (авто под окно)"
                               % (w, h, ("%dx%d" % (reg["width"], reg["height"])) if reg else "—", z))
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
