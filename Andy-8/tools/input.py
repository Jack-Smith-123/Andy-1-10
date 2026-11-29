"""Лог реального ввода: ЛКМ и F3 с монотонными метками. python tools/input.py [секунд]"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from Xlib import display, XK

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 180.0
    d = display.Display()
    root = d.screen().root
    kc = d.keysym_to_keycode(XK.XK_F3)
    bi, bt = kc // 8, kc % 8
    out = os.path.join(ROOT, "logs", "input.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    end = time.monotonic() + dur
    n = 0
    print("пишу %s, %.0f с — Ctrl+C чтобы остановить" % (out, dur))
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("# t_monotonic ЛКМ F3\n")
        try:
            while time.monotonic() < end:
                t = time.monotonic()
                mask = root.query_pointer().mask
                km = d.query_keymap()
                fh.write("%.4f %d %d\n" % (t, 1 if mask & 256 else 0,
                                           1 if (km[bi] >> bt) & 1 else 0))
                n += 1
                if n % 50 == 0:
                    fh.flush()
                time.sleep(0.02)
        except KeyboardInterrupt:
            pass
    print("отсчётов %d -> %s" % (n, out))


main()
