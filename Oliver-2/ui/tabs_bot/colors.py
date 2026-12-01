"""OLIVER-TAB-COLORS v1: редактор всех цветов превью.
Ползунки R/G/B + числовые окошки + живой квадрат + hex-код."""
import tkinter as tk
from tkinter import ttk
TITLE = "ЦВЕТ"
KEYS = [("ray_color", "жёлтая линия (луч)", "#ffd24a"),
        ("zone_color", "коридор поиска", "#8fc9a9"),
        ("active_color", "рамка TRACK/MINI", "#ff8c1a"),
        ("cast_color", "рамка ROI заброса", "#ff5ce1"),
        ("cast_box_color", "рамка найденной полосы", "#ff4040"),
        ("cursor_color", "курсор", "#4fc3f7"),
        ("mini_color", "рамка ROI мини-игры", "#7ee787"),
        ("det_box", "детальная рамка якоря", "#c96a4a"),
        ("det_roi", "детальная рамка ROI", "#5aa0d6"),
        ("det_cross", "детальный крестик", "#d9b26a")]
def _hex2rgb(h):
    h = h.lstrip("#")
    if len(h) != 6:
        return 255, 255, 255
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def _rgb2hex(r, g, b):
    return "#%02x%02x%02x" % (max(0,min(255,r)), max(0,min(255,g)), max(0,min(255,b)))
def build(parent, app):
    pv = app.cfg.setdefault("preview", {})
    ttk.Label(parent, text="ЦВЕТА ПРЕВЬЮ", style="Head.TLabel").pack(anchor="w", padx=8, pady=(8, 2))
    var = tk.StringVar(value=KEYS[0][0])
    cb = ttk.Combobox(parent, textvariable=var, state="readonly",
                      values=[k for k, _, _ in KEYS])
    cb.pack(fill="x", padx=8, pady=4)
    row = ttk.Frame(parent); row.pack(fill="x", padx=8, pady=4)
    sw = tk.Canvas(row, width=48, height=48, highlightthickness=1, highlightbackground="#2a3038")
    sw.pack(side="left")
    hexvar = tk.StringVar()
    ttk.Label(row, text="hex:").pack(side="left", padx=(8, 2))
    hexe = ttk.Entry(row, textvariable=hexvar, width=10)
    hexe.pack(side="left")
    chans = {}
    def paint():
        h = pv.get(var.get(), "#ffffff")
        sw.delete("all"); sw.create_rectangle(0, 0, 48, 48, fill=h, outline="")
        hexvar.set(h)
        r, g, b = _hex2rgb(h)
        for name, val in (("R", r), ("G", g), ("B", b)):
            chans[name][0].set(val); chans[name][1].set(str(val))
    def set_rgb(*_):
        try:
            r = int(chans["R"][1].get()); g = int(chans["G"][1].get()); b = int(chans["B"][1].get())
        except Exception:
            return
        pv[var.get()] = _rgb2hex(r, g, b)
        sw.delete("all"); sw.create_rectangle(0, 0, 48, 48, fill=pv[var.get()], outline="")
        hexvar.set(pv[var.get()]); app.save_soon()
    def set_hex(*_):
        h = hexvar.get().strip()
        if len(h.lstrip("#")) == 6:
            pv[var.get()] = h if h.startswith("#") else "#" + h
            paint(); app.save_soon()
    hexe.bind("<Return>", set_hex)
    for name in ("R", "G", "B"):
        fr = ttk.Frame(parent); fr.pack(fill="x", padx=8, pady=2)
        ttk.Label(fr, text=name, width=2).pack(side="left")
        sv = tk.IntVar(); ev = tk.StringVar()
        sc = tk.Scale(fr, from_=0, to=255, orient="horizontal", showvalue=False,
                      variable=sv, length=200,
                      command=lambda v, n=name: (chans[n][1].set(str(int(float(v)))), set_rgb()))
        sc.pack(side="left", fill="x", expand=True)
        e = ttk.Entry(fr, textvariable=ev, width=5); e.pack(side="left", padx=(6, 0))
        e.bind("<Return>", set_rgb)
        chans[name] = (sv, ev)
    cb.bind("<<ComboboxSelected>>", lambda e: paint())
    paint()
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="Меняй элемент сверху, крути R/G/B или впиши hex + Enter.\n"
                   "Квадрат слева показывает текущий цвет сразу.").pack(anchor="w", padx=8, pady=(6, 8))
