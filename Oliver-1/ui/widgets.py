"""OLIVER-WIDGETS v1: общий вид и поведение всех ползунков настроек.
enhance(root) находит КАЖДЫЙ tk.Scale в вкладке и добавляет:
  · колесо мыши над ползунком/полем меняет значение (X11: Button-4/5, иначе MouseWheel);
  · числовое поле СПРАВА от ползунка: вписал число + Enter (или ушёл фокусом) — применилось;
  · все поля стоят в одной колонке: фиксированная длина ползунка + одинаковые отступы,
    поэтому левый край окошек совпадает во всех вкладках.
Значение поля и ползунок синхронны в обе стороны. Ничего не ломает: исходный
command ползунка (запись в конфиг + подпись) вызывается как раньше.
"""
import tkinter as tk
from tkinter import ttk
from ui.tokens import P

SCALE_LEN = 250
ENTRY_W = 7
ROW_PADX = 10
GAP = 12
MIN_SPAN = 0.02

def style(root):
    st = ttk.Style(root)
    try:
        st.configure("TEntry", fieldbackground=P["deep"], foreground=P["ink"],
                     insertcolor=P["ink"], bordercolor=P["muted"],
                     lightcolor=P["deep"], darkcolor=P["deep"])
        st.configure("Vertical.TScrollbar", gripcount=0, background=P["muted"],
                     troughcolor=P["deep"], bordercolor=P["deep"],
                     arrowcolor=P["ink"], lightcolor=P["muted"], darkcolor=P["muted"])
        st.map("Vertical.TScrollbar", background=[("active", P["accent"])])
    except tk.TclError:
        pass

def _bounds(s):
    return float(s.cget("from")), float(s.cget("to"))

def _step(s):
    try:
        return max(0.001, float(s.cget("resolution")))
    except Exception:
        return 1.0

def _fmt(s, v):
    lo, hi = _bounds(s)
    v = min(hi, max(lo, float(v)))
    return str(int(round(v))) if _step(s) >= 1 else ("%g" % round(v, 3))

def _scales(w):
    out = []
    for ch in w.winfo_children():
        if isinstance(ch, tk.Scale):
            out.append(ch)
        out.extend(_scales(ch))
    return out

def enhance(root, app=None):
    style(root)
    for s in _scales(root):
        _wrap(s)

def _wrap(s):
    if getattr(s, "_oliver_wrapped", False):
        return
    s._oliver_wrapped = True
    master = s.master
    row = ttk.Frame(master)
    try:
        info = s.pack_info()
        slaves = master.pack_slaves()
        i = slaves.index(s)
        before = slaves[i + 1] if i + 1 < len(slaves) else None
        s.pack_forget()
        row.pack(side="top", anchor="w", padx=ROW_PADX, pady=(0, 2), before=before)
    except tk.TclError:
        try:
            gi = s.grid_info()
            s.grid_forget()
            row.grid(row=gi.get("row", 0), column=gi.get("column", 0),
                     sticky="w", padx=ROW_PADX, pady=(0, 2))
        except tk.TclError:
            row.pack(side="top", anchor="w", padx=ROW_PADX)
    s.configure(length=SCALE_LEN, showvalue=False, bd=0, highlightthickness=0,
                sliderlength=18, width=10, troughcolor=P["deep"],
                background=P["muted"], activebackground=P["accent"])
    s.pack(in_=row, side="left")
    en = ttk.Entry(row, width=ENTRY_W, justify="left")
    en.pack(side="left", padx=(GAP, 0))
    orig = s.cget("command")

    def push(v):
        if orig:
            try:
                s.tk.call(orig, str(v))
            except Exception:
                pass
        try:
            if s.focus_get() is not en:
                en.delete(0, "end")
                en.insert(0, _fmt(s, v))
        except tk.TclError:
            pass

    s.configure(command=lambda v: push(v))

    def apply(_=None):
        txt = en.get().strip().replace(",", ".")
        try:
            v = float(txt)
        except ValueError:
            push(s.get())
            return
        lo, hi = _bounds(s)
        s.set(min(hi, max(lo, v)))
        en.delete(0, "end")
        en.insert(0, _fmt(s, s.get()))

    en.bind("<Return>", apply)
    en.bind("<FocusOut>", apply)
    en.bind("<Escape>", lambda e: (push(s.get()), s.focus_set()))

    def wheel(e):
        d = 1 if (getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0) else -1
        lo, hi = _bounds(s)
        s.set(min(hi, max(lo, float(s.get()) + d * _step(s))))
        return "break"

    for w in (s, en):
        w.bind("<Button-4>", wheel)
        w.bind("<Button-5>", wheel)
        w.bind("<MouseWheel>", wheel)
    push(s.get())
