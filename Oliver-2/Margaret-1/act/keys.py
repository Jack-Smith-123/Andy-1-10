# MARGARET-ACT-KEYS v1
"""Ispolnitel klavish: XTest fake_input + sync.
Kontrakt: Keys().press(keycode, duration_ms=1500). Chistyj, bez Tk/chasov.
"""
import time
from Xlib import display, X
from Xlib.ext import xtest
class Keys:
    def __init__(self):
        self.dpy = display.Display()
        self.root = self.dpy.screen().root
    def press(self, keycode, duration_ms=1500):
        xtest.fake_input(self.dpy, X.KeyPress, keycode)
        self.dpy.sync()
        time.sleep(duration_ms / 1000.0)
        xtest.fake_input(self.dpy, X.KeyRelease, keycode)
        self.dpy.sync()
        return True
