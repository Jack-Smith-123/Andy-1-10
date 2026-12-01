"""OLIVER-PREVIEW v12 «ЗРЕНИЕ БОТА»: живой кадр, оверлеи, редактируемые рамки.
Кадр даёт GUI-Loop, а если он остановлен — app.pvfeed.Feed.
Рамка МИНИ = реальная зона поиска мини-игры; цикл перечитывает её каждый заброс."""
import json
import os
import time
import tkinter as tk
from collections import deque
from PIL import ImageDraw, ImageEnhance, ImageFont
from app.pvfeed import Feed
from ui.image import to_tk
from ui.tokens import P  # PREVIEW-THEME v12
from app import winplace  # PREVIEW-GATE v13
from brain import hunt  # PREVIEW-GATE v13
from vision import legacy, mini

C = {"bg": "#070d14", "surf": "#0e1822", "over": "#14232f", "line": "#22384a",
                    "ink": "#e6f1f7", "dim": "#7d94a3", "bob": "#ff3b5c", "zone": "#35e08a",
                    "track": "#3fa9ff", "ray": "#ffc233", "mini": "#ff5ce1", "cast": "#9d7bff",
                    "ok": "#35e08a", "warn": "#ffc233", "bad": "#ff3b5c", "info": "#3fa9ff"}
DEF = dict(fps=8.0, zoom=1.0, min_n=8.0, trail=40.0, dim=0.25, width=2.0,
                                            det=True, ray=True, roi=True, cur=True, lab=True, grid=False, raw=False)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sync_theme(cfg):  # PREVIEW-THEME v12
    pv = cfg.get('preview') or {}
    C.update({'bg': P.get('bg', '#14171a'), 'surf': P.get('surf', '#1d2126'),
    'over': P.get('line', '#2a3038'), 'line': P.get('line', '#2a3038'),
    'ink': P.get('ink', '#e8e8e8'), 'dim': P.get('muted', '#8a8f98'),
    'accent': P.get('accent', '#8fc9a9'), 'deep': P.get('deep', '#0e1116'),
    'ok': P.get('sage', '#8fc9a9'), 'warn': P.get('sand', '#d9b26a'),
    'bad': P.get('clay', '#d9825f'),
    'bob': pv.get('cast_box_color', '#ff4040'),
    'zone': pv.get('zone_color', '#8fc9a9'),
    'track': pv.get('det_roi', '#5aa0d6'),
    'ray': pv.get('ray_color', '#ffd24a'),
    'mini': pv.get('mini_color', '#7ee787'),
    'cast': pv.get('cast_color', '#ff5ce1'),
    'info': pv.get('cursor_color', '#4fc3f7')})


def _font(sz):
                for p in ("DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"):
                                try:
                                                return ImageFont.truetype(p, int(sz))
                                except Exception:
                                                pass
                return ImageFont.load_default()


class Bar(tk.Canvas):
                def __init__(self, master, cv):
                                super().__init__(master, width=9, bg=C["bg"], highlightthickness=0, bd=0)
                                self.cv = cv
                                self.hot = False
                                self.bind("<Configure>", lambda e: self.paint())
                                self.bind("<Enter>", lambda e: self._hot(True))
                                self.bind("<Leave>", lambda e: self._hot(False))
                                self.bind("<ButtonPress-1>", self.jump)
                                self.bind("<B1-Motion>", self.jump)

                def _hot(self, v):
                                self.hot = v
                                self.paint()

                def paint(self):
                                self.delete("all")
                                h = max(1, self.winfo_height())
                                self.create_rectangle(2, 0, 7, h, fill=C["surf"], outline="")
                                a, b = self.cv.yview()
                                y0 = int(a * h)
                                y1 = max(y0 + 26, int(b * h))
                                self.create_rectangle(2, y0, 7, min(h, y1), fill=C["track"] if self.hot else C["line"], outline="")

                def jump(self, e):
                                a, b = self.cv.yview()
                                f = e.y / float(max(1, self.winfo_height())) - (b - a) / 2.0
                                self.cv.yview_moveto(max(0.0, min(1.0, f)))
                                self.paint()


