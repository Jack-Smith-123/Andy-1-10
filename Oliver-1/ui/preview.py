"""OLIVER-PREVIEW v10.1: редактируемые рамки заброса/поиска/мини + выбор крестиком.
Крестик в центре каждой рамки: КЛИК = выбрать рамку для правки, ТЯНУТЬ = двигать центр.
Центр коридора поиска ездит ТОЛЬКО вдоль жёлтого луча; заброс/мини — свободно.
Углы/торцы АКТИВНОЙ рамки тянут размер; колесо = размер активной рамки.
Курсор голубой, цвета из конфига. Правка только когда «Редактировать» ВКЛ.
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
SEL_RU = {"cast": "ЗАБРОС", "ray": "ПОИСК", "mini": "МИНИ"}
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
        self.sel_lab = ttk.Label(top, text="", style="Status.TLabel")
        self.sel_lab.pack(side="left", padx=8)
        self.mode_lab = ttk.Label(top, text="scan", style="Status.TLabel")
        self.mode_lab.pack(side="left", padx=6)
        self.fps_lab = ttk.Label(top, text="— fps", style="Status.TLabel")
        self.fps_lab.pack(side="right")
        self.reg_lab = ttk.Label(self, text="", style="Dim.TLabel"); self.reg_lab.pack(fill="x", padx=6)
        self.info = ttk.Label(self, text="захват выключен", style="Dim.TLabel"); self.info.pack(fill="x", padx=6)
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0, bg=P.get("deep", "#0e1116"))
        self.canvas.pack(fill="both", expand=True, padx=6, pady=(2, 6))
        self.canvas.bind("<Configure>", lambda e: self._rerender())
        self.canvas.bind("<ButtonPress-1>", self._down)
        self.canvas.bind("<B1-Motion>", self._move)
        self.canvas.bind("<ButtonRelease-1>", self._up)
        for seq in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
            self.canvas.bind(seq, self._wheel)
        self._img = None; self._last_t = None; self._last = None
        self._cg = None; self._handles = {}; self._drag = None
        self.edit = False; self.sel = "cast"
        themes.paint(self, self.cfg)
        self._paint_edit()
    def on_detail(self):
        self.cfg["preview"]["detail"] = bool(self.detail.get()); self.app.save_soon()
    def toggle_edit(self):
        self.edit = not self.edit; self._drag = None
        self._paint_edit(); self._rerender()
        ctx = getattr(self.app, "ctx", None)
        if ctx: ctx.log("ui", "превью: правка %s · активна рамка %s"
                        % ("ВКЛ" if self.edit else "ВЫКЛ", SEL_RU.get(self.sel, self.sel)),
                        "ok" if self.edit else "dim")
    def _paint_edit(self):
        try:
            self.b_edit.configure(text="✎ Редактирование ВКЛ" if self.edit else "✎ Редактировать",
                                  style="Stop.TButton" if self.edit else "TButton")
            self.sel_lab.configure(text="рамка: %s" % SEL_RU.get(self.sel, self.sel))
        except tk.TclError:
            pass
    def _rerender(self):
        if self._last is not None: self._render(*self._last)
    def _frac(self, ex, ey):
        if not self._cg: return None
        z, px0, py0, br = self._cg
        if z <= 0: return None
        return ((ex - px0) / z / float(br["width"]), (ey - py0) / z / float(br["height"]))
    def _game(self, ex, ey):
        if not self._cg: return None
        z, px0, py0, br = self._cg
        return (br["left"] + (ex - px0) / z, br["top"] + (ey - py0) / z)
    def _X(self, x): return self._cg[1] + (x - self._cg[3]["left"]) * self._cg[0]
    def _Y(self, y): return self._cg[2] + (y - self._cg[3]["top"]) * self._cg[0]
    def _rect(self, t):
        if t == "cast":
            c = self.cfg.setdefault("cast", {})
            return [c.get("roi_x0", .39), c.get("roi_y0", .69), c.get("roi_x1", .60), c.get("roi_y1", .75)]
        m = self.cfg.setdefault("preview", {}).setdefault("mini_roi", {"x0": .35, "y0": .6, "x1": .7, "y1": .8})
        return [m["x0"], m["y0"], m["x1"], m["y1"]]
    def _write_rect(self, t, r):
        r = [round(v, 3) for v in r]
        if t == "cast":
            c = self.cfg["cast"]; c["roi_x0"], c["roi_y0"], c["roi_x1"], c["roi_y1"] = r
        else:
            m = self.cfg["preview"]["mini_roi"]; m["x0"], m["y0"], m["x1"], m["y1"] = r
        self.app.save_soon()
    def _ray(self):
        return getattr(self.app.loop, "geom", None)
    def _hit(self, ex, ey):
        if not self.edit: return None
        for (t, k), (X, Y) in self._handles.items():
            if t == self.sel and k != "c" and (ex - X) ** 2 + (ey - Y) ** 2 <= 100:
                return (t, k)
        for (t, k), (X, Y) in self._handles.items():
            if k == "c" and (ex - X) ** 2 + (ey - Y) ** 2 <= 121:
                return (t, "c")
        return None
    def _down(self, e):
        if getattr(self.app.loop, "mode", "scan") != "scan": return
        h = self._hit(e.x, e.y)
        if not h: self._drag = None; return
        t, k = h
        g = self._ray()
        orig = self._rect(t) if t != "ray" else (None if not g else (g["d0"], g["d1"], g["width"]))
        f = self._frac(e.x, e.y); gm = self._game(e.x, e.y)
        self._drag = {"t": t, "k": k, "fx": f[0] if f else 0, "fy": f[1] if f else 0,
                      "gx": gm[0] if gm else 0, "gy": gm[1] if gm else 0,
                      "orig": orig, "moved": False, "pend": t if k == "c" else None,
                      "sx": e.x, "sy": e.y}
    def _move(self, e):
        d = self._drag
        if not d: return
        if abs(e.x - d["sx"]) + abs(e.y - d["sy"]) > 3: d["moved"] = True
        if not d["moved"]: return
        t, k = d["t"], d["k"]
        if t == "ray":
            g = self._ray()
            if not g: return
            gm = self._game(e.x, e.y)
            if not gm: return
            vx, vy = gm[0] - g["cx"], gm[1] - g["cy"]
            along = vx * g["ux"] + vy * g["uy"]; perp = abs(-vx * g["uy"] + vy * g["ux"])
            r = self.cfg.setdefault("ray", {})
            d0, d1, w = d["orig"]
            if k == "c":
                L = d1 - d0; m = max(L / 2, along)
                r["d0"] = int(max(0, m - L / 2)); r["d1"] = int(r["d0"] + L)
            elif k == "d0": r["d0"] = int(max(0, min(along, d1 - 20)))
            elif k == "d1": r["d1"] = int(max(d0 + 20, min(along, 1500)))
            else: r["width"] = int(max(10, min(2 * perp, 600)))
            self.app.save_soon(); self._rerender(); return
        f = self._frac(e.x, e.y)
        if not f: return
        fx = min(1, max(0, f[0])); fy = min(1, max(0, f[1]))
        o = d["orig"]
        if k == "c":
            w = o[2] - o[0]; h = o[3] - o[1]
            x0 = min(max(0, o[0] + fx - d["fx"]), 1 - w); y0 = min(max(0, o[1] + fy - d["fy"]), 1 - h)
            self._write_rect(t, [x0, y0, x0 + w, y0 + h])
        else:
            opp = {"nw": (o[2], o[3]), "ne": (o[0], o[3]), "sw": (o[2], o[1]), "se": (o[0], o[1])}[k]
            x0, x1 = sorted((fx, opp[0])); y0, y1 = sorted((fy, opp[1]))
            if x1 - x0 < .02: x0, x1 = (max(0, x1 - .02), x1) if fx < opp[0] else (x0, min(1, x0 + .02))
            if y1 - y0 < .02: y0, y1 = (max(0, y1 - .02), y1) if fy < opp[1] else (y0, min(1, y0 + .02))
            self._write_rect(t, [x0, y0, x1, y1])
        self._rerender()
    def _up(self, e):
        d = self._drag
        if d and d.get("pend") and not d["moved"]:
            self.sel = d["pend"]; self._paint_edit()
        self._drag = None; self._rerender()
    def _wheel(self, e):
        if not self.edit or getattr(self.app.loop, "mode", "scan") != "scan": return None
        up = (getattr(e, "num", 0) == 4) or (getattr(e, "delta", 0) > 0)
        f = 1.1 if up else 1 / 1.1
        if self.sel == "ray":
            r = self.cfg.setdefault("ray", {})
            r["width"] = int(max(10, min(r.get("width", 120) * f, 600)))
        else:
            x0, y0, x1, y1 = self._rect(self.sel)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            w = min(1, max(.02, (x1 - x0) * f)); h = min(1, max(.02, (y1 - y0) * f))
            nx = min(max(0, cx - w / 2), 1 - w); ny = min(max(0, cy - h / 2), 1 - h)
            self._write_rect(self.sel, [nx, ny, nx + w, ny + h])
        self.app.save_soon(); self._rerender(); return "break"
    def show(self, item, loop):
        self.fps_lab.configure(text="%.1f fps" % loop.fps)
        mode = getattr(loop, "mode", "scan"); cs = getattr(loop, "cast_state", "")
        self.mode_lab.configure(text=MODE_RU.get(mode, mode) + (" · %s" % cs if mode == "scan" and cs else ""))
        if item is None: return
        t_ms, r, im, st = item
        if self._last_t == t_ms: return
        self._last_t = t_ms
        reg = getattr(loop, "reg_now", None); base = getattr(loop, "pv_base", None)
        self._last = (r, im, st, reg, base, mode, loop)
        self._render(r, im, st, reg, base, mode, loop)
    def _cross(self, c, X, Y, col, hot):
        c.create_line(X - 8, Y, X + 8, Y, fill=col, width=2)
        c.create_line(X, Y - 8, X, Y + 8, fill=col, width=2)
        if hot: c.create_oval(X - 10, Y - 10, X + 10, Y + 10, outline=col, width=1)
    def _render(self, r, im, st, reg, base, mode, loop):
        b_im, b_reg = base if base is not None else (im, reg)
        if b_im is None or b_reg is None: return
        ox = oy = 0; frame = b_im
        if mode != "scan" and reg is not None and base is not None:
            ox = int(reg["left"]) - int(b_reg["left"]); oy = int(reg["top"]) - int(b_reg["top"])
            if 0 <= ox and 0 <= oy and ox + im.width <= b_im.width and oy + im.height <= b_im.height:
                frame = b_im.copy(); frame.paste(im, (ox, oy))
        w, h = frame.size; c = self.canvas
        cw = max(80, c.winfo_width()); ch = max(80, c.winfo_height())
        z = max(.05, min(cw / float(w), ch / float(h)))
        nw, nh = max(1, int(w * z)), max(1, int(h * z))
        self._img = to_tk(frame.resize((nw, nh), Image.NEAREST if z >= 1 else Image.BILINEAR))
        c.delete("all")
        px0 = (cw - nw) // 2; py0 = (ch - nh) // 2
        c.create_image(px0, py0, image=self._img, anchor="nw")
        self._cg = (z, px0, py0, b_reg); self._handles = {}
        pv = self.cfg["preview"]
        g = getattr(loop, "geom", None)
        if mode == "scan":
            if g and pv.get("show_ray", True):
                rc = pv.get("ray_color", "#ffd24a"); zc = pv.get("zone_color", "#8fc9a9")
                pts = []
                for x, y in g["pts"]: pts.extend([self._X(x), self._Y(y)])
                c.create_polygon(*pts, outline=zc, fill="", width=2)
                c.create_line(self._X(g["cx"]), self._Y(g["cy"]), self._X(g["px"]), self._Y(g["py"]),
                              fill=rc, width=2, dash=(6, 3))
                m = (g["d0"] + g["d1"]) / 2
                UX, UY = g["cx"] + g["ux"] * m, g["cy"] + g["uy"] * m
                hot = self.edit and self.sel == "ray"
                self._cross(c, self._X(UX), self._Y(UY), zc, hot)
                self._handles[("ray", "c")] = (self._X(UX), self._Y(UY))
                if hot:
                    nx, ny = -g["uy"], g["ux"]; hh = g["width"] / 2
                    for k, dx, dy in (("d0", g["d0"], 0), ("d1", g["d1"], 0),
                                      ("w+", m, hh), ("w-", m, -hh)):
                        X = self._X(g["cx"] + g["ux"] * dx + nx * dy)
                        Y = self._Y(g["cy"] + g["uy"] * dx + ny * dy)
                        c.create_rectangle(X - 5, Y - 5, X + 5, Y + 5, outline=zc, width=2)
                        self._handles[("ray", k)] = (X, Y)
            for t, key in (("cast", "cast_color"), ("mini", "mini_color")):
                if t == "cast" and not pv.get("show_cast", True): continue
                col = pv.get(key, "#ff5ce1" if t == "cast" else "#7ee787")
                x0, y0, x1, y1 = self._rect(t)
                X0, Y0 = self._X(b_reg["left"] + x0 * b_reg["width"]), self._Y(b_reg["top"] + y0 * b_reg["height"])
                X1, Y1 = self._X(b_reg["left"] + x1 * b_reg["width"]), self._Y(b_reg["top"] + y1 * b_reg["height"])
                hot = self.edit and self.sel == t
                c.create_rectangle(X0, Y0, X1, Y1, outline=col, width=2, dash=() if hot else (4, 2))
                c.create_text(X0 + 2, max(10, Y0 - 8), anchor="w", fill=col,
                              font=("DejaVu Sans Mono", 9, "bold"),
                              text=("ROI " + SEL_RU[t]) + (" · ПРАВКА" if hot else ""))
                CX, CY = (X0 + X1) / 2, (Y0 + Y1) / 2
                self._cross(c, CX, CY, col, hot)
                self._handles[(t, "c")] = (CX, CY)
                if hot:
                    for k, X, Y in (("nw", X0, Y0), ("ne", X1, Y0), ("sw", X0, Y1), ("se", X1, Y1)):
                        c.create_oval(X - 5, Y - 5, X + 5, Y + 5, fill=P.get("deep", "#0e1116"), outline=col, width=2)
                        self._handles[(t, k)] = (X, Y)
            cur = (g["px"], g["py"]) if g else getattr(loop, "_last_ptr", None)
            if cur:
                cc = pv.get("cursor_color", "#4fc3f7")
                X, Y = self._X(cur[0]), self._Y(cur[1])
                c.create_oval(X - 6, Y - 6, X + 6, Y + 6, outline=cc, width=2)
                c.create_line(X - 9, Y, X + 9, Y, fill=cc, width=1)
                c.create_line(X, Y - 9, X, Y + 9, fill=cc, width=1)
            cb = getattr(loop, "_cast_bar", None)
            if cb and cb.get("found") and "x0" in cb:
                ca = self.cfg.get("cast", {})
                rx0 = self._X(b_reg["left"] + ca.get("roi_x0", 0) * b_reg["width"])
                rx1 = self._X(b_reg["left"] + ca.get("roi_x1", 1) * b_reg["width"])
                ry0 = self._Y(b_reg["top"] + ca.get("roi_y0", 0) * b_reg["height"])
                ry1 = self._Y(b_reg["top"] + ca.get("roi_y1", 1) * b_reg["height"])
                bx0, by0 = self._X(cb["x0"]), self._Y(cb["y0"])
                bx1, by1 = self._X(cb["x1"]), self._Y(cb["y1"])
                if bx0 < rx1 and bx1 > rx0 and by0 < ry1 and by1 > ry0:
                    bc = pv.get("cast_box_color", "#ff4040")
                    c.create_rectangle(bx0, by0, bx1, by1, outline=bc, width=2)
                    c.create_text(bx0, max(10, by0 - 8), anchor="w", fill=bc,
                                  font=("DejaVu Sans Mono", 9, "bold"), text="ЗАБРОС")
        if mode != "scan" and reg is not None:
            ac = pv.get("active_color", "#ff8c1a")
            x0, y0 = px0 + ox * z, py0 + oy * z
            c.create_rectangle(x0, y0, x0 + reg["width"] * z, y0 + reg["height"] * z, outline=ac, width=3)
            c.create_text(x0 + 2, max(10, y0 - 10), anchor="w", fill=ac,
                          font=("DejaVu Sans Mono", 9, "bold"),
                          text="%s %dx%d" % (mode.upper(), reg["width"], reg["height"]))
        if r and self.detail.get() and reg is not None:
            ax, ay = px0 + ox * z, py0 + oy * z
            x0, y0, x1, y1 = r["box"]
            c.create_rectangle(ax + x0 * z, ay + y0 * z, ax + (x1 + 1) * z, ay + (y1 + 1) * z,
                               outline=pv.get("det_box", P.get("clay", "#c96a4a")), width=2)
            rx0, ry0, rx1, ry1 = r["roi"]
            c.create_rectangle(ax + rx0 * z, ay + ry0 * z, ax + rx1 * z, ay + ry1 * z,
                               outline=pv.get("det_roi", P.get("accent", "#5aa0d6")))
            cx, by = ax + r["cx"] * z + z / 2, ay + r["by"] * z + z / 2
            c.create_line(cx - 9, by, cx + 9, by, fill=pv.get("det_cross", P.get("sand", "#d9b26a")), width=2)
            c.create_line(cx, by - 9, cx, by + 9, fill=pv.get("det_cross", P.get("sand", "#d9b26a")), width=2)
        cb = getattr(loop, "_cast_bar", None) or {}
        cast_txt = ("заброс: НАЙДЕН w=%d h=%d" % (cb.get("w", 0), cb.get("h", 0))) if cb.get("found") else \
                   ("заброс: нет (rows=%d w=%d h=%d red=%d gray=%d run=%d)"
                    % (cb.get("rows_max", 0), cb.get("w", 0), cb.get("h", 0),
                       cb.get("red_in", 0), cb.get("gray_in", 0), cb.get("run", 0)))
        self.reg_lab.configure(text="фон %dx%d · зум %.2f · %s · правка %s · рамка %s"
                               % (w, h, z, cast_txt, "ВКЛ" if self.edit else "выкл", SEL_RU.get(self.sel, self.sel)))
        name = STATE_RU.get(st, st)
        if r:
            self.info.configure(text="%s · n=%d total=%d blob=%d · grab %.1f + анализ %.1f мс"
                                % (name, r["n"], r["total"], r["blob"], loop.grab_ms, loop.analyze_ms))
        else:
            self.info.configure(text="%s · красного нет в активной зоне · кадр %.1f мс" % (name, loop.work_ms))
    def close(self):
        self.cfg["windows"]["preview"] = self.geometry()
        self.app.save_soon(); self.app.preview = None
        self.destroy()
