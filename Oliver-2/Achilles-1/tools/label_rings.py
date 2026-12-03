"""RING-LABELER v1 — пакетная разметка кадров Mars-1 (DRY, только файлы).
Открывает папку кадров, листает стрелками, рамки на каждом, автосейв при switch.
"Сохранить всё" пишет по JSON на кадр в out-папку. Готовые JSON подхватываются.
Кадр без круга -> кнопка "нет круга" (негатив): reviewed=true, rois={}.
Запуск: venv/bin/python tools/label_rings.py
Гейт:   venv/bin/python tools/label_rings.py --selftest
"""
import argparse
import copy
import glob
import json
import os
import sys
import tkinter as tk
from PIL import Image, ImageTk
RING_LABELER_V1 = "RING-LABELER v1"
RING_LABELER_V2 = "RING-LABELER v2 classes+lock"
RING_LABELER_V3 = "RING-LABELER v3 tele+fire"
RING_LABELER_V4 = "RING-LABELER v4 castbar"
BG = "#14161c"; SURF = "#1d2129"; PANEL = "#232833"; INK = "#e8ecf4"; MUT = "#8b93a7"
GOLD = "#f0b429"; GRN = "#3ddc84"; LINE = "#39404f"
RED = "#ff4d4d"; ORG = "#ff8c1a"
MAG = "#ff4dd2"; YEL = "#ffd84d"
CYN = "#4dd4ff"; PNK = "#ff6ba3"
CLASSES = [("ring", GRN), ("hpbar", RED), ("hpframe", ORG), ("tele", MAG), ("fire", YEL), ("castbar", CYN), ("casticon", PNK)]
def class_color(name):
    n = str(name).lower()
    if n.startswith("hpbar"):
        return RED
    if n.startswith("hpframe"):
        return ORG
    if n.startswith("tele"):
        return MAG
    if n.startswith("fire"):
        return YEL
    if n.startswith("castbar"):
        return CYN
    if n.startswith("casticon"):
        return PNK
    return GRN
def pick_hit(rects, x, y, force_new):
    if force_new:
        return None
    for k in range(len(rects) - 1, -1, -1):
        r = rects[k]
        if not r.get("locked") and point_in_rect(r["px"], x, y):
            return k
    return None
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
def json_path(png, outdir):
    b = os.path.splitext(os.path.basename(png))[0]
    return os.path.join(outdir, b + ".json")
def strip_keys(o):
    if isinstance(o, dict):
        return {str(k).strip(): strip_keys(v) for k, v in o.items()}
    if isinstance(o, list):
        return [strip_keys(v) for v in o]
    return o
def load_doc(path, w, h):
    if not os.path.exists(path):
        return [], False, False
    d = strip_keys(json.load(open(path, encoding="utf-8")))
    rects = []
    for name, f in (d.get("rois") or {}).items():
        if "x0" in f:
            px = (int(f["x0"]), int(f["y0"]), int(f["x1"]), int(f["y1"]))
        else:
            px = from_frac(f, w, h)
        nm = str(name).strip()
        rects.append({"name": nm, "px": clamp_rect(px, w, h),
                      "color": str(f.get("color") or class_color(nm)).strip(),
                      "locked": bool(f.get("locked"))})
    neg = bool(d.get("negative"))
    rev = bool(d.get("reviewed")) or bool(rects)
    return rects, neg, rev
def make_doc(w, h, rects, negative):
    rois = {}
    for r in rects:
        f = to_frac(r["px"], w, h)
        x0, y0, x1, y1 = r["px"]
        f.update({"x0": x0, "y0": y0, "x1": x1, "y1": y1,
                  "color": r.get("color") or class_color(r["name"]),
                  "locked": bool(r.get("locked"))})
        rois[r["name"]] = f
    return {"image_w": w, "image_h": h, "reviewed": True,
            "negative": bool(negative), "rois": rois}
def status_mark(st):
    if st["rects"]:
        return "[x]"
    if st["negative"]:
        return "[o]"
    return "[ ]"
def step_index(i, n, d):
    if n <= 0:
        return 0
    return max(0, min(n - 1, i + d))
