"""ROI-EDITOR v3 — редактор рамок (ROI) для Andy-8, без зависаний.
Много рамок за один заход, все сохраняются вместе в JSON (доли+px+цвет+lock).
Кольцо «список↔canvas» разорвано: Listbox с защитой, картинка кэшируется.
Запуск: venv/bin/python tools/roi_editor.py --png logs/game_shot.png
Гейт:  venv/bin/python tools/roi_editor.py --selftest
"""
import argparse
import copy
import json
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, colorchooser
from PIL import Image, ImageTk

ROI_EDITOR_V3 = "ROI-EDITOR v3"

BG = "#14161c"; SURF = "#1d2129"; PANEL = "#232833"; INK = "#e8ecf4"; MUT = "#8b93a7"
GOLD = "#f0b429"; RED = "#ff4d4d"; BLUE = "#3aa0ff"; YEL = "#ffd84d"; ORG = "#ff8c1a"
GRN = "#3ddc84"; MAG = "#ff4dd2"; LINE = "#39404f"


import roi_shapes as rs


def color_for(name):
    n = name.lower()
    if n.startswith("enemy_hp"): return RED
    if n.startswith("enemy_mana"): return BLUE
    if n.startswith("hp"): return RED
    if n.startswith("mana"): return BLUE
    if n.startswith("combat"): return ORG
    if n.startswith("enemy"): return MAG
    if n.startswith("skill"): return GOLD
    if n.startswith("over"): return YEL
    return GRN


def norm_rect(x0, y0, x1, y1):
    x0, x1 = sorted((int(round(x0)), int(round(x1))))
    y0, y1 = sorted((int(round(y0)), int(round(y1))))
    return (x0, y0, x1, y1)


def clamp_rect(r, w, h):
    return (max(0, min(int(r[0]), w)), max(0, min(int(r[1]), h)),
            max(0, min(int(r[2]), w)), max(0, min(int(r[3]), h)))


def valid_rect(r):
    return (r[2] - r[0]) >= 2 and (r[3] - r[1]) >= 2


def to_frac(r, w, h):
    return {"fx0": round(r[0] / w, 6), "fy0": round(r[1] / h, 6),
            "fx1": round(r[2] / w, 6), "fy1": round(r[3] / h, 6)}


def from_frac(f, w, h):
    return norm_rect(f["fx0"] * w, f["fy0"] * h, f["fx1"] * w, f["fy1"] * h)


def point_in_rect(r, x, y):
    return r[0] <= x <= r[2] and r[1] <= y <= r[3]


