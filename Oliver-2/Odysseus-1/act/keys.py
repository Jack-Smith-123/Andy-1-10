# MARGARET-ACT-KEYS v3 EXEC
"""Ispolnitel klavish: XTest fake_input + sync.
press(keycode, duration_ms): nazhat i otpustit odnim kuskom.
down(keycode) / up(keycode): nazhat / otpustit razdelno (ispolnitel s perehvatami).
Chistyj, bez Tk/chasov.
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
    def down(self, keycode):
        xtest.fake_input(self.dpy, X.KeyPress, keycode)
        self.dpy.sync()
        return True
    def up(self, keycode):
        xtest.fake_input(self.dpy, X.KeyRelease, keycode)
        self.dpy.sync()
        return True
    def release_all(self):
        for kc in (25, 38, 39, 40):
            xtest.fake_input(self.dpy, X.KeyRelease, kc)
        self.dpy.sync()
        return True
