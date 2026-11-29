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
    vs = ttk.Scrollbar(box, orient="vertical", style="Andy.Vertical.TScrollbar", command=t.yview)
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
    sb = ttk.Scrollbar(wrap, orient="vertical", style="Andy.Vertical.TScrollbar", command=cv.yview)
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
    row.pack(fill="x", pady=1)
    if lw:
        ttk.Label(row, text=text, width=lw).pack(side="left")
    sv = tk.StringVar(value=str(var.get()))
    sc = tk.Scale(row, from_=lo, to=hi, orient="horizontal", variable=var, length=length,
                  showvalue=False, bg=P["bg"], fg=P["muted"], troughcolor=P["surf"],
                  activebackground=P["blue"], highlightthickness=0, bd=0,
                  sliderrelief="flat", width=10, repeatdelay=220, repeatinterval=45)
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
    row.pack(fill="x", pady=1)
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
    sb = ttk.Scrollbar(wrap, orient="vertical", style="Andy.Vertical.TScrollbar", command=tv.yview)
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
    row.pack(fill="x", pady=1)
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
    pr.pack(fill="x", pady=(1, 2))
    for j, v in enumerate(presets):
        pr.columnconfigure(j, weight=1, uniform="preset")
        ttk.Button(pr, text=str(v), style="Mini.TButton",
                   command=lambda a=v: put(a)).grid(row=0, column=j, sticky="ew", padx=1)
    return commit

def style_extras(root):
    s = ttk.Style(root)
    for o in ("Vertical", "Horizontal"):
        n = "Andy.%s.TScrollbar" % o
        s.configure(n, background=P["surf"], troughcolor=P["bg"], bordercolor=P["line"],
                    arrowcolor=P["muted"], darkcolor=P["surf"], lightcolor=P["surf"],
                    relief="flat", gripcount=0, width=12)
        s.map(n, background=[("pressed", P["sage"]), ("active", P["blue"])],
              arrowcolor=[("active", P["fg"])])
    s.configure("Andy.Horizontal.TProgressbar", troughcolor=P["surf"],
                bordercolor=P["line"], background=P["sage"], lightcolor=P["sage"],
                darkcolor=P["sage"], thickness=8)
    s.configure("Cell.TFrame", background=P["panel"])
    s.configure("Cap.TLabel", background=P["panel"], foreground=P["muted"])
    s.configure("Val.TLabel", background=P["panel"], foreground=P["fg"])


def scroll_pane(parent):
    wrap = ttk.Frame(parent)
    wrap.pack(fill="both", expand=True)
    cv = tk.Canvas(wrap, bg=P["bg"], highlightthickness=0, bd=0, yscrollincrement=20)
    sb = ttk.Scrollbar(wrap, orient="vertical", style="Andy.Vertical.TScrollbar", command=cv.yview)
    cv.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    cv.pack(side="left", fill="both", expand=True)
    inner = ttk.Frame(cv)
    win = cv.create_window((0, 0), window=inner, anchor="nw")
    inner.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
    cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))
    def wheel(e):
        up = getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0
        cv.yview_scroll(-1 if up else 1, "units")
        return "break"
    def attach(w):
        for ch in w.winfo_children():
            if isinstance(ch, (tk.Scale, ttk.Scale, tk.Entry, ttk.Entry, ttk.Combobox, tk.Text, ttk.Treeview)):
                continue
            for ev in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
                ch.bind(ev, wheel)
            attach(ch)
    for ev in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
        cv.bind(ev, wheel)
    return inner, cv, attach


COMPACT = (("Go.TButton", (6, 5)), ("Stop.TButton", (6, 5)),
           ("Dump.TButton", (6, 4)), ("Rec.TButton", (6, 4)),
           ("Cls.TButton", (5, 2)), ("CalmOn.TButton", (5, 2)),
           ("BiteOn.TButton", (5, 2)), ("Auto.TButton", (5, 2)),
           ("CheckOn.TButton", (4, 1)), ("CheckOff.TButton", (4, 1)),
           ("Mini.TButton", (2, 1)), ("TButton", (5, 2)))


def style_compact(root, cfg):
    s = ttk.Style(root)
    for name, pad in COMPACT:
        try:
            if name == "TButton" or s.lookup(name, "background"):
                s.configure(name, padding=pad)
        except Exception:
            pass
    try:
        s.configure("Andy.TCombobox", padding=2)
    except Exception:
        pass


def fit_window(win, body=None, want_w=468, want_h=700, x=0, y=0,
               min_w=420, min_h=470, gap=78):
    win.update_idletasks()
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    need = (body.winfo_reqheight() + 42) if body is not None else want_h
    h = max(min_h, min(int(need), sh - gap))
    w = max(min_w, min(int(want_w), sw - 40))
    win.geometry("%dx%d+%d+%d" % (w, h, x, y))
    win.minsize(min(min_w, w), min(min_h, sh - gap))
    return w, h


def flow(frame, pad=2, only=None):
    # Автоперенос детей фрейма по строкам. Дебаунс через after(), без after_idle-цикла.
    kids = list(frame.winfo_children()) if only is None else list(only)
    st = getattr(frame, "_flow", None)
    if st is None:
        st = {"kids": kids, "key": None, "job": None}
        frame._flow = st
        frame.bind("<Configure>", lambda e: st["sched"](), add="+")
    st["kids"] = kids
    st["key"] = None
    for w in kids:
        try:
            w.pack_forget()
        except Exception:
            pass

    def relayout():
        st["job"] = None
        try:
            if not frame.winfo_exists():
                return
            alive = [x for x in st["kids"] if x.winfo_exists()]
        except Exception:
            return
        if not alive:
            return
        avail = frame.winfo_width()
        if avail <= 1:
            avail = max(1, frame.winfo_reqwidth())
        rows, cur, used = [], [], 0
        for x in alive:
            try:
                need = x.winfo_reqwidth() + 2 * pad
            except Exception:
                continue
            if cur and used + need > avail:
                rows.append(cur)
                cur, used = [], 0
            cur.append(x)
            used += need
        if cur:
            rows.append(cur)
        key = (avail, tuple(tuple(id(x) for x in r) for r in rows))
        if key == st["key"]:
            return
        st["key"] = key
        for x in alive:
            try:
                x.grid_forget()
            except Exception:
                pass
        for r, row in enumerate(rows):
            for c, x in enumerate(row):
                try:
                    x.grid(row=r, column=c, padx=pad, pady=pad, sticky="w")
                except Exception:
                    pass
        for c in range(len(alive) + 2):
            frame.columnconfigure(c, weight=0, uniform="")

    def sched():
        if st["job"] is None:
            try:
                st["job"] = frame.after(25, relayout)
            except Exception:
                st["job"] = None

    st["relayout"] = relayout
    st["sched"] = sched
    sched()
    return relayout
