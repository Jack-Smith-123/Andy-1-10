import tkinter as tk
from tkinter import ttk
from ui import tokens
from ui.tokens import P, TAGS, font


def check_button(parent, text, var, on="CheckOn.TButton", off="CheckOff.TButton"):
    """Галочка как кнопка: [x] / [ ]. Никакого системного белого индикатора."""
    b = ttk.Button(parent)

    def paint(*_):
        try:
            v = bool(var.get())
        except Exception:
            v = False
        b.configure(text=("[x]  " if v else "[ ]  ") + text, style=on if v else off)

    b.configure(command=lambda: var.set(not bool(var.get())))
    paint()
    var.trace_add("write", paint)
    return b


def topmost_ctl(parent, win, var, text="поверх всех окон"):
    def sync(*_):
        try:
            if win.winfo_exists():
                win.attributes("-topmost", bool(var.get()))
        except Exception:
            pass
    var.trace_add("write", sync)
    sync()
    return check_button(parent, text, var)


def text_area(parent, cfg, wrap="word", height=8):
    box = ttk.Frame(parent)
    box.pack(fill="both", expand=True)
    t = tk.Text(box, height=height, bg=P["panel"], fg=P["fg"], insertbackground=P["blue"],
                bd=0, font=font(cfg, -1, mono=True), wrap=wrap,
                selectbackground=P["sel"], selectforeground=P["fg"],
                highlightthickness=0, padx=6, pady=4)
    vs = ttk.Scrollbar(box, orient="vertical", command=t.yview)
    t.configure(yscrollcommand=vs.set)
    vs.pack(side="right", fill="y")
    t.pack(side="left", fill="both", expand=True)
    for tag, key in TAGS.items():
        t.tag_configure(tag, foreground=P[key])
    return t


def scroll_area(parent):
    wrap = ttk.Frame(parent)
    wrap.pack(fill="both", expand=True)
    cv = tk.Canvas(wrap, bg=P["bg"], highlightthickness=0, bd=0, yscrollincrement=18)
    sb = ttk.Scrollbar(wrap, orient="vertical", command=cv.yview)
    cv.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    cv.pack(side="left", fill="both", expand=True)
    inner = ttk.Frame(cv)
    win = cv.create_window((0, 0), window=inner, anchor="nw")
    inner.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
    cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))

    def wheel(e):
        n = getattr(e, "num", 0)
        d = -1 if n == 4 else (1 if n == 5 else (-1 if getattr(e, "delta", 0) > 0 else 1))
        cv.yview_scroll(d, "units")
        return "break"

    for w in (cv, inner):
        for ev in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
            w.bind(ev, wheel)
    return inner


def num_row(parent, cfg, text, var, lo, hi, length=130, lw=16, reg=None):
    row = ttk.Frame(parent)
    row.pack(fill="x", pady=2)
    if lw:
        ttk.Label(row, text=text, width=lw).pack(side="left")
    sv = tk.StringVar(value=str(var.get()))
    sc = tk.Scale(row, from_=lo, to=hi, orient="horizontal", variable=var, length=length,
                  showvalue=False, bg=P["bg"], fg=P["muted"], troughcolor=P["surf"],
                  activebackground=P["blue"], highlightthickness=0, bd=0,
                  sliderrelief="flat", width=12, repeatdelay=220, repeatinterval=45)
    sc.pack(side="left", padx=(0, 6))
    en = tk.Entry(row, textvariable=sv, width=6, bg=P["surf"], fg=P["fg"],
                  insertbackground=P["blue"], relief="flat", justify="center",
                  font=font(cfg, 0, mono=True), highlightthickness=1,
                  highlightbackground=P["line"], highlightcolor=P["blue"])
    en.pack(side="left")

    def sync(*_):
        try:
            sv.set(str(var.get()))
        except Exception:
            pass

    var.trace_add("write", sync)

    def commit(e=None):
        try:
            v = int(float(sv.get().strip().replace(",", ".")))
        except Exception:
            v = var.get()
        var.set(max(lo, min(hi, v)))
        sync()
        return "break"

    for ev in ("<Return>", "<KP_Enter>", "<FocusOut>"):
        en.bind(ev, commit)
    en.bind("<Up>", lambda e: (var.set(min(hi, var.get() + 1)), "break")[1])
    en.bind("<Down>", lambda e: (var.set(max(lo, var.get() - 1)), "break")[1])

    def wheel(e):
        up = getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0
        var.set(max(lo, min(hi, var.get() + (1 if up else -1))))
        return "break"

    for ev in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
        sc.bind(ev, wheel)
        en.bind(ev, wheel)
    if reg is not None:
        reg.append(commit)
    return row


