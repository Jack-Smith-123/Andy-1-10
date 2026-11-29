"""Проверка: блокирует ли flow() цикл событий Tk."""
import os, sys, tkinter as tk
from tkinter import ttk
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ui.widgets import flow

root = tk.Tk()
root.withdraw()
win = tk.Toplevel(root)
win.geometry("420x220+120+120")
nb = ttk.Notebook(win)
nb.pack(fill="both", expand=True)
t1, t2 = ttk.Frame(nb), ttk.Frame(nb)
nb.add(t1, text="vidimaya")
nb.add(t2, text="skrytaya")
for f in (t1, t2):
    bar = ttk.Frame(f)
    bar.pack(fill="x")
    for i in range(8):
        ttk.Button(bar, text="knopka %d" % i).pack(side="left")
    flow(bar)

def ok():
    print("ЦИКЛ СОБЫТИЙ ЖИВ: watchdog сработал")
    root.destroy()

root.after(1200, ok)
root.mainloop()
print("ВЫХОД НОРМАЛЬНО")
