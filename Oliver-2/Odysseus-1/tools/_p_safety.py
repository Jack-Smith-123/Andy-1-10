import shutil, py_compile, time
P = "tools/mapbench.py"
s = open(P, encoding="utf-8").read()
if "or WASD_FLAG" in s or "wasd_error" in s: print("ALREADY_PATCHED"); raise SystemExit(0)
a4 = " " * 4
a28 = " " * 28
a32 = " " * 32
A1 = a4 + "STOP.set()\n" + a4 + "if KEYS_FLAG:"
A2 = a28 + "keys.press(kc, 2000)\n" + a28 + 'ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="wasd_attempt", key=name, keycode=kc))'
M = "# MARGARET-MAPBENCH v8 WASD"
print("COUNTS", s.count(A1), s.count(A2))
print("MARK", s.splitlines()[0])
print("LINES_OLD", len(s.splitlines()))
assert s.count(A1) == 1, "A1 finally"
assert s.count(A2) == 1, "A2 press"
assert s.splitlines()[0] == M, "MARK ne v8 WASD"
print("GUARD_OK")
B = P + ".bak.safety_" + time.strftime("%Y%m%d_%H%M%S")
shutil.copyfile(P, B)
print("BACKUP", B)
N1 = a4 + "STOP.set()\n" + a4 + "if KEYS_FLAG or WASD_FLAG:"
L = [
a28 + "if STOP.is_set():",
a32 + "return",
a28 + "try:",
a32 + "keys.press(kc, 2000)",
a32 + 'ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="wasd_attempt", key=name, keycode=kc))',
a28 + "except Exception as e:",
a32 + 'ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="wasd_error", err=str(e)[:60]))',
]
s = s.replace(A1, N1)
s = s.replace(A2, "\n".join(L))
s = s.replace(M, "# MARGARET-MAPBENCH v8 WASD SAFE", 1)
open(P, "w", encoding="utf-8").write(s)
py_compile.compile(P, doraise=True)
print("COMPILE_OK")
print("LINES_NEW", len(s.splitlines()))
t = open(P, encoding="utf-8").read()
assert "if KEYS_FLAG or WASD_FLAG:" in t
assert "wasd_error" in t
assert t.splitlines()[0] == "# MARGARET-MAPBENCH v8 WASD SAFE"
print("MARKERS_OK")
print("=== PATCH_SAFETY_DONE ===")
