"""OLIVER-RAY-EDITOR v1: отдельное окно калибровки коридора поиска.
Жёлтый луч = центр окна игры -> живой курсор (как при прицеливании).
Коридор ПРИВЯЗАН к лучу; редактируются только длина (d0/d1) и ширина.
Тяни: дальний торец -> d1, ближний торец -> d0, боковые грани/колесо -> ширина.
Пишет cfg.ray; цикл и превью подхватывают сразу. Не трогает превью.
"""
import time
import tkinter as tk
from tkinter import ttk
from PIL import Image
from app import gamewin, ray
from vision.capture import Capture
from ui.image import to_tk
from ui.tokens import P
class RayEditor(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app; self.cfg = app.cfg
        self.title("Oliver-1 — Редактор коридора (луч)")
        self.geometry("720x560+620+40")
        self.protocol("WM_DELETE_WINDOW", self.close)
        top = ttk.Frame(self); top.pack(fill="x", padx=6, pady=4)
        ttk.Label(top, text="тяни торцы = длина · бока/колесо = ширина",
                  style="Dim.TLabel").pack(side="left")
        self.lab = ttk.Label(top, text="", style="Status.TLabel"); self.lab.pack(side="right")
        self.canvas = tk.Canvas(self, bg=P["deep"], highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True, padx=6, pady=(2, 6))
        self.canvas.bind("<ButtonPress-1>", self._down)
        self.canvas.bind("<B1-Motion>", self._move)
        self.canvas.bind("<ButtonRelease-1>", self._up)
        self.canvas.bind("<MouseWheel>", self._wheel)
        self._drag = None; self._img = None
        self._z = 1.0; self._px0 = 0; self._py0 = 0; self._reg = None; self._g = None
        self._cap = Capture(); self._mon = self._cap.open()
        self._gw = gamewin.GameWin(self.cfg)
        from act import xstate
        self._xr = xstate.XRead()
        self.after(60, self._tick)
    def _gx(self, X): return self._reg["left"] + (X - self._px0) / self._z
    def _gy(self, Y): return self._reg["top"] + (Y - self._py0) / self._z
    def _cx(self, x): return self._px0 + (x - self._reg["left"]) * self._z
    def _cy(self, y): return self._py0 + (y - self._reg["top"]) * self._z
    def _handles(self):
        g = self._g
        if not g: return {}
        ux, uy = g["ux"], g["uy"]; nx, ny = -uy, ux
        d0, d1, w = g["d0"], g["d1"], g["width"]
        mid = (d0 + d1) / 2.0
        return {
            "d0": (g["cx"] + ux * d0, g["cy"] + uy * d0),
            "d1": (g["cx"] + ux * d1, g["cy"] + uy * d1),
            "w+": (g["cx"] + ux * mid + nx * w / 2, g["cy"] + uy * mid + ny * w / 2),
            "w-": (g["cx"] + ux * mid - nx * w / 2, g["cy"] + uy * mid - ny * w / 2),
        }
    def _down(self, e):
        if not self._g: return
        for name, (x, y) in self._handles().items():
            if abs(self._cx(x) - e.x) <= 10 and abs(self._cy(y) - e.y) <= 10:
                self._drag = name; return
        self._drag = None
    def _up(self, e):
        self._drag = None
    def _move(self, e):
        if not self._drag or not self._g: return
        g = self._g; r = self.cfg.setdefault("ray", {})
        gx, gy = self._gx(e.x), self._gy(e.y)
        vx, vy = gx - g["cx"], gy - g["cy"]
        along = vx * g["ux"] + vy * g["uy"]
        perp = abs(-vx * g["uy"] + vy * g["ux"])
        if self._drag == "d0":
            r["d0"] = int(max(0, min(along, r.get("d1", 420) - 20)))
        elif self._drag == "d1":
            r["d1"] = int(max(r.get("d0", 60) + 20, min(along, 1500)))
        else:
            r["width"] = int(max(10, min(2 * perp, 600)))
        self.app.save_soon(); self._lab()
    def _wheel(self, e):
        r = self.cfg.setdefault("ray", {})
        f = 1.1 if e.delta > 0 else 0.9
        r["width"] = int(max(10, min(r.get("width", 120) * f, 600)))
        self.app.save_soon(); self._lab()
    def _lab(self):
        r = self.cfg.get("ray", {})
        self.lab.configure(text="d0=%d d1=%d ширина=%d"
                           % (r.get("d0", 60), r.get("d1", 420), r.get("width", 120)))
    def _tick(self):
        try:
            self._frame()
        except Exception as ex:
            self.lab.configure(text="ошибка: %s" % ex)
        self.after(120, self._tick)
    def _frame(self):
        mon = [int(self._mon["width"]), int(self._mon["height"])]
        reg = self._gw.region(mon)
        if reg is None:
            self.lab.configure(text="окно игры не найдено — запусти Albion"); return
        self._reg = reg
        ptr = self._xr.pointer()
        self._g = ray.solve(self.cfg, mon, ptr, self._gw.get())
        im = self._cap.grab(reg)
        w, h = im.size
        c = self.canvas
        cw = max(80, c.winfo_width()); ch = max(80, c.winfo_height())
        z = max(0.05, min(cw / float(w), ch / float(h)))
        nw, nh = max(1, int(w * z)), max(1, int(h * z))
        self._img = to_tk(im.resize((nw, nh), Image.BILINEAR))
        self._z = z; self._px0 = (cw - nw) // 2; self._py0 = (ch - nh) // 2
        c.delete("all")
        c.create_image(self._px0, self._py0, image=self._img, anchor="nw")
        g = self._g
        if g:
            rc = self.cfg["preview"].get("ray_color", "#ffd24a")
            zc = self.cfg["preview"].get("zone_color", "#8fc9a9")
            pts = []
            for x, y in g["pts"]:
                pts.extend([self._cx(x), self._cy(y)])
            c.create_polygon(*pts, outline=zc, fill="", width=2)
            c.create_line(self._cx(g["cx"]), self._cy(g["cy"]),
                          self._cx(g["px"]), self._cy(g["py"]),
                          fill=rc, width=2, dash=(6, 3))
            for name, (x, y) in self._handles().items():
                X, Y = self._cx(x), self._cy(y)
                col = "#ff8c1a" if name in ("d0", "d1") else "#8fc9a9"
                c.create_rectangle(X - 5, Y - 5, X + 5, Y + 5, outline=col, width=2)
        self._lab()
    def close(self):
        try: self._cap.sct.close()
        except Exception: pass
        try: self._xr.close()
        except Exception: pass
        self.app.ray_editor = None
        self.destroy()