class Preview(tk.Toplevel):
                def __init__(self, app):
                                super().__init__(app)
                                self.app = app
                                self.cfg = app.cfg
                                _sync_theme(app.cfg)  # PREVIEW-THEME v12
                                self.title("Oliver-2 — Зрение бота")
                                self.geometry(self.cfg.get("windows", {}).get("preview", "1180x760+120+40"))
                                self.minsize(380, 260)  # PREVIEW-THEME v12
                                self.configure(bg=C["bg"])
                                self.protocol("WM_DELETE_WINDOW", self.close)
                                self.view = dict(DEF)
                                self.sel = "mini"
                                self.feed = Feed(self.cfg)
                                self.feed.rate = self.view["fps"]
                                self._det = legacy.params(self.cfg.get("detector") or {})
                                self._im = None
                                self._reg = None
                                self._cands = []
                                self._geom_v = None
                                self._ptr = None
                                self._off = (0, 0)
                                self._prim = []
                                self._cg = None
                                self._img = None
                                self._drag = None
                                self._pan = None
                                self._panx = 0
                                self._pany = 0
                                self._alive = True
                                self._loop_item = None
                                self._src = "поток превью"
                                self._mini_at = 0.0
                                self._mini_txt = "ждём кадр…"
                                self._mini_col = C["dim"]
                                self._mini_ok = False
                                self._sc = {}
                                self._tv = {}
                                self.trail = deque(maxlen=200)
                                self._build()
                                winplace.place(self, self.cfg, "preview")  # PREVIEW-GATE v13
                                self.feed.start()
                                self.after(60, self._tick)

                def _build(self):
                                head = tk.Frame(self, bg=C["surf"])
                                head.pack(fill="x")
                                self.panel = bool((self.cfg.get("preview") or {}).get("panel", False))  # PREVIEW-PANEL v12
                                self.b_detail = tk.Button(head, text="ПОДРОБНО", command=self._toggle_panel,
                                bg=C["over"], fg=C["dim"], relief="flat", bd=0,
                                highlightthickness=0, padx=12, pady=6, cursor="hand2",
                                font=("DejaVu Sans", 9, "bold"))
                                self.b_detail.pack(side="left", padx=(10, 6), pady=8)
                                tk.Label(head, text="ЗРЕНИЕ БОТА", bg=C["surf"], fg=C["ink"],
                                                                    font=("DejaVu Sans", 13, "bold")).pack(side="left", padx=14, pady=10)
                                self.chip = tk.Label(head, text="поток превью", bg=C["over"], fg=C["track"],
                                                                                                                    font=("DejaVu Sans Mono", 9), padx=10, pady=3)
                                self.chip.pack(side="left", padx=6)
                                self.stat = tk.Label(head, text="—", bg=C["surf"], fg=C["dim"], font=("DejaVu Sans Mono", 9))
                                self.stat.pack(side="left", padx=10)
                                tk.Label(head, text="крестик = тащить · углы = размер · колесо = размер рамки · Ctrl+колесо = зум · ПКМ = сдвиг",
                                                                    bg=C["surf"], fg=C["dim"], font=("DejaVu Sans", 8)).pack(side="right", padx=12)
                                body = tk.Frame(self, bg=C["bg"])
                                body.pack(fill="both", expand=True)
                                self.canvas = tk.Canvas(body, bg=C["bg"], highlightthickness=0, bd=0)
                                self.canvas.pack(side="left", fill="both", expand=True, padx=(8, 4), pady=8)
                                rail = tk.Frame(body, bg=C["surf"], width=268)
                                self.rail = rail  # PREVIEW-PANEL v12
                                if self.panel:  # PREVIEW-PANEL v12
                                    rail.pack(side="right", fill="y", padx=(0, 8), pady=8)
                                rail.pack_propagate(False)
                                self.rc = tk.Canvas(rail, bg=C["surf"], highlightthickness=0, bd=0)
                                self.bar = Bar(rail, self.rc)
                                self.bar.pack(side="right", fill="y")
                                self.rc.pack(side="left", fill="both", expand=True)
                                inner = tk.Frame(self.rc, bg=C["surf"])
                                self._rwin = self.rc.create_window((0, 0), window=inner, anchor="nw")
                                inner.bind("<Configure>", lambda e: self.rc.configure(scrollregion=self.rc.bbox("all")))
                                self.rc.bind("<Configure>", lambda e: self.rc.itemconfigure(self._rwin, width=e.width))
                                self.rc.configure(yscrollcommand=lambda a, b: self.bar.paint())
                                self._rail(inner)
                                self._paint_detail()  # PREVIEW-PANEL v12
                                self.canvas.bind("<ButtonPress-1>", self._down)
                                self.canvas.bind("<B1-Motion>", self._move)
                                self.canvas.bind("<ButtonRelease-1>", self._up)
                                self.canvas.bind("<ButtonPress-3>", lambda e: setattr(self, "_pan", (self._panx, e.x, self._pany, e.y)))
                                self.canvas.bind("<B3-Motion>", self._move)
                                self.canvas.bind("<ButtonRelease-3>", lambda e: setattr(self, "_pan", None))
                                self.canvas.bind("<Double-Button-1>", lambda e: self.reset_view())
                                self.canvas.bind("<Configure>", lambda e: self._rerender())
                                for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                                                self.bind(seq, self._wheel)

                def _rail(self, p):
                                tk.Label(p, text="РАМКА ДЛЯ ПРАВКИ", bg=C["surf"], fg=C["dim"],
                                                                    font=("DejaVu Sans", 9, "bold")).pack(anchor="w", padx=10, pady=(10, 4))
                                row = tk.Frame(p, bg=C["surf"])
                                row.pack(fill="x", padx=8)
                                self._fb = {}
                                for kind, name, col in (("cast", "ЗАБРОС", C["cast"]), ("ray", "ПОИСК", C["ray"]), ("mini", "МИНИ", C["mini"])):
                                                b = tk.Button(row, text=name, relief="flat", bd=0, highlightthickness=0,
                                                                                                        font=("DejaVu Sans", 8, "bold"), pady=5, cursor="hand2",
                                                                                                        command=lambda k=kind: self._select(k))
                                                b.pack(side="left", expand=True, fill="x", padx=2)
                                                self._fb[kind] = (b, col)
                                self._paint_sel()
                                self._head(p, "ПОТОК И ВИД")
                                self._slider(p, "fps", "частота, к/с", 2, 20, 1)
                                self._slider(p, "zoom", "зум", 0.3, 3.0, 0.05, "%.2f")
                                self._slider(p, "dim", "затемнение фона", 0.0, 0.8, 0.05, "%.2f")
                                self._slider(p, "width", "толщина линий", 1, 4, 1)
                                self._head(p, "ДЕТЕКТОР")
                                self._slider(p, "min_n", "показывать n от", 0, 80, 1)
                                self._slider(p, "trail", "след якоря, точек", 0, 160, 1)
                                self._head(p, "СЛОИ")
                                self._toggle(p, "det", "якоря детектора", C["bob"])
                                self._toggle(p, "ray", "луч и коридор", C["ray"])
                                self._toggle(p, "roi", "рамки заброса и мини", C["mini"])
                                self._toggle(p, "cur", "курсор", C["info"])
                                self._toggle(p, "lab", "подписи", C["ink"])
                                self._toggle(p, "grid", "сетка 64 px", C["track"])
                                self._toggle(p, "raw", "сырые кандидаты (отладка)", C["warn"])  # PREVIEW-GATE v13
                                self._head(p, "ЧТО ВИДИТ ЧИТАТЕЛЬ МИНИ")
                                self.mlab = tk.Label(p, text="ждём кадр…", bg=C["over"], fg=C["dim"], justify="left",
                                                                                                                    anchor="w", wraplength=232, font=("DejaVu Sans Mono", 9), padx=8, pady=6)
                                self.mlab.pack(fill="x", padx=10)
                                self.rlab = tk.Label(p, text="—", bg=C["surf"], fg=C["dim"], justify="left",
                                                                                                                    anchor="w", wraplength=236, font=("DejaVu Sans Mono", 8))
                                self.rlab.pack(fill="x", padx=10, pady=(6, 2))
                                self._head(p, "ДЕЙСТВИЯ")
                                self._btn(p, "МИНИ ПО ЗАМЕРУ", self.fit_mini, C["mini"])
                                self._btn(p, "СНИМОК ЗРЕНИЯ PNG", self.export_shot, C["track"])
                                self._btn(p, "КРОП РАМКИ МИНИ PNG", self.export_mini, C["zone"])
                                self._btn(p, "РАМКИ ИЗ ЗАВОДСКИХ", self.reset_frames, C["warn"])
                                self._btn(p, "СБРОС ВИДА", self.reset_view, C["dim"])
                                tk.Label(p, text="Рамка МИНИ пишется в config.json и применяется циклом на следующем забросе — перезапуск не нужен.",
                                                                    bg=C["surf"], fg=C["dim"], justify="left", wraplength=236,
                                                                    font=("DejaVu Sans", 8)).pack(anchor="w", padx=10, pady=(10, 16))

                def _head(self, p, t):
                                tk.Label(p, text=t, bg=C["surf"], fg=C["dim"],
                                                                    font=("DejaVu Sans", 9, "bold")).pack(anchor="w", padx=10, pady=(12, 2))

                def _slider(self, p, key, label, lo, hi, res, fmt="%.0f"):
                                row = tk.Frame(p, bg=C["surf"])
                                row.pack(fill="x", padx=10, pady=(4, 0))
                                tk.Label(row, text=label, bg=C["surf"], fg=C["dim"], font=("DejaVu Sans", 9)).pack(side="left")
                                val = tk.Label(row, text=fmt % self.view[key], bg=C["surf"], fg=C["ink"], font=("DejaVu Sans Mono", 9))
                                val.pack(side="right")
                                sc = tk.Scale(p, from_=lo, to=hi, resolution=res, orient="horizontal", showvalue=False,
                                                                                        bg=C["surf"], fg=C["ink"], troughcolor=C["over"], activebackground=C["track"],
                                                                                        highlightthickness=0, bd=0, sliderrelief="flat", width=10)
                                sc.set(self.view[key])
                                sc.pack(fill="x", padx=10)
                                def on(v, k=key, l=val, f=fmt):
                                                self.view[k] = float(v)
                                                l.configure(text=f % float(v))
                                                if k == "fps":
                                                                self.feed.rate = float(v)
                                                self._rerender()
                                sc.configure(command=on)
                                self._sc[key] = (sc, val, fmt)

                def _toggle(self, p, key, label, col):
                                v = tk.BooleanVar(value=bool(self.view[key]))
                                cb = tk.Checkbutton(p, text=label, variable=v, bg=C["surf"], fg=C["ink"], selectcolor=C["over"],
                                                                                                                activebackground=C["surf"], activeforeground=col, highlightthickness=0,
                                                                                                                bd=0, anchor="w", font=("DejaVu Sans", 9),
                                                                                                                command=lambda k=key, var=v: self._set(k, var.get()))
                                cb.pack(fill="x", padx=8, pady=1)
                                self._tv[key] = v

                def _btn(self, p, text, cmd, col):
                                b = tk.Button(p, text=text, command=cmd, bg=C["over"], fg=C["dim"],
                                                                                        activebackground=C["line"], activeforeground=C["ink"], relief="flat", bd=0, highlightthickness=0,
                                                                                        font=("DejaVu Sans", 9), pady=6, cursor="hand2")
                                b.pack(fill="x", padx=10, pady=3)
                                b.bind("<Enter>", lambda e, w=b: w.configure(bg=C["line"], fg=C["ink"]))
                                b.bind("<Leave>", lambda e, w=b: w.configure(bg=C["over"], fg=C["dim"]))

                def _set(self, k, v):
                                self.view[k] = bool(v)
                                self._rerender()

                def _select(self, k):
                                self.sel = k
                                self._paint_sel()
                                self._rerender()

                def _paint_sel(self):
                                for k, (b, col) in self._fb.items():
                                                on = (k == self.sel)
                                                b.configure(bg=C.get("accent", col) if on else C["over"],
                                                                                                fg=C.get("deep", "#0e1116") if on else C["dim"],
                                                                                                activebackground=C.get("accent", col), activeforeground=C.get("deep", "#0e1116"))

                def _paint_detail(self):  # PREVIEW-PANEL v12
                    self.b_detail.configure(text=("ПОДРОБНО ✓" if self.panel else "ПОДРОБНО"),
                    bg=C.get("accent", C["over"]) if self.panel else C["over"],
                    fg=C.get("deep", C["ink"]) if self.panel else C["dim"])

                def _toggle_panel(self):  # PREVIEW-PANEL v12
                    self.panel = not self.panel
                    self.cfg.setdefault("preview", {})["panel"] = bool(self.panel)
                    winplace.place(self, self.cfg, "preview")  # PREVIEW-GATE v13
                    self.app.save_soon()
                    if self.panel:
                        self.rail.pack(side="right", fill="y", padx=(0, 8), pady=8)
                    else:
                        self.rail.pack_forget()
                    self._paint_detail()
                    self._rerender()

                def show(self, item, loop):
                                self._loop_item = item

                def _tick(self):
                                if not self._alive:
                                                return
                                try:
                                                self._step()
                                except Exception as e:
                                                self.stat.configure(text="сбой: %s" % e, fg=C["bad"])
                                self.after(60, self._tick)

                def _step(self):
                                lp = getattr(self.app, "loop", None)
                                live = bool(lp is not None and getattr(lp, "active", False))
                                if live:
                                                if self.feed.active:
                                                                self.feed.stop()
                                                self._src = "GUI-Loop"
                                                it = self._loop_item
                                                self._loop_item = None
                                                if it is None:
                                                                self._hud()
                                                                return
                                                t_ms, r, im, st = it
                                                reg = getattr(lp, "reg_now", None)
                                                base = getattr(lp, "pv_base", None)
                                                off = (0, 0)
                                                if base is not None and reg is not None:
                                                                off = (int(reg["left"]) - int(base[1]["left"]), int(reg["top"]) - int(base[1]["top"]))
                                                                im, reg = base
                                                self._frame(im, reg, [r] if r is not None else [], getattr(lp, "geom", None),
                                                                                                getattr(lp, "_last_ptr", None), off)
                                else:
                                                if not self.feed.active:
                                                                self.feed.start()
                                                self._src = "поток превью"
                                                it = self.feed.peek()
                                                if it is None:
                                                                self._hud()
                                                                return
                                                im, reg, cands, geom, ptr, ts = it
                                                self._frame(im, reg, cands, geom, ptr)

                def _frame(self, im, reg, cands, geom, ptr, off=(0, 0)):
                                self._im = im
                                self._reg = reg
                                self._cands = cands or []
                                self._geom_v = geom
                                self._ptr = ptr
                                self._off = off
                                self._lock = None  # PREVIEW-GATE v13
                                if not self.view["raw"]:
                                    _c30 = [c for c in self._cands if not c.get("bite") and (c.get("n") or 0) >= 30]
                                    try:
                                        self._lock = hunt.pick(_c30, self._geom_v, reg, 0.0, {"out": None, "off": False, "outside": 0}, 1e9)
                                    except Exception:
                                        self._lock = None
                                calm = [c for c in self._cands if not c.get("bite")]
                                if calm and (self.view["raw"] or self._lock):
                                                b = self._lock if (self._lock and not self.view["raw"]) else max(calm, key=lambda c: c.get("n") or 0)
                                                self.trail.append((float(b["cx"]) + off[0], float(b["by"]) + off[1]))
                                self._mini_probe()
                                self._rerender()
                                self._hud()

                def _rect(self, kind):
                                if kind == "cast":
                                                c = self.cfg.setdefault("cast", {})
                                                return [c.get("roi_x0", .39), c.get("roi_y0", .69), c.get("roi_x1", .60), c.get("roi_y1", .75)]
                                m = self.cfg.setdefault("preview", {}).setdefault("mini_roi", {"x0": .25, "y0": .30, "x1": .75, "y1": .70})
                                return [m["x0"], m["y0"], m["x1"], m["y1"]]

                def _write_rect(self, kind, r):
                                r = [round(float(v), 3) for v in r]
                                if kind == "cast":
                                                c = self.cfg.setdefault("cast", {})
                                                c["roi_x0"], c["roi_y0"], c["roi_x1"], c["roi_y1"] = r
                                else:
                                                m = self.cfg.setdefault("preview", {}).setdefault("mini_roi", {})
                                                m["x0"], m["y0"], m["x1"], m["y1"] = r
                                self.app.save_soon()

                def _scene(self):
                                im, reg = self._im, self._reg
                                P = []
                                w, h = im.size
                                lw = int(self.view["width"])
                                if self.view["grid"]:
                                                for x in range(0, w, 64):
                                                                P.append(("line", [x, 0, x, h], C["line"], 1, True))
                                                for y in range(0, h, 64):
                                                                P.append(("line", [0, y, w, y], C["line"], 1, True))
                                g = self._geom_v
                                if self.view["ray"] and g and reg:
                                                gx, gy = g["cx"] - reg["left"], g["cy"] - reg["top"]
                                                ux, uy = g["ux"], g["uy"]
                                                nx, ny = -uy, ux
                                                d0, d1, wd = g["d0"], g["d1"], g["width"]
                                                pts = []
                                                for d, s in ((d0, -1), (d0, 1), (d1, 1), (d1, -1)):
                                                                pts += [gx + ux * d + nx * s * wd / 2.0, gy + uy * d + ny * s * wd / 2.0]
                                                P.append(("poly", pts, C["zone"], lw))
                                                P.append(("line", [gx, gy, gx + ux * d1, gy + uy * d1], C["ray"], lw, True))
                                                P.append(("dot", [gx, gy, 4], C["ray"]))
                                if self.view["roi"]:
                                                for kind, name, col in (("cast", "ЗАБРОС", C["cast"]), ("mini", "МИНИ", C["mini"])):
                                                                r = self._rect(kind)
                                                                x0, y0, x1, y1 = r[0] * w, r[1] * h, r[2] * w, r[3] * h
                                                                hot = (self.sel == kind)
                                                                P.append(("rect", [x0, y0, x1, y1], col, lw + (1 if hot else 0), not hot))
                                                                P.append(("cross", [(x0 + x1) / 2.0, (y0 + y1) / 2.0, 7], col, lw))
                                                                if self.view["lab"]:
                                                                                P.append(("text", [x0 + 3, max(2, y0 - 15)], col, 11, name + (" • ПРАВКА" if hot else "")))
                                if self.view["det"]:
                                                for c in (self._cands if self.view["raw"] else ([self._lock] if self._lock else [])):  # PREVIEW-GATE v13
                                                                n = int(c.get("n") or 0)
                                                                if n < int(self.view["min_n"]):
                                                                                continue
                                                                bite = bool(c.get("bite"))
                                                                col = C["bob"] if bite else C["zone"]
                                                                cx = float(c["cx"]) + self._off[0]
                                                                cy = float(c["by"]) + self._off[1]
                                                                box = c.get("box")
                                                                if box:
                                                                                P.append(("rect", [box[0] + self._off[0], box[1] + self._off[1],
                                                                                                                                                            box[2] + self._off[0], box[3] + self._off[1]], col, lw, False))
                                                                r = max(5.0, min(22.0, (n ** 0.5) * 2.2))
                                                                P.append(("dot", [cx, cy, r], col))
                                                                P.append(("cross", [cx, cy, r + 5], col, 1))
                                                                if self.view["lab"]:
                                                                                P.append(("text", [cx + r + 4, cy - 7], col, 10, ("НЫРОК %d" % n) if bite else ("n%d" % n)))
                                if self.view["cur"] and self._ptr and reg:
                                                P.append(("cross", [self._ptr[0] - reg["left"], self._ptr[1] - reg["top"], 11], C["info"], lw))
                                nt = int(self.view["trail"])
                                if nt > 1 and len(self.trail) > 1:
                                                pts = []
                                                for a in list(self.trail)[-nt:]:
                                                                pts += [a[0], a[1]]
                                                P.append(("line", pts, C["track"], 1, False))
                                self._prim = P

                def _rerender(self):
                                if self._im is None:
                                                return
                                self._scene()
                                self._draw()

                def _draw(self):
                                im = self._im
                                w, h = im.size
                                cw = max(80, self.canvas.winfo_width())
                                ch = max(80, self.canvas.winfo_height())
                                z = max(0.05, min(cw / float(w), ch / float(h)) * float(self.view["zoom"]))
                                nw, nh = max(1, int(w * z)), max(1, int(h * z))
                                base = im
                                d = float(self.view["dim"])
                                if d > 0.01:
                                                base = ImageEnhance.Brightness(im.convert("RGB")).enhance(max(0.15, 1.0 - d))
                                self._img = to_tk(base.resize((nw, nh)))
                                px0 = (cw - nw) // 2 + int(self._panx)
                                py0 = (ch - nh) // 2 + int(self._pany)
                                self._cg = (z, px0, py0)
                                cv = self.canvas
                                cv.delete("all")
                                cv.create_image(px0, py0, anchor="nw", image=self._img)
                                for p in self._prim:
                                                self._cv_prim(p)
                                for kind, key, X, Y in self._handles():
                                                col = self._fb[kind][1]
                                                if key == "c":
                                                                cv.create_oval(X - 7, Y - 7, X + 7, Y + 7, outline=col, width=2)
                                                else:
                                                                cv.create_rectangle(X - 5, Y - 5, X + 5, Y + 5, fill=C["bg"], outline=col, width=2)
                                cv.create_rectangle(6, 6, 300, 30, fill=C["surf"], outline=C["line"])
                                cv.create_text(14, 18, anchor="w", fill=C["dim"], font=("DejaVu Sans Mono", 9),
                                                                                            text="%s · %dx%d · z %.2f" % (self._src, w, h, z))

                def _cv_prim(self, p):
                                z, px0, py0 = self._cg
                                M = lambda v, i: (px0 + v * z) if i % 2 == 0 else (py0 + v * z)
                                kind, a, col = p[0], p[1], p[2]
                                cv = self.canvas
                                if kind == "line":
                                                cv.create_line(*[M(v, i) for i, v in enumerate(a)], fill=col, width=int(p[3]),
                                                                                                            dash=(4, 3) if p[4] else ())
                                elif kind == "poly":
                                                cv.create_polygon(*[M(v, i) for i, v in enumerate(a)], outline=col, fill="", width=int(p[3]))
                                elif kind == "rect":
                                                cv.create_rectangle(M(a[0], 0), M(a[1], 1), M(a[2], 2), M(a[3], 3), outline=col,
                                                                                                                                width=int(p[3]), dash=(5, 3) if p[4] else ())
                                elif kind == "dot":
                                                x, y, r = M(a[0], 0), M(a[1], 1), max(2.0, a[2] * z)
                                                cv.create_oval(x - r, y - r, x + r, y + r, outline=col, width=1)
                                elif kind == "cross":
                                                x, y, r = M(a[0], 0), M(a[1], 1), max(4.0, a[2] * z)
                                                cv.create_line(x - r, y, x + r, y, fill=col, width=int(p[3]))
                                                cv.create_line(x, y - r, x, y + r, fill=col, width=int(p[3]))
                                elif kind == "text":
                                                cv.create_text(M(a[0], 0), M(a[1], 1), text=p[4], fill=col, anchor="w",
                                                                                                            font=("DejaVu Sans Mono", max(7, int(p[3] * min(1.4, z)))))

                def _pil_prim(self, dr, p):
                                kind, a, col = p[0], p[1], p[2]
                                if kind == "line":
                                                dr.line([tuple(a[i:i + 2]) for i in range(0, len(a), 2)], fill=col, width=int(p[3]))
                                elif kind == "poly":
                                                pts = [tuple(a[i:i + 2]) for i in range(0, len(a), 2)]
                                                dr.line(pts + [pts[0]], fill=col, width=int(p[3]))
                                elif kind == "rect":
                                                dr.rectangle([a[0], a[1], a[2], a[3]], outline=col, width=int(p[3]))
                                elif kind == "dot":
                                                dr.ellipse([a[0] - a[2], a[1] - a[2], a[0] + a[2], a[1] + a[2]], outline=col, width=1)
                                elif kind == "cross":
                                                x, y, r = a
                                                dr.line([x - r, y, x + r, y], fill=col, width=int(p[3]))
                                                dr.line([x, y - r, x, y + r], fill=col, width=int(p[3]))
                                elif kind == "text":
                                                dr.text((a[0], a[1]), p[4], fill=col, font=_font(p[3]))

                def _handles(self):
                                if self._im is None or self._cg is None:
                                                return []
                                z, px0, py0 = self._cg
                                w, h = self._im.size
                                X = lambda x: px0 + x * z
                                Y = lambda y: py0 + y * z
                                out = []
                                if self.sel in ("cast", "mini"):
                                                r = self._rect(self.sel)
                                                x0, y0, x1, y1 = X(r[0] * w), Y(r[1] * h), X(r[2] * w), Y(r[3] * h)
                                                out.append((self.sel, "c", (x0 + x1) / 2.0, (y0 + y1) / 2.0))
                                                for k, x, y in (("nw", x0, y0), ("ne", x1, y0), ("sw", x0, y1), ("se", x1, y1)):
                                                                out.append((self.sel, k, x, y))
                                elif self.sel == "ray" and self._geom_v and self._reg:
                                                g = self._geom_v
                                                gx, gy = g["cx"] - self._reg["left"], g["cy"] - self._reg["top"]
                                                ux, uy, nx, ny = g["ux"], g["uy"], -g["uy"], g["ux"]
                                                mid = (g["d0"] + g["d1"]) / 2.0
                                                out.append(("ray", "c", X(gx + ux * mid), Y(gy + uy * mid)))
                                                out.append(("ray", "d0", X(gx + ux * g["d0"]), Y(gy + uy * g["d0"])))
                                                out.append(("ray", "d1", X(gx + ux * g["d1"]), Y(gy + uy * g["d1"])))
                                                out.append(("ray", "w", X(gx + ux * mid + nx * g["width"] / 2.0), Y(gy + uy * mid + ny * g["width"] / 2.0)))
                                return out

                def _down(self, e):
                                best = None
                                for kind, key, X, Y in self._handles():
                                                d = (e.x - X) ** 2 + (e.y - Y) ** 2
                                                if d <= 169 and (best is None or d < best[0]):
                                                                best = (d, kind, key)
                                if best is None:
                                                self._pan = (self._panx, e.x, self._pany, e.y)
                                                return
                                z, px0, py0 = self._cg
                                w, h = self._im.size
                                kind, key = best[1], best[2]
                                orig = self._rect(kind) if kind != "ray" else [self.cfg["ray"]["d0"], self.cfg["ray"]["d1"], self.cfg["ray"]["width"]]
                                self._drag = {"kind": kind, "key": key, "orig": orig,
                                                                                        "fx": (e.x - px0) / z / float(w), "fy": (e.y - py0) / z / float(h)}

                def _move(self, e):
                                if self._drag is None:
                                                if self._pan is not None:
                                                                self._panx = self._pan[0] + (e.x - self._pan[1])
                                                                self._pany = self._pan[2] + (e.y - self._pan[3])
                                                                self._rerender()
                                                return
                                z, px0, py0 = self._cg
                                w, h = self._im.size
                                fx = min(1.0, max(0.0, (e.x - px0) / z / float(w)))
                                fy = min(1.0, max(0.0, (e.y - py0) / z / float(h)))
                                d = self._drag
                                kind, key, o = d["kind"], d["key"], d["orig"]
                                if kind in ("cast", "mini"):
                                                if key == "c":
                                                                ww, hh = o[2] - o[0], o[3] - o[1]
                                                                x0 = min(max(0.0, o[0] + fx - d["fx"]), 1.0 - ww)
                                                                y0 = min(max(0.0, o[1] + fy - d["fy"]), 1.0 - hh)
                                                                self._write_rect(kind, [x0, y0, x0 + ww, y0 + hh])
                                                else:
                                                                opp = {"nw": (o[2], o[3]), "ne": (o[0], o[3]), "sw": (o[2], o[1]), "se": (o[0], o[1])}[key]
                                                                x0, x1 = sorted((fx, opp[0]))
                                                                y0, y1 = sorted((fy, opp[1]))
                                                                if x1 - x0 < 0.03:
                                                                                x1 = min(1.0, x0 + 0.03)
                                                                if y1 - y0 < 0.03:
                                                                                y1 = min(1.0, y0 + 0.03)
                                                                self._write_rect(kind, [x0, y0, x1, y1])
                                else:
                                                g = self._geom_v
                                                if not g:
                                                                return
                                                gx, gy = g["cx"] - self._reg["left"], g["cy"] - self._reg["top"]
                                                vx, vy = (e.x - px0) / z - gx, (e.y - py0) / z - gy
                                                along = vx * g["ux"] + vy * g["uy"]
                                                perp = abs(-vx * g["uy"] + vy * g["ux"])
                                                r = self.cfg.setdefault("ray", {})
                                                d0, d1, wd = o
                                                if key == "c":
                                                                L = d1 - d0
                                                                m = max(L / 2.0, along)
                                                                r["d0"] = int(max(0, m - L / 2.0))
                                                                r["d1"] = int(r["d0"] + L)
                                                elif key == "d0":
                                                                r["d0"] = int(max(0, min(along, d1 - 20)))
                                                elif key == "d1":
                                                                r["d1"] = int(max(d0 + 20, min(along, 2000)))
                                                else:
                                                                r["width"] = int(max(10, min(2 * perp, 600)))
                                                self.app.save_soon()
                                self._rerender()

                def _up(self, e):
                                self._drag = None
                                self._pan = None

                def _wheel(self, e):
                                w = self.winfo_containing(e.x_root, e.y_root)
                                n = w
                                rail = False
                                while n is not None and n is not self:
                                                if n is self.rc:
                                                                rail = True
                                                n = getattr(n, "master", None)
                                up = (getattr(e, "num", 0) == 4) or (getattr(e, "delta", 0) > 0)
                                if rail:
                                                self.rc.yview_scroll(-2 if up else 2, "units")
                                                self.bar.paint()
                                                return "break"
                                if w is not self.canvas:
                                                return None
                                if int(getattr(e, "state", 0)) & 0x0004:
                                                self.view["zoom"] = max(0.3, min(3.0, self.view["zoom"] * (1.1 if up else 1 / 1.1)))
                                                sc, l, f = self._sc["zoom"]
                                                sc.set(self.view["zoom"])
                                                l.configure(text=f % self.view["zoom"])
                                                self._rerender()
                                                return "break"
                                k = 1.08 if up else 1 / 1.08
                                if self.sel == "ray":
                                                r = self.cfg.setdefault("ray", {})
                                                r["width"] = int(max(10, min(r.get("width", 90) * k, 600)))
                                                self.app.save_soon()
                                else:
                                                x0, y0, x1, y1 = self._rect(self.sel)
                                                cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
                                                ww = min(1.0, max(0.03, (x1 - x0) * k))
                                                hh = min(1.0, max(0.03, (y1 - y0) * k))
                                                nx = min(max(0.0, cx - ww / 2.0), 1.0 - ww)
                                                ny = min(max(0.0, cy - hh / 2.0), 1.0 - hh)
                                                self._write_rect(self.sel, [nx, ny, nx + ww, ny + hh])
                                self._rerender()
                                return "break"

                def _mini_probe(self):
                                if self._im is None:
                                                return
                                now = time.monotonic()
                                if now - self._mini_at < 0.25:
                                                return
                                self._mini_at = now
                                w, h = self._im.size
                                r = self._rect("mini")
                                try:
                                                crop = self._im.crop((int(r[0] * w), int(r[1] * h), int(r[2] * w), int(r[3] * h))).convert("RGB")
                                                g = mini.read(crop, self._det)
                                except Exception as e:
                                                self._mini_txt = "ошибка: %s" % e
                                                self._mini_col = C["bad"]
                                                self._mini_ok = False
                                                return
                                if not g:
                                                self._mini_txt = "зелени в рамке нет"
                                                self._mini_col = C["dim"]
                                                self._mini_ok = False
                                                return
                                zw = int(g.get("zw") or 0)
                                mk = g.get("marker") is not None
                                pr = g.get("prog")
                                self._mini_ok = bool(mk and pr is not None and 120 <= zw <= 200)
                                self._mini_txt = "zw=%d · маркер %s · prog %s" % (zw, "есть" if mk else "нет", pr)
                                self._mini_col = C["ok"] if self._mini_ok else C["warn"]

                def _hud(self):
                                f = self.feed
                                live = self._src == "GUI-Loop"
                                fps = getattr(getattr(self.app, "loop", None), "fps", 0) if live else f.fps
                                reg = self._reg
                                self.chip.configure(text=self._src, fg=C["zone"] if live else C["track"])
                                txt = "%.1f к/с · захват %.1f мс · анализ %.1f мс · %s" % (
                                                fps, f.grab_ms, f.work_ms,
                                                ("%dx%d+%d+%d" % (reg["width"], reg["height"], reg["left"], reg["top"])) if reg else "нет кадра")
                                self.stat.configure(text=("поток: %s" % f.err) if f.err else txt, fg=C["bad"] if f.err else C["dim"])
                                self.mlab.configure(text=("ПОЛОСА ✓  " if self._mini_ok else "не полоса · ") + self._mini_txt, fg=self._mini_col)
                                m = self._rect("mini")
                                g = self._geom_v
                                self.rlab.configure(text="МИНИ  x %.3f…%.3f  y %.3f…%.3f\nЛУЧ   d0=%s d1=%s w=%s" % (
                                                m[0], m[2], m[1], m[3], g["d0"] if g else "—", g["d1"] if g else "—", g["width"] if g else "—"))

                def _log(self, msg):
                                try:
                                                self.app.ctx.log("ui", msg, "ok")
                                except Exception:
                                                pass

                def _save(self, im, tag):
                                d = os.path.join(ROOT, "logs", "preview")
                                os.makedirs(d, exist_ok=True)
                                p = os.path.join(d, "%s_%s.png" % (tag, time.strftime("%Y%m%d_%H%M%S")))
                                im.save(p)
                                return p

                def export_shot(self):
                                if self._im is None:
                                                return None
                                out = self._im.convert("RGB").copy()
                                dr = ImageDraw.Draw(out)
                                for p in self._prim:
                                                self._pil_prim(dr, p)
                                path = self._save(out, "shot")
                                self._log("снимок зрения: %s" % path)
                                return path

                def export_mini(self):
                                if self._im is None:
                                                return None
                                w, h = self._im.size
                                r = self._rect("mini")
                                crop = self._im.crop((int(r[0] * w), int(r[1] * h), int(r[2] * w), int(r[3] * h))).convert("RGB")
                                path = self._save(crop, "mini")
                                self._log("кроп рамки МИНИ: %s · %s" % (path, self._mini_txt))
                                return path

                def fit_mini(self):
                                self._write_rect("mini", [0.25, 0.30, 0.75, 0.70])
                                self._select("mini")
                                self._log("рамка МИНИ поставлена по замеру")

                def reset_frames(self):
                                try:
                                                d = json.load(open(os.path.join(ROOT, "config_defaults.json"), encoding="utf-8"))
                                except Exception as e:
                                                self._log("заводские не прочитаны: %s" % e)
                                                return
                                m = (d.get("preview") or {}).get("mini_roi")
                                if m:
                                                self._write_rect("mini", [m["x0"], m["y0"], m["x1"], m["y1"]])
                                c = d.get("cast") or {}
                                if "roi_x0" in c:
                                                self._write_rect("cast", [c["roi_x0"], c["roi_y0"], c["roi_x1"], c["roi_y1"]])
                                r = d.get("ray") or {}
                                t = self.cfg.setdefault("ray", {})
                                for k in ("d0", "d1", "width"):
                                                if k in r:
                                                                t[k] = r[k]
                                self.app.save_soon()
                                self._rerender()
                                self._log("рамки возвращены к заводским")

                def reset_view(self):
                                self.view = dict(DEF)
                                self._panx = 0
                                self._pany = 0
                                self.feed.rate = self.view["fps"]
                                for k, (sc, l, f) in self._sc.items():
                                                sc.set(self.view[k])
                                                l.configure(text=f % self.view[k])
                                for k, v in self._tv.items():
                                                v.set(bool(self.view[k]))
                                self._rerender()

                def close(self):
                                self._alive = False
                                try:
                                                self.cfg.setdefault("windows", {})["preview"] = self.geometry()
                                except Exception:
                                                pass
                                try:
                                                self.feed.stop()
                                except Exception:
                                                pass
                                try:
                                                self.app.save_soon()
                                except Exception:
                                                pass
                                self.app.preview = None
                                self.destroy()