def choice_row(parent, text, var, values, lw=16):
    row = ttk.Frame(parent)
    row.pack(fill="x", pady=2)
    ttk.Label(row, text=text, width=lw).pack(side="left")
    cb = ttk.Combobox(row, textvariable=var, values=list(values), state="readonly",
                      width=12, style="Andy.TCombobox", font=font({}, 0) if False else None)
    cb.pack(side="left")
    return cb


def table(parent, cols, widths, height=12):
    k = tokens.SCALE
    wrap = ttk.Frame(parent)
    wrap.pack(fill="both", expand=True)
    tv = ttk.Treeview(wrap, columns=cols, show="headings", height=height,
                      selectmode="extended")
    sb = ttk.Scrollbar(wrap, orient="vertical", command=tv.yview)
    tv.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    tv.pack(side="left", fill="both", expand=True)
    for c in cols:
        tv.heading(c, text=c)
        tv.column(c, width=int(widths.get(c, 70) * k), anchor="center")
    for nm, key in (("bite", "clay"), ("idle", "sage"), ("bad", "sand"),
                    ("ok", "moss"), ("off", "muted"), ("surf", "blue")):
        tv.tag_configure(nm, foreground=P[key])
    return tv


def count_row(parent, cfg, text, var, lo=1, hi=600, length=120, lw=7,
              presets=(30, 60, 120, 300, 600, 1200)):
    """Ползунок до hi, но в поле можно вписать ЛЮБОЕ число >= lo."""
    row = ttk.Frame(parent)
    row.pack(fill="x", pady=2)
    if lw:
        ttk.Label(row, text=text, width=lw).pack(side="left")
    guard = {"on": False}
    sv = tk.StringVar(value=str(var.get()))
    scv = tk.IntVar(value=max(lo, min(hi, int(var.get()))))

    def put(v):
        v = max(lo, int(v))
        guard["on"] = True
        try:
            var.set(v)
            sv.set(str(v))
            scv.set(max(lo, min(hi, v)))
        finally:
            guard["on"] = False

    def from_slider(_v):
        if not guard["on"]:
            put(int(float(_v)))

    sc = tk.Scale(row, from_=lo, to=hi, orient="horizontal", variable=scv,
                  command=from_slider, showvalue=False, bg=P["bg"], fg=P["muted"],
                  troughcolor=P["surf"], activebackground=P["blue"],
                  highlightthickness=0, bd=0, sliderrelief="flat", width=12,
                  length=length, repeatdelay=220, repeatinterval=45)
    sc.pack(side="left", padx=(0, 6))
    en = tk.Entry(row, textvariable=sv, width=7, bg=P["surf"], fg=P["fg"],
                  insertbackground=P["blue"], relief="flat", justify="center",
                  font=font(cfg, 0, mono=True), highlightthickness=1,
                  highlightbackground=P["line"], highlightcolor=P["blue"])
    en.pack(side="left")

    def commit(e=None):
        try:
            v = int(float(sv.get().strip().replace(",", ".")))
        except Exception:
            v = int(var.get())
        put(v)
        return "break"

    for ev in ("<Return>", "<KP_Enter>", "<FocusOut>"):
        en.bind(ev, commit)
    en.bind("<Up>", lambda e: (put(int(var.get()) + 1), "break")[1])
    en.bind("<Down>", lambda e: (put(int(var.get()) - 1), "break")[1])

    def wheel(e):
        up = getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0
        put(int(var.get()) + (1 if up else -1))
        return "break"

    for ev in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
        sc.bind(ev, wheel)
        en.bind(ev, wheel)
    pr = ttk.Frame(parent)
    pr.pack(fill="x", pady=(2, 2))
    ttk.Label(pr, text="", width=lw).pack(side="left")
    for v in presets:
        ttk.Button(pr, text=str(v), style="Mini.TButton", width=5,
                   command=lambda a=v: put(a)).pack(side="left", padx=1)
    return commit
