import shutil, py_compile, time
P = "act/keys.py"
s = open(P, encoding="utf-8").read()
if "def down(" in s: print("ALREADY_V3"); raise SystemExit(0)
print("MARK", s.splitlines()[0])
assert s.splitlines()[0] == "# MARGARET-ACT-KEYS v2 SAFE", "MARK ne v2 SAFE - STOP"
print("GUARD_OK")
t = time.strftime("%Y%m%d_%H%M%S")
shutil.copyfile(P, P + ".bak.v2safe_" + t)
print("BACKUP", t)
a4 = " " * 4
a8 = " " * 8
L = [
"# MARGARET-ACT-KEYS v3 EXEC",
'"""Ispolnitel klavish: XTest fake_input + sync.',
"press(keycode, duration_ms): nazhat i otpustit odnim kuskom.",
"down(keycode) / up(keycode): nazhat / otpustit razdelno (ispolnitel s perehvatami).",
"Chistyj, bez Tk/chasov.",
'"""',
"import time",
"from Xlib import display, X",
"from Xlib.ext import xtest",
"class Keys:",
a4 + "def __init__(self):",
a8 + "self.dpy = display.Display()",
a8 + "self.root = self.dpy.screen().root",
a4 + "def press(self, keycode, duration_ms=1500):",
a8 + "xtest.fake_input(self.dpy, X.KeyPress, keycode)",
a8 + "self.dpy.sync()",
a8 + "time.sleep(duration_ms / 1000.0)",
a8 + "xtest.fake_input(self.dpy, X.KeyRelease, keycode)",
a8 + "self.dpy.sync()",
a8 + "return True",
a4 + "def down(self, keycode):",
a8 + "xtest.fake_input(self.dpy, X.KeyPress, keycode)",
a8 + "self.dpy.sync()",
a8 + "return True",
a4 + "def up(self, keycode):",
a8 + "xtest.fake_input(self.dpy, X.KeyRelease, keycode)",
a8 + "self.dpy.sync()",
a8 + "return True",
a4 + "def release_all(self):",
a8 + "for kc in (25, 38, 39, 40):",
a8 + "    xtest.fake_input(self.dpy, X.KeyRelease, kc)",
a8 + "self.dpy.sync()",
a8 + "return True",
]
open(P, "w", encoding="utf-8").write("\n".join(L) + "\n")
py_compile.compile(P, doraise=True)
print("COMPILE_OK")
print("LINES", len(L))
print("=== PATCH_KEYS_V3_DONE ===")
