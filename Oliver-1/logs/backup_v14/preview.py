"""OLIVER-PREVIEW v3.1: показывает РОВНО тот кадр, который анализирует бот.
Само ничего не захватывает и не решает. Масштаб вписывается в fit_w,
чтобы окно игры целиком влезло на экран (уменьшение — BILINEAR).
"""
import tkinter as tk
from tkinter import ttk
from PIL import Image
from ui import themes
from ui.image import to_tk
from ui.tokens import P

STATE_RU = {"calm": "покой", "bite": "под водой",
            "lost": "ПОТЕРЯ ЯКОРЯ", "noise": "мелкий якорь"}


class Preview(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.cfg = app.cfg
        self.title("Oliver-1 — Превью (как видит бот)")
        self.geometry(self.cfg["windows"].get("preview", "+660+40"))
        self.protocol("WM_DELETE_WINDOW", self.close)
        top = ttk.Frame(self)
        top.pack(fill="x", padx=6, pady=4)
        self.detail = tk.BooleanVar(value=bool(self.cfg["preview"].get("detail", True)))
        ttk.Checkbutton(top, text="ПОДРОБНО", variable=self.detail,
                        command=self.on_detail).pack(side="left")
        self.fps_lab = ttk.Label(top, text="— fps", style="Status.TLabel")
        self.fps_lab.pack(side="right")
        self.reg_lab = ttk.Label(self, text="", style="Dim.TLabel")
        self.reg_lab.pack(fill="x", padx=6)
        self.info = ttk.Label(self, text="захват выключен", style="Dim.TLabel")
        self.info.pack(fill="x", padx=6)
        self.canvas = tk.Canvas(self, width=640, height=480, highlightthickness=0, bd=0)
        self.canvas.pack(padx=6, pady=(2, 6))
        self._img = None
        self._last_t = None
        themes.paint(self, self.cfg)

    def on_detail(self):
        self.cfg["preview"]["detail"] = bool(self.detail.get())
        self.app.save_soon()

    def show(self, item, loop):
        self.fps_lab.configure(text="%.1f fps" % loop.fps)
        reg = getattr(loop, "reg_now", None)
        src = self.cfg["screen"].get("source", "window")
        if reg:
            self.reg_lab.configure(text="фокус: %s · %d fps · кадр %d×%d +%d+%d"
                                   % (getattr(loop, "mode", "?"), getattr(loop, "fps_now", 0), reg["width"], reg["height"],
                                      reg["left"], reg["top"]))
        if item is None:
            return
        t_ms, r, im, st = item
        if self._last_t == t_ms:
            return
        self._last_t = t_ms
        w, h = im.size
        fit = max(160, int(self.cfg["preview"].get("fit_w", 640)))
        cap_z = max(1, int(self.cfg["preview"].get("zoom", 2)))
        z = max(0.15, min(float(cap_z), fit / float(max(1, w))))
        nw, nh = max(1, int(w * z)), max(1, int(h * z))
        self._img = to_tk(im.resize((nw, nh),
                                    Image.NEAREST if z >= 1 else Image.BILINEAR))
        c = self.canvas
        c.configure(width=nw, height=nh)
        c.delete("all")
        c.create_image(0, 0, image=self._img, anchor="nw")
        g = getattr(loop, "geom", None)
        if g and self.cfg["preview"].get("show_ray", True):
            ox, oy = g["reg"]["left"], g["reg"]["top"]
            rc = self.cfg["preview"].get("ray_color", "#d9b26a")
            zc = self.cfg["preview"].get("zone_color", "#8fc9a9")
            pts = []
            for x, y in g["pts"]:
                pts.extend([(x - ox) * z, (y - oy) * z])
            c.create_polygon(*pts, outline=zc, fill="", width=2)
            c.create_line((g["cx"] - ox) * z, (g["cy"] - oy) * z,
                          (g["px"] - ox) * z, (g["py"] - oy) * z,
                          fill=rc, width=1, dash=(5, 3))
        if r and self.detail.get():
            x0, y0, x1, y1 = r["box"]
            c.create_rectangle(x0 * z, y0 * z, (x1 + 1) * z, (y1 + 1) * z,
                               outline=P["clay"], width=2)
            rx0, ry0, rx1, ry1 = r["roi"]
            c.create_rectangle(rx0 * z, ry0 * z, rx1 * z, ry1 * z,
                               outline=P["accent"])
            cx, by = r["cx"] * z + z / 2.0, r["by"] * z + z / 2.0
            c.create_line(cx - 9, by, cx + 9, by, fill=P["sand"], width=2)
            c.create_line(cx, by - 9, cx, by + 9, fill=P["sand"], width=2)
        name = STATE_RU.get(st, st)
        if r:
            self.info.configure(text="%s · n=%d total=%d blob=%d · grab %.1f + анализ %.1f мс · зум %.2f"
                                % (name, r["n"], r["total"], r["blob"],
                                   loop.grab_ms, loop.analyze_ms, z))
        else:
            self.info.configure(text="%s · красного нет · кадр %.1f мс · зум %.2f"
                                % (name, loop.work_ms, z))

    def close(self):
        self.cfg["windows"]["preview"] = self.geometry()
        self.app.save_soon()
        self.app.preview = None
        self.destroy()
