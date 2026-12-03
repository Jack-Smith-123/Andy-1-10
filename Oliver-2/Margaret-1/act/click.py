# MARGARET-ACT-CLICK v2 HOLD
"""Ispolnitel klika: XTest fake_input + sync.
Kontrakt: Clicker().click(x, y, button=1). Chistyj, bez Tk/chasov.
"""
from Xlib import display, X
import time
from Xlib.ext import xtest


class Clicker:
    def __init__(self):
        self.dpy = display.Display()
        self.root = self.dpy.screen().root

    def click(self, x, y, button=1, hold_ms=60):
        xtest.fake_input(self.dpy, X.MotionNotify, x=int(x), y=int(y))
        self.dpy.sync()
        xtest.fake_input(self.dpy, X.ButtonPress, button, x=int(x), y=int(y))
        self.dpy.sync()
        time.sleep(max(0, int(hold_ms)) / 1000.0)
        xtest.fake_input(self.dpy, X.ButtonRelease, button, x=int(x), y=int(y))
        self.dpy.sync()
        return True
