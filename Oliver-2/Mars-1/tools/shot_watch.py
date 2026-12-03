"""SHOT-WATCH v1 — ловля кадров горячей клавишей во время игры (DRY).
Маленькое окно слева от игры: статус + счётчики. F1 (XGrabKey) = снимок окна
игры в shots/<prefix>_NN.png с автонумерацией. В игру НЕ кликает и НЕ вводит:
только читает экран и перехватывает СВОЮ клавишу (игра её не получит).
Запуск: venv/bin/python tools/shot_watch.py --prefix cast
Гейт:   venv/bin/python tools/shot_watch.py --selftest
"""
import argparse
import glob
import os
import sys
import tkinter as tk
SHOT_WATCH_V1 = "SHOT-WATCH v1"
MARS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANDY = os.path.expanduser("~/Apps/Andy-8")
OLIVER = os.path.expanduser("~/Apps/Oliver-2")
BG = "#14161c"; PANEL = "#232833"; INK = "#e8ecf4"; MUT = "#8b93a7"; GOLD = "#f0b429"
def next_index(names, prefix):
    mx = 0
    for n in names:
        b = os.path.basename(n)
        if b.startswith(prefix + "_") and b.endswith(".png"):
            try:
                mx = max(mx, int(b[len(prefix) + 1:-4]))
            except ValueError:
                pass
    return mx + 1
def shot_name(outdir, prefix):
    names = glob.glob(os.path.join(outdir, prefix + "_*.png"))
    return os.path.join(outdir, "%s_%02d.png" % (prefix, next_index(names, prefix)))
def grab_mods():
    from Xlib import X
    return [0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask]
def selftest():
    import tempfile
    c = []
    c.append(("next_empty", next_index([], "cast") == 1))
    c.append(("next_seq", next_index(["cast_01.png", "cast_02.png"], "cast") == 3))
    c.append(("next_gap", next_index(["cast_01.png", "cast_07.png"], "cast") == 8))
    c.append(("next_other", next_index(["ring_05.png", "cast_02.png"], "cast") == 3))
    td = tempfile.mkdtemp()
    open(os.path.join(td, "cast_02.png"), "w").close()
    c.append(("name_next", os.path.basename(shot_name(td, "cast")) == "cast_03.png"))
    ok = True
    for n, res in c:
        print(("ok " if res else "FAIL ") + n)
        ok = ok and res
    if not ok:
        print("SELFTEST FAILED"); sys.exit(1)
    print("SELFTEST OK")
class Watch:
    def __init__(self, root, outdir, prefix, keysym):
        self.root = root
        self.outdir = outdir
        self.prefix = prefix
        self.session = 0
        self.last = ""
        self.xd = None
        self._xerr_flag = False
        self.root.title(SHOT_WATCH_V1 + " [MS]")
        self.root.geometry("300x180+0+24")
        self.root.configure(bg=BG)
        tk.Label(root, text="клавиша: %s = снять кадр" % keysym, bg=BG, fg=GOLD,
                 font=("TkDefaultFont", 10, "bold")).pack(pady=(8, 2))
        self.lb_sess = tk.Label(root, text="за сессию: 0", bg=BG, fg=INK)
        self.lb_sess.pack()
        self.lb_tot = tk.Label(root, text="", bg=BG, fg=INK)
        self.lb_tot.pack()
        self.lb_last = tk.Label(root, text="последний: —", bg=BG, fg=MUT)
        self.lb_last.pack()
        self.lb_st = tk.Label(root, text="", bg=BG, fg=MUT, wraplength=280)
        self.lb_st.pack(pady=2)
        bf = tk.Frame(root, bg=BG); bf.pack(pady=4)
        tk.Button(bf, text="снять", command=self.take_shot, bg=PANEL, fg=INK,
                  relief="flat", padx=10, pady=3).pack(side="left", padx=4)
        tk.Button(bf, text="выход", command=self.on_close, bg=GOLD, fg=BG,
                  relief="flat", padx=10, pady=3).pack(side="left", padx=4)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.bind_key(keysym)
        self.root.createfilehandler(self.xd.fileno(), tk.READABLE, self.on_x)
        self.refresh()
        self.say("слушаю %s — кликни по игре и играй" % keysym)
    def say(self, m):
        self.lb_st.config(text=m)
    def refresh(self):
        tot = len(glob.glob(os.path.join(self.outdir, self.prefix + "_*.png")))
        self.lb_sess.config(text="за сессию: %d" % self.session)
        self.lb_tot.config(text="всего %s_*.png: %d" % (self.prefix, tot))
        self.lb_last.config(text="последний: %s" % (self.last or "—"))
    def bind_key(self, keysym):
        from Xlib import display, X, XK
        self.X = X
        self.xd = display.Display()
        self.xroot = self.xd.screen().root
        self.keycode = self.xd.keysym_to_keycode(XK.string_to_keysym(keysym))
        if not self.keycode:
            raise SystemExit("не знаю клавишу %s" % keysym)
        self.xd.set_error_handler(self._xerr)
        for m in grab_mods():
            self.xroot.grab_key(self.keycode, m, False, X.GrabModeAsync, X.GrabModeAsync)
        self.xd.sync()
        if self._xerr_flag:
            raise SystemExit("клавишу %s уже держит другая программа — запусти с --key F5" % keysym)
        self.xroot.change_attributes(event_mask=X.KeyPressMask)
    def _xerr(self, d, e):
        self._xerr_flag = True
    def on_x(self, fd, mask):
        while self.xd.pending_events():
            e = self.xd.next_event()
            if e.type == self.X.KeyPress:
                self.take_shot()
    def take_shot(self):
        path = shot_name(self.outdir, self.prefix)
        try:
            sys.path.insert(0, OLIVER)
            from act import winfind
            sys.path.insert(0, os.path.join(ANDY, "tools"))
            from shot import pick_game
            import mss
            from PIL import Image
            w = pick_game(winfind.find("albion"))
            if w is None:
                self.say("окно игры не найдено — кадр пропущен")
                return
            region = {"left": int(w["x"]), "top": int(w["y"]),
                      "width": int(w["w"]), "height": int(w["h"])}
            with mss.MSS() as sct:
                s = sct.grab(region)
                im = Image.frombytes("RGB", s.size, s.bgra, "raw", "BGRX")
            im.save(path)
            self.session += 1
            self.last = os.path.basename(path)
            self.refresh()
            self.say("сохранён %s" % self.last)
        except Exception as ex:
            self.say("ошибка: %s" % ex)
    def on_close(self):
        try:
            if self.xd is not None:
                for m in grab_mods():
                    self.xroot.ungrab_key(self.keycode, m)
                self.xd.sync()
                self.root.deletefilehandler(self.xd.fileno())
                self.xd.close()
        except Exception:
            pass
        self.root.destroy()
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default="cast")
    ap.add_argument("--out", default=os.path.join(MARS, "shots"))
    ap.add_argument("--key", default="F1")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(); return
    os.makedirs(a.out, exist_ok=True)
    r = tk.Tk()
    try:
        Watch(r, a.out, a.prefix, a.key)
    except SystemExit as e:
        print(e); r.destroy(); return
    r.mainloop()
if __name__ == "__main__":
    main()