def selftest():
    import tempfile
    c = []
    c.append(("norm", norm_rect(5, 9, 1, 3) == (1, 3, 5, 9)))
    c.append(("clamp", clamp_rect((-5, -5, 2000, 2000), 100, 80) == (0, 0, 100, 80)))
    c.append(("valid", valid_rect((0, 0, 2, 2)) and not valid_rect((5, 5, 5, 5))))
    r = (10, 20, 30, 40)
    back = from_frac(to_frac(r, 1024, 768), 1024, 768)
    c.append(("frac", all(abs(a - b) <= 1 for a, b in zip(r, back))))
    c.append(("inside", point_in_rect((10, 10, 50, 50), 30, 30) and not point_in_rect((10, 10, 50, 50), 5, 5)))
    c.append(("corner", hit_corner((10, 10, 50, 50), 11, 11, 6) == 0 and hit_corner((10, 10, 50, 50), 49, 49, 6) == 2))
    c.append(("jpath", os.path.basename(json_path("/a/b/ring_07.png", "/out")) == "ring_07.json"))
    c.append(("strip", strip_keys({"rois ": {"ring1 ": {"x0 ": 1}}}) == {"rois": {"ring1": {"x0": 1}}}))
    rects = [{"name": "ring1", "px": (100, 200, 180, 260)}]
    t1 = os.path.join(tempfile.mkdtemp(), "t.json")
    json.dump(make_doc(1024, 768, rects, False), open(t1, "w", encoding="utf-8"))
    b1, n1, v1 = load_doc(t1, 1024, 768)
    c.append(("roundtrip", [(x["name"], x["px"]) for x in b1] == [(x["name"], x["px"]) for x in rects] and n1 is False and v1 is True))
    t2 = os.path.join(tempfile.mkdtemp(), "n.json")
    json.dump(make_doc(1024, 768, [], True), open(t2, "w", encoding="utf-8"))
    b2, n2, v2 = load_doc(t2, 1024, 768)
    c.append(("negative", b2 == [] and n2 is True and v2 is True))
    c.append(("missing", load_doc(t1 + ".none", 1024, 768) == ([], False, False)))
    c.append(("marks", status_mark({"rects": [1], "negative": False}) == "[x]" and status_mark({"rects": [], "negative": True}) == "[o]" and status_mark({"rects": [], "negative": False}) == "[ ]"))
    c.append(("step", step_index(0, 5, -1) == 0 and step_index(4, 5, 1) == 4 and step_index(2, 5, 1) == 3))
    c.append(("cls_color", class_color("ring1") == GRN and class_color("hpbar1") == RED and class_color("hpframe1") == ORG))
    c.append(("cls_new", class_color("tele1") == MAG and class_color("fire1") == YEL))
    t4 = os.path.join(tempfile.mkdtemp(), "T.json")
    json.dump(make_doc(1024, 768, [{"name": "tele1", "px": (5, 6, 60, 70), "color": MAG, "locked": False}], False), open(t4, "w", encoding="utf-8"))
    b4 = load_doc(t4, 1024, 768)[0]
    c.append(("tele_roundtrip", b4[0]["color"] == MAG and b4[0]["name"] == "tele1"))
    c.append(("cls_cast", class_color("castbar1") == CYN and class_color("casticon1") == PNK))
    t5 = os.path.join(tempfile.mkdtemp(), "C.json")
    json.dump(make_doc(1024, 768, [{"name": "castbar1", "px": (10, 11, 100, 20), "color": CYN, "locked": False}], False), open(t5, "w", encoding="utf-8"))
    b5 = load_doc(t5, 1024, 768)[0]
    c.append(("cast_roundtrip", b5[0]["color"] == CYN and b5[0]["name"] == "castbar1"))
    nest = [{"name": "hpframe1", "px": (0, 0, 100, 100), "locked": False},
            {"name": "hpbar1", "px": (10, 10, 40, 20), "locked": False}]
    c.append(("hit_inner", pick_hit(nest, 15, 15, False) == 1))
    c.append(("hit_outer", pick_hit(nest, 90, 90, False) == 0))
    c.append(("force_new", pick_hit(nest, 15, 15, True) is None))
    nest[0]["locked"] = True
    c.append(("locked_skip", pick_hit(nest, 90, 90, False) is None))
    t3 = os.path.join(tempfile.mkdtemp(), "L.json")
    json.dump(make_doc(1024, 768, [{"name": "hpbar1", "px": (10, 20, 30, 40), "color": RED, "locked": True}], False), open(t3, "w", encoding="utf-8"))
    b3 = load_doc(t3, 1024, 768)[0]
    c.append(("lock_roundtrip", b3[0]["locked"] is True and b3[0]["color"] == RED))
    ok = True
    for n, res in c:
        print(("ok " if res else "FAIL ") + n)
        ok = ok and res
    if not ok:
        print("SELFTEST FAILED"); sys.exit(1)
    print("SELFTEST OK")