def hit_corner(r, x, y, tol):
    cs = [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
    best, bi = None, None
    for i, (cx, cy) in enumerate(cs):
        d = max(abs(x - cx), abs(y - cy))
        if d <= tol and (best is None or d < best):
            best, bi = d, i
    return bi


def snap_to(v, g):
    return int(round(v / g) * g) if g > 0 else int(round(v))


def selftest():
    c = []
    c.append(("norm", norm_rect(5, 9, 1, 3) == (1, 3, 5, 9)))
    c.append(("clamp", clamp_rect((-5, -5, 2000, 2000), 100, 80) == (0, 0, 100, 80)))
    c.append(("valid", valid_rect((0, 0, 2, 2)) and not valid_rect((5, 5, 5, 5))))
    r = (10, 20, 30, 40)
    c.append(("frac", all(abs(a - b) <= 1 for a, b in zip(r, from_frac(to_frac(r, 1024, 768), 1024, 768)))))
    c.append(("corner_tl", hit_corner((10, 10, 50, 50), 11, 11, 6) == 0))
    c.append(("corner_br", hit_corner((10, 10, 50, 50), 49, 49, 6) == 2))
    c.append(("inside", point_in_rect((10, 10, 50, 50), 30, 30)))
    c.append(("snap", snap_to(17, 8) == 16 and snap_to(17, 0) == 17))
    ok = True
    for n, res in c:
        print(("ok " if res else "FAIL ") + n)
        ok = ok and res
    if not ok:
        print("SELFTEST FAILED"); sys.exit(1)
    print("SELFTEST OK")


TEMPLATE = [
    ("combat_ring", 6, 4, 64, 60), ("hp_player", 60, 28, 142, 42),
    ("mana_player", 60, 42, 142, 54), ("hp_over", 475, 252, 556, 262),
    ("mana_over", 475, 262, 556, 267), ("enemy_frame", 230, 8, 440, 60),
    ("enemy_name", 292, 12, 420, 30), ("enemy_hp", 292, 30, 420, 42),
    ("enemy_mana", 292, 42, 420, 52), ("skill_q", 322, 712, 362, 756),
    ("skill_w", 372, 712, 412, 756), ("skill_e", 422, 712, 462, 756),
]


class App:
    def __init__(self, root, png, jsonpath):
        self.root = root
        self.root.title(ROI_EDITOR_V3 + " [MS]")
        self.root.geometry("412x868+0+24")
        self.root.minsize(412, 700)
        self.root.configure(bg=BG)
        self.pil = None; self.tkimg = None; self._key = None
        self.scale = 0.37; self.rects = []; self.sel = None; self.hover = None
        self.mode = None; self.start = None; self.orig = None; self.corner = None
        self._before = None; self._sync = False
        self.undo = []; self.redo = []
        self.opacity = 25; self.width = 2; self.grid = 0
        self.cross_xy = None
        self.jsonpath = jsonpath
        # LAB-ROI-SHAPE-UI1
        self.shape = "rect"
        self._build(); self._keys()
        if png: self.load_png(png)

    def _btn(self, p, t, cmd, acc=False):
        return tk.Button(p, text=t, command=cmd, bg=(GOLD if acc else PANEL),
                         fg=(BG if acc else INK), activebackground=LINE, activeforeground=INK,
                         relief="flat", bd=0, padx=8, pady=4, highlightthickness=0,
                         font=("TkDefaultFont", 9, "bold"))

    def _sb(self, p, o, cmd):
        return tk.Scrollbar(p, orient=o, command=cmd, bg=PANEL, troughcolor=BG,
                            activebackground=GOLD, highlightthickness=0, bd=0, relief="flat",
                            width=10, elementborderwidth=0)

    def _build(self):
        bar = tk.Frame(self.root, bg=BG); bar.pack(fill="x", padx=6, pady=(6, 2))
        self._btn(bar, "PNG", self.on_open).pack(side="left", padx=2)
        self._btn(bar, "Сохранить всё", self.on_save, True).pack(side="left", padx=2)
        self._btn(bar, "Загрузить", self.on_load).pack(side="left", padx=2)
        self._btn(bar, "Шаблон Mars", self.on_template).pack(side="left", padx=2)
        srow = tk.Frame(self.root, bg=BG); srow.pack(fill="x", padx=6, pady=(0, 2))
        self.btn_shape = self._btn(srow, "shape: rect (E)", self.t_shape)
        self.btn_shape.pack(side="left", padx=2)
        wrap = tk.Frame(self.root, bg=BG); wrap.pack(fill="both", expand=True, padx=6)
        self.canvas = tk.Canvas(wrap, bg=SURF, highlightthickness=0)
        vs = self._sb(wrap, "vertical", self.canvas.yview)
        hs = self._sb(wrap, "horizontal", self.canvas.xview)
        self.canvas.configure(xscrollcommand=hs.set, yscrollcommand=vs.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns"); hs.grid(row=1, column=0, sticky="ew")
        wrap.rowconfigure(0, weight=1); wrap.columnconfigure(0, weight=1)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_motion)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Motion>", self.on_hover)
        self.canvas.bind("<Leave>", lambda e: self._set_hover(None))
        ctrl = tk.Frame(self.root, bg=PANEL); ctrl.pack(fill="x", padx=6, pady=4)
        r = tk.Frame(ctrl, bg=PANEL); r.pack(fill="x", pady=1)
        tk.Label(r, text="зум", bg=PANEL, fg=MUT, width=6, anchor="w").pack(side="left")
        self.sc_zoom = tk.Scale(r, from_=0.15, to=3.0, resolution=0.05, orient="horizontal",
                                bg=PANEL, fg=INK, troughcolor=BG, highlightthickness=0,
                                activebackground=GOLD, length=150, showvalue=False,
                                command=lambda v: self.set_zoom(float(v)))
        self.sc_zoom.set(self.scale); self.sc_zoom.pack(side="left")
        tk.Label(r, text="заливка", bg=PANEL, fg=MUT).pack(side="left", padx=(8, 0))
        self.sc_op = tk.Scale(r, from_=0, to=90, resolution=5, orient="horizontal",
                              bg=PANEL, fg=INK, troughcolor=BG, highlightthickness=0,
                              activebackground=GOLD, length=110, showvalue=False,
                              command=lambda v: self.set_opacity(int(float(v))))
        self.sc_op.set(self.opacity); self.sc_op.pack(side="left")
        r = tk.Frame(ctrl, bg=PANEL); r.pack(fill="x", pady=1)
        tk.Label(r, text="контур", bg=PANEL, fg=MUT, width=6, anchor="w").pack(side="left")
        self.sp_w = tk.Spinbox(r, from_=1, to=4, width=3, bg=BG, fg=INK, relief="flat",
                               buttonbackground=PANEL, highlightthickness=0,
                               command=lambda: self.set_width(int(self.sp_w.get())))
        self.sp_w.delete(0, "end"); self.sp_w.insert(0, str(self.width)); self.sp_w.pack(side="left")
        tk.Label(r, text="сетка", bg=PANEL, fg=MUT, width=6, anchor="w").pack(side="left")
        self.sp_g = tk.Spinbox(r, from_=0, to=64, increment=8, width=3, bg=BG, fg=INK,
                               relief="flat", buttonbackground=PANEL, highlightthickness=0,
                               command=lambda: self.set_grid(int(self.sp_g.get())))
        self.sp_g.delete(0, "end"); self.sp_g.insert(0, str(self.grid)); self.sp_g.pack(side="left")
        r = tk.Frame(ctrl, bg=PANEL); r.pack(fill="x", pady=1)
        self.v_grid = tk.IntVar(value=0); self.v_snap = tk.IntVar(value=0)
        self.v_lab = tk.IntVar(value=1); self.v_cross = tk.IntVar(value=0)
        for t, v, cmd in (("сетка", self.v_grid, self.t_grid), ("snap", self.v_snap, self.t_snap),
                          ("имена", self.v_lab, self.t_lab), ("прицел", self.v_cross, self.t_cross)):
            tk.Checkbutton(r, text=t, variable=v, command=cmd, bg=PANEL, fg=INK,
                           selectcolor=BG, activebackground=PANEL, activeforeground=GOLD,
                           highlightthickness=0, bd=0).pack(side="left", padx=3)
        r = tk.Frame(ctrl, bg=PANEL); r.pack(fill="x", pady=1)
        self._btn(r, "цвет", self.on_color).pack(side="left", padx=2)
        self.v_lock = tk.IntVar(value=0)
        tk.Checkbutton(r, text="lock", variable=self.v_lock, command=self.on_lock, bg=PANEL,
                       fg=INK, selectcolor=BG, activebackground=PANEL, highlightthickness=0,
                       bd=0).pack(side="left", padx=3)
        tk.Label(r, text="префикс", bg=PANEL, fg=MUT).pack(side="left")
        self.en_prefix = tk.Entry(r, width=8, bg=BG, fg=INK, relief="flat",
                                  insertbackground=GOLD, highlightthickness=0)
        self.en_prefix.insert(0, "roi"); self.en_prefix.pack(side="left", padx=3)
        lw = tk.Frame(self.root, bg=BG); lw.pack(fill="x", padx=6)
        self.lb = tk.Listbox(lw, height=6, bg=SURF, fg=INK, selectbackground=GOLD,
                             selectforeground=BG, relief="flat", highlightthickness=0,
                             activestyle="none")
        lvs = self._sb(lw, "vertical", self.lb.yview)
        self.lb.configure(yscrollcommand=lvs.set)
        self.lb.pack(side="left", fill="x", expand=True); lvs.pack(side="left", fill="y")
        self.lb.bind("<<ListboxSelect>>", self.on_list)
        act = tk.Frame(self.root, bg=BG); act.pack(fill="x", padx=6, pady=4)
        self._btn(act, "↩", self.on_undo).pack(side="left", padx=2)
        self._btn(act, "↪", self.on_redo).pack(side="left", padx=2)
        self._btn(act, "дубль", self.on_dup).pack(side="left", padx=2)
        self._btn(act, "удалить", self.on_delete).pack(side="left", padx=2)
        self._btn(act, "очистить", self.on_clear).pack(side="left", padx=2)
        self.en_name = tk.Entry(act, width=10, bg=BG, fg=INK, relief="flat",
                                insertbackground=GOLD, highlightthickness=0)
        self.en_name.pack(side="left", padx=3)
        self._btn(act, "имя", self.on_rename).pack(side="left", padx=2)
        self.status = tk.Label(self.root, text="открой PNG", anchor="w", bg=BG, fg=MUT)
        self.status.pack(fill="x", padx=6, pady=(0, 6))

    def _keys(self):
        g = lambda e: isinstance(self.root.focus_get(), tk.Entry)
        self.root.bind("<Delete>", lambda e: (not g(e)) and self.on_delete())
        self.root.bind("<Control-z>", lambda e: (not g(e)) and self.on_undo())
        self.root.bind("<Control-y>", lambda e: (not g(e)) and self.on_redo())
        self.root.bind("<Control-d>", lambda e: (not g(e)) and self.on_dup())
        self.root.bind("<Control-s>", lambda e: self.on_save())
        self.root.bind("<Escape>", lambda e: (setattr(self, "sel", None), self._redraw()))
        self.root.bind("<Key-e>", lambda e: (not g(e)) and self.t_shape())
        for k, dx, dy in (("<Left>", -1, 0), ("<Right>", 1, 0), ("<Up>", 0, -1), ("<Down>", 0, 1)):
            self.root.bind(k, lambda e, dx=dx, dy=dy: (not g(e)) and self._nudge(dx, dy))
            self.root.bind("<Shift-" + k[1:-1] + ">",
                           lambda e, dx=dx, dy=dy: (not g(e)) and self._nudge(dx * 10, dy * 10))
    def say(self, m):
        self.status.config(text=m)

    def load_png(self, path):
        try:
            self.pil = Image.open(path).convert("RGB")
        except Exception as e:
            messagebox.showerror("PNG", str(e)); return
        self.rects = []; self.sel = None; self.undo = []; self.redo = []
        self.tkimg = None; self._key = None
        self.scale = min(1.0, 376.0 / self.pil.size[0])
        self.sc_zoom.set(self.scale)
        self._render()
        self.say("тяни мышкой: много рамок, всё сохранится вместе")

    def _img(self):
        w, h = self.pil.size
        sw, sh = max(1, int(w * self.scale)), max(1, int(h * self.scale))
        if self._key != (sw, sh) or self.tkimg is None:
            self.tkimg = ImageTk.PhotoImage(self.pil.resize((sw, sh)))
            self._key = (sw, sh)
        return sw, sh

    def _stipple(self):
        o = self.opacity
        if o <= 0: return ""
        if o <= 12: return "gray12"
        if o <= 25: return "gray25"
        if o <= 50: return "gray50"
        return "gray75"

    def _redraw(self):
        if self.pil is None: return
        sw, sh = self._img()
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.tkimg)
        self.canvas.config(scrollregion=(0, 0, sw, sh))
        if self.v_grid.get() and self.grid > 0:
            g = self.grid * self.scale
            x = g
            while x < sw:
                self.canvas.create_line(x, 0, x, sh, fill=LINE); x += g
            y = g
            while y < sh:
                self.canvas.create_line(0, y, sw, y, fill=LINE); y += g
        st = self._stipple()
        for i, r in enumerate(self.rects):
            x0, y0, x1, y1 = [v * self.scale for v in r["px"]]
            col = r.get("color") or color_for(r["name"])
            act = (i == self.sel) or (i == self.hover)
            shape = r.get("shape", "rect")
            if shape == "ellipse":
                self.canvas.create_oval(
                    x0, y0, x1, y1,
                    fill=(col if st else ""), stipple=st, outline=col,
                    width=(self.width + 1 if act else self.width))
            else:
                self.canvas.create_rectangle(
                    x0, y0, x1, y1,
                    fill=(col if st else ""), stipple=st, outline=col,
                    width=(self.width + 1 if act else self.width))
            if self.v_lab.get():
                self.canvas.create_text(x0 + 3, y0 + 3, anchor="nw", text=r["name"],
                                        fill=col, font=("TkDefaultFont", 8, "bold"))
            if i == self.sel:
                for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                    self.canvas.create_rectangle(cx - 3, cy - 3, cx + 3, cy + 3, fill=INK, outline=col)
        if self.v_cross.get() and self.cross_xy:
            cx, cy = self.cross_xy[0] * self.scale, self.cross_xy[1] * self.scale
            self.canvas.create_line(cx, 0, cx, sh, fill=GOLD, dash=(2, 4))
            self.canvas.create_line(0, cy, sw, cy, fill=GOLD, dash=(2, 4))

    def _refresh_list(self):
        self._sync = True
        self.lb.delete(0, "end")
        for r in self.rects:
            x0, y0, x1, y1 = r["px"]
            self.lb.insert("end", "%s  (%d,%d)-(%d,%d)" % (r["name"], x0, y0, x1, y1))
        if self.sel is not None and self.sel < len(self.rects):
            self.lb.selection_clear(0, "end")
            self.lb.selection_set(self.sel); self.lb.see(self.sel)
            self.en_name.delete(0, "end"); self.en_name.insert(0, self.rects[self.sel]["name"])
            self.v_lock.set(1 if self.rects[self.sel].get("locked") else 0)
        self._sync = False

    def _render(self):
        if self.pil is None: return
        self._redraw(); self._refresh_list()

    def on_list(self, e):
        if self._sync: return
        s = self.lb.curselection()
        if s:
            self.sel = s[0]; self._redraw()

    def _img_xy(self, e):
        return (self.canvas.canvasx(e.x) / self.scale, self.canvas.canvasy(e.y) / self.scale)

    def _set_hover(self, i):
        if i != self.hover:
            self.hover = i
            if self.pil is not None and self.mode is None:
                self._redraw()

    def on_hover(self, e):
        if self.pil is None or self.mode is not None: return
        x, y = self._img_xy(e)
        self.cross_xy = (x, y)
        hit = None
        for i in range(len(self.rects) - 1, -1, -1):
            if point_in_rect(self.rects[i]["px"], x, y):
                hit = i; break
        self._set_hover(hit)
        if self.v_cross.get(): self._redraw()

    def _sn(self, v):
        return snap_to(v, self.grid) if (self.v_snap.get() and self.grid > 0) else v

    def set_zoom(self, v):
        self.scale = max(0.15, min(3.0, v)); self._redraw()

    def set_opacity(self, v):
        self.opacity = v; self._redraw()

    def set_width(self, v):
        self.width = max(1, min(4, v)); self._redraw()

    def set_grid(self, v):
        self.grid = max(0, min(64, v)); self.v_grid.set(1 if self.grid > 0 else 0); self._redraw()

    def t_grid(self):
        self.grid = int(self.sp_g.get()) if self.v_grid.get() else 0; self._redraw()

    def t_snap(self):
        pass

    def t_lab(self):
        self._redraw()

    def t_cross(self):
        self._redraw()

    def t_shape(self):
        self.shape = "ellipse" if self.shape == "rect" else "rect"
        ell = self.shape == "ellipse"
        self.btn_shape.config(text=("shape: ellipse (E)" if ell else "shape: rect (E)"),
                              bg=(GOLD if ell else PANEL), fg=(BG if ell else INK))
        self.say("new shape: " + self.shape)

    def on_press(self, e):
        if self.pil is None: return
        self.canvas.focus_set()
        x, y = self._img_xy(e)
        tol = max(6.0, 8.0 / self.scale)
        self._before = copy.deepcopy(self.rects)
        if self.sel is not None and not self.rects[self.sel].get("locked"):
            c = hit_corner(self.rects[self.sel]["px"], x, y, tol)
            if c is not None:
                self.mode = "resize"; self.corner = c
                self.orig = self.rects[self.sel]["px"]; self.start = (x, y); return
        for i in range(len(self.rects) - 1, -1, -1):
            if point_in_rect(self.rects[i]["px"], x, y) and not self.rects[i].get("locked"):
                self.sel = i; self.mode = "move"
                self.orig = self.rects[i]["px"]; self.start = (x, y)
                self._render(); return
        self.mode = "new"; self.start = (self._sn(x), self._sn(y)); self.sel = None
        self.rects.append({"name": self._new_name(), "px": norm_rect(x, y, x, y),
                           "shape": self.shape,
                           "color": color_for(self.en_prefix.get() or "roi")})
        self.sel = len(self.rects) - 1
        self._render()

    def on_motion(self, e):
        if self.pil is None or self.mode is None: return
        x, y = self._img_xy(e)
        w, h = self.pil.size
        if self.mode == "new":
            self.rects[self.sel]["px"] = clamp_rect(
                norm_rect(self.start[0], self.start[1], self._sn(x), self._sn(y)), w, h)
        elif self.mode == "move":
            dx, dy = self._sn(x - self.start[0]), self._sn(y - self.start[1])
            x0, y0, x1, y1 = self.orig
            self.rects[self.sel]["px"] = clamp_rect((x0 + dx, y0 + dy, x1 + dx, y1 + dy), w, h)
        elif self.mode == "resize":
            x0, y0, x1, y1 = self.orig
            sx, sy = self._sn(x), self._sn(y)
            if self.corner == 0: x0, y0 = sx, sy
            elif self.corner == 1: x1, y0 = sx, sy
            elif self.corner == 2: x1, y1 = sx, sy
            else: x0, y1 = sx, sy
            self.rects[self.sel]["px"] = clamp_rect(norm_rect(x0, y0, x1, y1), w, h)
        self._redraw()

    def on_release(self, e):
        if self.pil is None or self.mode is None: return
        if self.mode == "new" and not valid_rect(self.rects[self.sel]["px"]):
            self.rects.pop(); self.sel = None
        elif self._before is not None and self._before != self.rects:
            self.undo.append(self._before); self.redo = []; self.undo = self.undo[-100:]
        self.mode = None; self._before = None
        self._render()
        self.say("рамок: %d — тяни дальше или «Сохранить всё»" % len(self.rects))

    def _new_name(self):
        pre = (self.en_prefix.get() or "roi").strip()
        n = 1; names = {r["name"] for r in self.rects}
        while ("%s%d" % (pre, n)) in names: n += 1
        return "%s%d" % (pre, n)

    def _commit(self):
        self.undo.append(copy.deepcopy(self.rects)); self.redo = []; self.undo = self.undo[-100:]

    def on_undo(self):
        if not self.undo: return
        self.redo.append(copy.deepcopy(self.rects))
        self.rects = self.undo.pop(); self.sel = None; self._render()

    def on_redo(self):
        if not self.redo: return
        self.undo.append(copy.deepcopy(self.rects))
        self.rects = self.redo.pop(); self.sel = None; self._render()

    def on_dup(self):
        if self.sel is None: return
        self._commit()
        r = copy.deepcopy(self.rects[self.sel])
        x0, y0, x1, y1 = r["px"]
        r["px"] = clamp_rect((x0 + 8, y0 + 8, x1 + 8, y1 + 8), *self.pil.size)
        r["name"] = self._new_name(); r["locked"] = False
        self.rects.append(r); self.sel = len(self.rects) - 1; self._render()

    def on_delete(self):
        if self.sel is None: return
        self._commit(); self.rects.pop(self.sel); self.sel = None; self._render()

    def on_clear(self):
        if not self.rects: return
        if not messagebox.askyesno("Очистить", "удалить все рамки?"): return
        self._commit(); self.rects = []; self.sel = None; self._render()

    def on_rename(self):
        if self.sel is None: return
        name = self.en_name.get().strip()
        if not name: return
        for i, r in enumerate(self.rects):
            if r["name"] == name and i != self.sel:
                messagebox.showwarning("Имя", "такое имя уже есть"); return
        self._commit(); self.rects[self.sel]["name"] = name
        self.rects[self.sel]["color"] = color_for(name); self._render()

    def on_color(self):
        if self.sel is None: return
        c = colorchooser.askcolor(color=self.rects[self.sel].get("color") or GRN)[1]
        if c:
            self._commit(); self.rects[self.sel]["color"] = c; self._render()

    def on_lock(self):
        if self.sel is None: return
        self._commit(); self.rects[self.sel]["locked"] = bool(self.v_lock.get()); self._render()

    def on_template(self):
        if self.pil is None:
            messagebox.showinfo("Шаблон", "сначала открой PNG"); return
        self._commit()
        have = {r["name"] for r in self.rects}
        w, h = self.pil.size
        for name, x0, y0, x1, y1 in TEMPLATE:
            if name in have: continue
            self.rects.append({"name": name, "px": clamp_rect((x0, y0, x1, y1), w, h),
                               "color": color_for(name)})
        self.sel = None; self._render()
        self.say("шаблон добавлен — подгони глазами и «Сохранить всё»")

    def on_open(self):
        p = filedialog.askopenfilename(filetypes=[("PNG", "*.png"), ("Все", "*.*")])
        if p: self.load_png(p)

    def on_save(self):
        if self.pil is None: return
        w, h = self.pil.size
        data = {"image_w": w, "image_h": h, "rois": {}}
        for r in self.rects:
            shape = r.get("shape", "rect")
            f = rs.to_frac(r["px"], shape, w, h)
            x0, y0, x1, y1 = r["px"]
            f.update({"x0": x0, "y0": y0, "x1": x1, "y1": y1,
                      "color": r.get("color") or color_for(r["name"]),
                      "locked": bool(r.get("locked"))})
            data["rois"][r["name"]] = f
        p = self.jsonpath or filedialog.asksaveasfilename(defaultextension=".json")
        if not p: return
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        self.jsonpath = p
        self.say("сохранено ВСЕ %d рамок: %s" % (len(self.rects), p))

    def on_load(self):
        if self.pil is None:
            messagebox.showinfo("JSON", "сначала открой PNG"); return
        p = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not p: return
        with open(p, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self._commit()
        w, h = self.pil.size
        self.rects = []
        for name, f in data.get("rois", {}).items():
            # LAB-ROI-FIX-EX1
            box, shape = rs.from_frac(f, w, h)
            self.rects.append({"name": name, "px": rs.clamp_box(box, w, h), "shape": shape,
                               "color": f.get("color") or color_for(name),
                               "locked": bool(f.get("locked"))})
        self.sel = None; self.jsonpath = p; self._render()
        self.say("загружено %d рамок" % len(self.rects))

    def _nudge(self, dx, dy):
        if self.sel is None or self.rects[self.sel].get("locked"): return
        self._commit()
        x0, y0, x1, y1 = self.rects[self.sel]["px"]
        self.rects[self.sel]["px"] = clamp_rect((x0 + dx, y0 + dy, x1 + dx, y1 + dy), *self.pil.size)
        self._render()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png"); ap.add_argument("--json")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(); return
    root = tk.Tk()
    App(root, a.png, a.json)
    root.mainloop()


if __name__ == "__main__":
    main()
