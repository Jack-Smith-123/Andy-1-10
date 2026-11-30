"""OLIVER-PREVIEW v1: отладочное окно. ПОДРОБНО слева сверху, fps справа сверху.
Само не захватывает: показывает последний кадр из рабочего потока.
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
        self.title("Oliver-1 — Превью")
        self.geometry(self.cfg["windows"].get("preview", "+820+430"))
        self.protocol("WM_DELETE_WINDOW", self.close)
        top = ttk.Frame(self)
        top.pack(fill="x", padx=6, pady=4)
        self.detail = tk.BooleanVar(value=bool(self.cfg["preview"].get("detail", True)))
        ttk.Checkbutton(top, text="ПОДРОБНО", variable=self.detail,
                        command=self.on_detail).pack(side="left")
        self.fps_lab = ttk.Label(top, text="— fps", style="Status.TLabel")
        self.fps_lab.pack(side="right")
        self.info = ttk.Label(self, text="захват выключен", style="Dim.TLabel")
        self.info.pack(fill="x", padx=6)
        self.canvas = tk.Canvas(self, width=400, height=320, highlightthickness=0, bd=0)
        self.canvas.pack(padx=6, pady=(2, 6))
        self._img = None
        self._last_t = None
        themes.paint(self, self.cfg)

    def on_detail(self):
        self.cfg["preview"]["detail"] = bool(self.detail.get())
        self.app.save_soon()

    def show(self, item, loop):
        self.fps_lab.configure(text="%.1f fps" % loop.fps)
        if item is None:
            return
        t_ms, r, im, st = item
        if self._last_t == t_ms:
            return
        self._last_t = t_ms
        z = max(1, int(self.cfg["preview"].get("zoom", 2)))
        w, h = im.size
        self._img = to_tk(im.resize((w * z, h * z), Image.NEAREST))
        c = self.canvas
        c.configure(width=w * z, height=h * z)
        c.delete("all")
        c.create_image(0, 0, image=self._img, anchor="nw")
        if r and self.detail.get():
            x0, y0, x1, y1 = r["box"]
            c.create_rectangle(x0 * z, y0 * z, (x1 + 1) * z, (y1 + 1) * z,
                               outline=P["clay"])
            rx0, ry0, rx1, ry1 = r["roi"]
            c.create_rectangle(rx0 * z, ry0 * z, rx1 * z, ry1 * z, outline=P["accent"])
            cx, by = r["cx"] * z + z // 2, r["by"] * z + z // 2
            c.create_line(cx - 7, by, cx + 7, by, fill=P["sand"])
            c.create_line(cx, by - 7, cx, by + 7, fill=P["sand"])
        name = STATE_RU.get(st, st)
        if r:
            self.info.configure(text="%s · n=%d total=%d blob=%d · grab %.1f + анализ %.1f мс"
                                % (name, r["n"], r["total"], r["blob"],
                                   loop.grab_ms, loop.analyze_ms))
        else:
            self.info.configure(text="%s · красного нет · кадр %.1f мс" % (name, loop.work_ms))

    def close(self):
        self.cfg["windows"]["preview"] = self.geometry()
        self.app.save_soon()
        self.app.preview = None
        self.destroy()