class App:
    def __init__(self, root, pngs, outdir, prefix):
        self.root = root
        self.root.title(RING_LABELER_V1 + " [MS]")
        self.root.geometry("700x860+0+24")
        self.root.minsize(620, 640)
        self.root.configure(bg=BG)
        self.pngs = pngs
        self.outdir = outdir
        self.prefix = prefix
        self.i = 0
        self.states = {}
        self.pil = None; self.tkimg = None; self._key = None
        self.scale = 0.65
        self.sel = None; self.hover = None
        self.mode = None; self.start = None; self.orig = None; self.corner = None
        self._before = None; self._sync = False
        self.undo = []
        self._build()
        self._keys()
        self.set_class(self.prefix)
        self.load_all()
        self.show(0)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
    def _btn(self, p, t, cmd, acc=False):
        return tk.Button(p, text=t, command=cmd, bg=(GOLD if acc else PANEL),
                         fg=(BG if acc else INK), activebackground=LINE,
                         activeforeground=INK, relief="flat", bd=0, padx=8, pady=4,
                         highlightthickness=0, font=("TkDefaultFont", 9, "bold"))
    def _sb(self, p, o, cmd):
        return tk.Scrollbar(p, orient=o, command=cmd, bg=PANEL, troughcolor=BG,
                            activebackground=GOLD, highlightthickness=0, bd=0,
                            relief="flat", width=10, elementborderwidth=0)
    def _build(self):
        bar = tk.Frame(self.root, bg=BG); bar.pack(fill="x", padx=6, pady=(6, 2))
        self._btn(bar, "< пред", lambda: self.go(-1)).pack(side="left", padx=2)
        self._btn(bar, "след >", lambda: self.go(1)).pack(side="left", padx=2)
        self._btn(bar, "Сохранить всё", self.save_all, True).pack(side="left", padx=2)
        self._btn(bar, "нет круга (N)", self.on_negative).pack(side="left", padx=2)
        self.lb_file = tk.Label(bar, text="", bg=BG, fg=GOLD, anchor="w")
        self.lb_file.pack(side="left", padx=8)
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
        lists = tk.Frame(self.root, bg=BG); lists.pack(fill="x", padx=6, pady=4)
        li = tk.Frame(lists, bg=BG); li.pack(side="left", fill="both", expand=True)
        tk.Label(li, text="кадры", bg=BG, fg=MUT, anchor="w").pack(fill="x")
        self.lb_img = tk.Listbox(li, height=7, bg=SURF, fg=INK, selectbackground=GOLD,
                                 selectforeground=BG, relief="flat", highlightthickness=0,
                                 activestyle="none", exportselection=False)
        self.lb_img.pack(fill="both", expand=True)
        self.lb_img.bind("<<ListboxSelect>>", self.on_img_pick)
        lr = tk.Frame(lists, bg=BG); lr.pack(side="left", fill="both", expand=True, padx=(6, 0))
        tk.Label(lr, text="рамки текущего кадра", bg=BG, fg=MUT, anchor="w").pack(fill="x")
        self.lb_box = tk.Listbox(lr, height=7, bg=SURF, fg=INK, selectbackground=GRN,
                                 selectforeground=BG, relief="flat", highlightthickness=0,
                                 activestyle="none", exportselection=False)
        self.lb_box.pack(fill="both", expand=True)
        self.lb_box.bind("<<ListboxSelect>>", self.on_box_pick)
        cls = tk.Frame(self.root, bg=PANEL); cls.pack(fill="x", padx=6, pady=(4, 0))
        tk.Label(cls, text="класс:", bg=PANEL, fg=MUT).pack(side="left", padx=(4, 2))
        self.cls_btns = {}
        for i, (nm, cl) in enumerate(CLASSES):
            b = tk.Button(cls, text="%d %s" % (i + 1, nm), command=lambda n=nm: self.set_class(n),
                          bg=PANEL, fg=cl, activebackground=LINE, activeforeground=INK,
                          relief="flat", bd=0, padx=8, pady=4, highlightthickness=0,
                          font=("TkDefaultFont", 9, "bold"))
            b.pack(side="left", padx=2)
            self.cls_btns[nm] = b
        self._btn(cls, "lock (L)", self.on_lock).pack(side="left", padx=8)
        tk.Label(cls, text="Shift = новая поверх", bg=PANEL, fg=MUT).pack(side="left", padx=6)
        ctrl = tk.Frame(self.root, bg=PANEL); ctrl.pack(fill="x", padx=6, pady=4)
        tk.Label(ctrl, text="зум", bg=PANEL, fg=MUT).pack(side="left")
        self.sc_zoom = tk.Scale(ctrl, from_=0.15, to=3.0, resolution=0.05, orient="horizontal",
                                bg=PANEL, fg=INK, troughcolor=BG, highlightthickness=0,
                                activebackground=GOLD, length=170, showvalue=False,
                                command=lambda v: self.set_zoom(float(v)))
        self.sc_zoom.set(self.scale); self.sc_zoom.pack(side="left", padx=4)
        tk.Label(ctrl, text="префикс", bg=PANEL, fg=MUT).pack(side="left", padx=(8, 2))
        self.en_prefix = tk.Entry(ctrl, width=8, bg=BG, fg=INK, relief="flat",
                                  insertbackground=GOLD, highlightthickness=0)
        self.en_prefix.insert(0, self.prefix); self.en_prefix.pack(side="left")
        self._btn(ctrl, "удалить", self.on_delete).pack(side="left", padx=6)
        self._btn(ctrl, "undo", self.on_undo).pack(side="left", padx=2)
        self.status = tk.Label(self.root, text="", anchor="w", bg=BG, fg=MUT)
        self.status.pack(fill="x", padx=6, pady=(0, 6))
    def _keys(self):
        def guard(e):
            return isinstance(self.root.focus_get(), tk.Entry)
        self.root.bind("<Left>", lambda e: (not guard(e)) and self.go(-1))
        self.root.bind("<Right>", lambda e: (not guard(e)) and self.go(1))
        self.root.bind("<Delete>", lambda e: (not guard(e)) and self.on_delete())
        self.root.bind("<Control-z>", lambda e: (not guard(e)) and self.on_undo())
        self.root.bind("<Control-s>", lambda e: self.save_all())
        for i, (nm, _cl) in enumerate(CLASSES):
            self.root.bind(str(i + 1), lambda e, n=nm: (not guard(e)) and self.set_class(n))
        self.root.bind("l", lambda e: (not guard(e)) and self.on_lock())
        self.root.bind("L", lambda e: (not guard(e)) and self.on_lock())
        self.root.bind("n", lambda e: (not guard(e)) and self.on_negative())
        self.root.bind("N", lambda e: (not guard(e)) and self.on_negative())
    def say(self, m):
        self.status.config(text=m)
    def cur(self):
        return self.states[self.pngs[self.i]]
    def load_all(self):
        for p in self.pngs:
            with Image.open(p) as im:
                w, h = im.size
            rects, neg, rev = load_doc(json_path(p, self.outdir), w, h)
            self.states[p] = {"w": w, "h": h, "rects": rects, "negative": neg,
                              "reviewed": rev, "dirty": False}
    def save_one(self, i, quiet=False):
        p = self.pngs[i]
        st = self.states[p]
        if not st["dirty"]:
            return False
        st["dirty"] = False
        if not (st["rects"] or st["negative"]):
            return False
        path = json_path(p, self.outdir)
        doc = make_doc(st["w"], st["h"], st["rects"], st["negative"])
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=2)
        st["reviewed"] = True
        if not quiet:
            self.say("сохранено: " + os.path.basename(path))
        return True
    def save_all(self):
        n = 0
        for i in range(len(self.pngs)):
            st = self.states[self.pngs[i]]
            if st["rects"] or st["negative"]:
                st["dirty"] = True
                if self.save_one(i, quiet=True):
                    n += 1
        self._refresh_imgs()
        self.say("сохранено кадров: %d -> %s" % (n, self.outdir))
    def on_close(self):
        self.save_all()
        self.root.destroy()
    def show(self, i):
        self.save_one(self.i, quiet=True)
        self.i = i
        p = self.pngs[i]
        self.pil = Image.open(p).convert("RGB")
        self.tkimg = None; self._key = None
        self.sel = None; self.hover = None; self.undo = []
        self.mode = None; self._before = None
        self._redraw()
        self._refresh_boxes()
        self._refresh_imgs()
        self.lb_file.config(text=os.path.basename(p))
        self.say("кадр %d из %d" % (i + 1, len(self.pngs)))
    def go(self, d):
        j = step_index(self.i, len(self.pngs), d)
        if j == self.i:
            self.say("край списка кадров")
            return
        self.show(j)
    def _img(self):
        w, h = self.pil.size
        sw, sh = max(1, int(w * self.scale)), max(1, int(h * self.scale))
        if self._key != (sw, sh) or self.tkimg is None:
            self.tkimg = ImageTk.PhotoImage(self.pil.resize((sw, sh)))
            self._key = (sw, sh)
        return sw, sh
    def _redraw(self):
        if self.pil is None:
            return
        sw, sh = self._img()
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.tkimg)
        self.canvas.config(scrollregion=(0, 0, sw, sh))
        st = self.cur()
        for k, r in enumerate(st["rects"]):
            x0, y0, x1, y1 = [v * self.scale for v in r["px"]]
            act = (k == self.sel) or (k == self.hover)
            col = GOLD if act else (r.get("color") or class_color(r["name"]))
            self.canvas.create_rectangle(x0, y0, x1, y1, outline=col, width=(3 if act else 2))
            self.canvas.create_text(x0 + 3, y0 + 3, anchor="nw", text=r["name"],
                                    fill=col, font=("TkDefaultFont", 8, "bold"))
            if k == self.sel:
                for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                    self.canvas.create_rectangle(cx - 3, cy - 3, cx + 3, cy + 3, fill=INK, outline=col)
    def _refresh_boxes(self):
        self._sync = True
        self.lb_box.delete(0, "end")
        st = self.cur()
        for r in st["rects"]:
            x0, y0, x1, y1 = r["px"]
            self.lb_box.insert("end", "%s%s (%d,%d)-(%d,%d)" % ("[L] " if r.get("locked") else "", r["name"], x0, y0, x1, y1))
            self.lb_box.itemconfig("end", foreground=(r.get("color") or class_color(r["name"])))
        if st["negative"]:
            self.lb_box.insert("end", "НЕГАТИВ: круга нет")
        if self.sel is not None and self.sel < len(st["rects"]):
            self.lb_box.selection_clear(0, "end")
            self.lb_box.selection_set(self.sel)
        self._sync = False
    def _refresh_imgs(self):
        self._sync = True
        self.lb_img.delete(0, "end")
        done = 0
        for p in self.pngs:
            st = self.states[p]
            m = status_mark(st)
            if m != "[ ]":
                done += 1
            self.lb_img.insert("end", "%s %s" % (m, os.path.basename(p)))
        self.lb_img.selection_clear(0, "end")
        self.lb_img.selection_set(self.i)
        self.lb_img.see(self.i)
        self._sync = False
        self.lb_file.config(text="%s   размечено %d/%d" % (os.path.basename(self.pngs[self.i]), done, len(self.pngs)))
    def _render(self):
        self._redraw()
        self._refresh_boxes()
    def on_img_pick(self, e):
        if self._sync:
            return
        s = self.lb_img.curselection()
        if s and s[0] != self.i:
            self.show(s[0])
    def on_box_pick(self, e):
        if self._sync:
            return
        s = self.lb_box.curselection()
        if s and s[0] < len(self.cur()["rects"]):
            self.sel = s[0]
            self._redraw()
    def set_zoom(self, v):
        self.scale = max(0.15, min(3.0, v))
        self._redraw()
    def _img_xy(self, e):
        return (self.canvas.canvasx(e.x) / self.scale, self.canvas.canvasy(e.y) / self.scale)
    def on_press(self, e):
        if self.pil is None:
            return
        self.canvas.focus_set()
        x, y = self._img_xy(e)
        st = self.cur()
        tol = max(6.0, 8.0 / self.scale)
        self._before = (copy.deepcopy(st["rects"]), st["negative"])
        force_new = bool(int(e.state) & 0x0001)
        if (not force_new) and self.sel is not None and self.sel < len(st["rects"]) and not st["rects"][self.sel].get("locked"):
            c = hit_corner(st["rects"][self.sel]["px"], x, y, tol)
            if c is not None:
                self.mode = "resize"; self.corner = c
                self.orig = st["rects"][self.sel]["px"]; self.start = (x, y)
                return
        k = pick_hit(st["rects"], x, y, force_new)
        if k is not None:
            self.sel = k; self.mode = "move"
            self.orig = st["rects"][k]["px"]; self.start = (x, y)
            self._render()
            return
        self.mode = "new"; self.start = (x, y)
        nm = self._new_name()
        st["rects"].append({"name": nm, "px": norm_rect(x, y, x, y),
                            "color": class_color(nm), "locked": False})
        st["negative"] = False
        self.sel = len(st["rects"]) - 1
        self._render()
    def on_motion(self, e):
        if self.pil is None or self.mode is None:
            return
        x, y = self._img_xy(e)
        st = self.cur()
        w, h = st["w"], st["h"]
        if self.mode == "new":
            st["rects"][self.sel]["px"] = clamp_rect(norm_rect(self.start[0], self.start[1], x, y), w, h)
        elif self.mode == "move":
            dx, dy = x - self.start[0], y - self.start[1]
            x0, y0, x1, y1 = self.orig
            st["rects"][self.sel]["px"] = clamp_rect((x0 + dx, y0 + dy, x1 + dx, y1 + dy), w, h)
        elif self.mode == "resize":
            x0, y0, x1, y1 = self.orig
            if self.corner == 0: x0, y0 = x, y
            elif self.corner == 1: x1, y0 = x, y
            elif self.corner == 2: x1, y1 = x, y
            else: x0, y1 = x, y
            st["rects"][self.sel]["px"] = clamp_rect(norm_rect(x0, y0, x1, y1), w, h)
        self._redraw()
    def on_release(self, e):
        if self.pil is None or self.mode is None:
            return
        st = self.cur()
        if self.mode == "new" and not valid_rect(st["rects"][self.sel]["px"]):
            st["rects"].pop(); self.sel = None
        elif self._before is not None and self._before != (st["rects"], st["negative"]):
            self.undo.append(self._before); self.undo = self.undo[-100:]
        self.mode = None; self._before = None
        st["dirty"] = True
        self._render()
        self.save_one(self.i, quiet=True)
        self._refresh_imgs()
    def set_class(self, nm):
        self.en_prefix.delete(0, "end")
        self.en_prefix.insert(0, nm)
        cmap = dict(CLASSES)
        for k, b in self.cls_btns.items():
            b.config(bg=(GOLD if k == nm else PANEL), fg=(BG if k == nm else cmap[k]))
        self.say("класс: " + nm)
    def on_lock(self):
        st = self.cur()
        if self.sel is None or self.sel >= len(st["rects"]):
            self.say("сначала выбери рамку")
            return
        r = st["rects"][self.sel]
        self.undo.append((copy.deepcopy(st["rects"]), st["negative"]))
        r["locked"] = not bool(r.get("locked"))
        st["dirty"] = True
        self._render()
        self.save_one(self.i, quiet=True)
        self._refresh_imgs()
        self.say(("замок ВКЛ: " if r["locked"] else "замок снят: ") + r["name"])
    def _new_name(self):
        st = self.cur()
        pre = (self.en_prefix.get() or "ring").strip()
        n = 1
        names = {r["name"] for r in st["rects"]}
        while ("%s%d" % (pre, n)) in names:
            n += 1
        return "%s%d" % (pre, n)
    def on_delete(self):
        st = self.cur()
        if self.sel is None or self.sel >= len(st["rects"]):
            return
        self.undo.append((copy.deepcopy(st["rects"]), st["negative"]))
        st["rects"].pop(self.sel); self.sel = None; st["dirty"] = True
        self._render()
        self.save_one(self.i, quiet=True)
        self._refresh_imgs()
    def on_undo(self):
        if not self.undo:
            return
        st = self.cur()
        rects, neg = self.undo.pop()
        st["rects"] = rects; st["negative"] = neg; st["dirty"] = True
        self.sel = None
        self._render()
        self.save_one(self.i, quiet=True)
        self._refresh_imgs()
    def on_negative(self):
        st = self.cur()
        self.undo.append((copy.deepcopy(st["rects"]), st["negative"]))
        if st["negative"]:
            st["negative"] = False
        else:
            st["negative"] = True
            st["rects"] = []; self.sel = None
        st["dirty"] = True
        self._render()
        self.save_one(self.i, quiet=True)
        self._refresh_imgs()
        self.say("НЕГАТИВ: круга нет" if st["negative"] else "негатив снят")
def main():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.path.join(root_dir, "shots"))
    ap.add_argument("--out", default=os.path.join(root_dir, "data", "rings"))
    ap.add_argument("--pattern", default="ring_*.png")
    ap.add_argument("--prefix", default="ring")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(); return
    pngs = sorted(glob.glob(os.path.join(a.shots, a.pattern)))
    if not pngs:
        print("нет кадров по маске %s в %s" % (a.pattern, a.shots)); sys.exit(1)
    os.makedirs(a.out, exist_ok=True)
    r = tk.Tk()
    App(r, pngs, a.out, a.prefix)
    r.mainloop()
if __name__ == "__main__":
    main()
