import shutil, py_compile, time
P1 = "act/keys.py"
P2 = "tools/mapbench.py"
s1 = open(P1, encoding="utf-8").read()
s2 = open(P2, encoding="utf-8").read()
if "release_all" in s1 or "KEY_HOLD" in s2: print("ALREADY_PATCHED"); raise SystemExit(0)
a4 = " " * 4
a8 = " " * 8
a12 = " " * 12
a16 = " " * 16
a20 = " " * 20
B1 = a8 + "return True"
C1 = 'KEYS_FLAG = "--keys" in sys.argv'
C2 = a8 + "HZ = int(sys.argv[i + 1])"
C3 = a16 + "keys.press(kc, 2000)"
C4 = a4 + "STOP.set()\n" + a4 + "wk.join(timeout=2.0)"
C5 = a12 + 'for kc, name in ((25, "W"), (40, "D"), (39, "S"), (38, "A")):'
print("COUNTS", s1.count(B1), s2.count(C1), s2.count(C2), s2.count(C3), s2.count(C4), s2.count(C5))
print("MARK", s1.splitlines()[0], "|", s2.splitlines()[0])
print("LINES_OLD", len(s1.splitlines()), len(s2.splitlines()))
assert s1.count(B1) == 1, "A keys_ret"
assert s2.count(C1) == 1, "A flag"
assert s2.count(C2) == 1, "A hz"
assert s2.count(C3) == 1, "A press"
assert s2.count(C4) == 1, "A finally"
assert s2.count(C5) == 1, "A forloop"
assert s1.splitlines()[0] == "# MARGARET-ACT-KEYS v1", "MARK keys"
assert s2.splitlines()[0] == "# MARGARET-MAPBENCH v6 KEYS", "MARK bench"
print("GUARD_OK")
t = time.strftime("%Y%m%d_%H%M%S")
shutil.copyfile(P1, P1 + ".bak.safe_" + t)
shutil.copyfile(P2, P2 + ".bak.hold_" + t)
print("BACKUPS", t)
M = [
a4 + "def release_all(self):",
a8 + "for kc in (25, 38, 39, 40):",
a12 + "xtest.fake_input(self.dpy, X.KeyRelease, kc)",
a8 + "self.dpy.sync()",
a8 + "return True",
]
s1 = s1.replace(B1, B1 + "\n" + "\n".join(M))
s1 = s1.replace("# MARGARET-ACT-KEYS v1", "# MARGARET-ACT-KEYS v2 SAFE", 1)
s2 = s2.replace(C1, C1 + "\nKEY_HOLD = 2000")
H = [
a4 + 'if a == "--hold" and i + 1 < len(sys.argv):',
a8 + "KEY_HOLD = max(200, min(10000, int(sys.argv[i + 1])))",
]
s2 = s2.replace(C2, C2 + "\n" + "\n".join(H))
s2 = s2.replace(C3, a16 + "keys.press(kc, KEY_HOLD)")
S = [
a16 + "if STOP.is_set():",
a20 + "break",
]
s2 = s2.replace(C5, C5 + "\n" + "\n".join(S))
F = [
a4 + "STOP.set()",
a4 + "if KEYS_FLAG:",
a8 + "try:",
a12 + "Keys().release_all()",
a8 + "except Exception:",
a12 + "pass",
a4 + "wk.join(timeout=2.0)",
]
s2 = s2.replace(C4, "\n".join(F))
s2 = s2.replace("# MARGARET-MAPBENCH v6 KEYS", "# MARGARET-MAPBENCH v7 HOLD", 1)
open(P1, "w", encoding="utf-8").write(s1)
open(P2, "w", encoding="utf-8").write(s2)
py_compile.compile(P1, doraise=True)
py_compile.compile(P2, doraise=True)
print("COMPILE_OK")
print("LINES_NEW", len(s1.splitlines()), len(s2.splitlines()))
print("=== PATCH_HOLD_DONE ===")
