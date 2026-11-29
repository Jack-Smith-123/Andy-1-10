"""Индикатор занятости для всех окон: бегунок + текст + счётчик времени."""
import threading
import time
from tkinter import ttk

REG = {}
LOCK = {"n": 0}


def attach(win):
    h = REG.get(win)
    if h is not None:
        return h
    from ui.widgets import style_extras
    try:
        style_extras(win)
    except Exception:
        pass
    bar = ttk.Frame(win)
    lab = ttk.Label(bar, text="готово", style="Dim.TLabel")
    lab.pack(side="left", padx=(8, 6))
    pb = ttk.Progressbar(bar, mode="indeterminate", length=140,
                         style="Andy.Horizontal.TProgressbar")
    pb.pack(side="left", padx=(0, 8), pady=3)
    kids = [k for k in win.winfo_children() if k is not bar]
    if kids:
        bar.pack(side="bottom", fill="x", before=kids[0])
    else:
        bar.pack(side="bottom", fill="x")
    h = dict(bar=bar, lab=lab, pb=pb, t0=time.perf_counter())
    REG[win] = h
    return h


def show(win, text):
    h = attach(win)
    h["t0"] = time.perf_counter()
    try:
        h["lab"].configure(text=text)
        h["pb"].start(12)
    except Exception:
        pass
    return h


def tick(win, text):
    h = REG.get(win)
    if not h:
        return
    try:
        h["lab"].configure(text="%s · %.1f с" % (text, time.perf_counter() - h["t0"]))
    except Exception:
        pass


def hide(win, note="готово"):
    h = REG.get(win)
    if not h:
        return
    try:
        h["pb"].stop()
        h["lab"].configure(text="%s · %.0f мс"
                           % (note, (time.perf_counter() - h["t0"]) * 1000.0))
    except Exception:
        REG.pop(win, None)


def call(win, text, fn):
    """fn считается в рабочем потоке; окно живое, бегунок бежит, время идёт."""
    if LOCK["n"]:
        return fn()
    box = {}

    def worker():
        try:
            box["r"] = fn()
        except BaseException as e:
            box["e"] = e
        box["done"] = True

    LOCK["n"] += 1
    show(win, text)
    threading.Thread(target=worker, daemon=True).start()
    try:
        while not box.get("done"):
            try:
                win.update()
            except Exception:
                break
            tick(win, text)
            time.sleep(0.012)
    finally:
        LOCK["n"] -= 1
        hide(win)
    if "e" in box:
        raise box["e"]
    return box.get("r")
