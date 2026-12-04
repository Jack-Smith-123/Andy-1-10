import shutil, py_compile, time
P = "odysseus/wasd.py"
s = open(P, encoding="utf-8").read()
if "decide8" in s: print("ALREADY_V4"); raise SystemExit(0)
print("MARK", s.splitlines()[0])
assert s.splitlines()[0] == "# MARGARET-WASD v3", "MARK ne v3 - STOP"
print("GUARD_OK")
B = P + ".bak.v3_" + time.strftime("%Y%m%d_%H%M%S")
shutil.copyfile(P, B)
print("BACKUP", B)
a4 = " " * 4
a8 = " " * 8
a12 = " " * 12
L = [
"# MARGARET-WASD v4",
'"""WASD: cel v uv -> klavisha ili akkord. Tolko NAPRAVLENIE.',
"Model: v uv odinochnye = diagonali, akkordy = osi (geometriya).",
"Kontrakt decide(cur,tgt,arrive_uv) -> (keycode,name) | None [kak v3].",
"Kontrakt decide8(cur,tgt,arrive_uv) -> ((kc,...),name) | None [8 napravlenij].",
"Chistaya matematika: numpy, bez X11/Tk/chasov.",
'"""',
"import numpy as np",
"KEY_W, KEY_A, KEY_S, KEY_D = 25, 38, 39, 40",
"SPEED_UV = 0.0059",
"class WASDController:",
a4 + "def __init__(self, calib=None):",
a8 + "if calib is None:",
a12 + 'calib = {"W": (-1.0, -1.0), "A": (-1.0, 1.0), "S": (1.0, 1.0), "D": (1.0, -1.0)}',
a8 + "self.keys = {}",
a8 + 'for name, kc in (("W", KEY_W), ("A", KEY_A), ("S", KEY_S), ("D", KEY_D)):',
a12 + "v = np.array(calib[name], float)",
a12 + "n = float(np.hypot(*v))",
a12 + "self.keys[name] = (kc, v / n if n > 0 else v)",
a8 + "self.dirs = []",
a8 + 'for name in ("W", "A", "S", "D"):',
a12 + "kc, v = self.keys[name]",
a12 + "self.dirs.append(((kc,), name, v))",
a8 + 'for name, a, b in (("WD", "W", "D"), ("WA", "W", "A"), ("SA", "S", "A"), ("SD", "S", "D")):',
a12 + "v = self.keys[a][1] + self.keys[b][1]",
a12 + "n = float(np.hypot(*v))",
a12 + "self.dirs.append(((self.keys[a][0], self.keys[b][0]), name, v / n))",
a4 + "def decide(self, current_uv, target_uv, arrive_uv=0.010):",
a8 + "du = np.array(target_uv, float) - np.array(current_uv, float)",
a8 + "if float(np.hypot(*du)) < arrive_uv:",
a12 + "return None",
a8 + "best = None",
a8 + "for name, (kc, v) in self.keys.items():",
a12 + "proj = float(np.dot(du, v))",
a12 + "if proj <= 0.0:",
a12 + "    continue",
a12 + "if best is None or proj > best[0]:",
a12 + "    best = (proj, name, kc)",
a8 + "if best is None:",
a12 + "return None",
a8 + "return (best[2], best[1])",
a4 + "def decide8(self, current_uv, target_uv, arrive_uv=0.010):",
a8 + "du = np.array(target_uv, float) - np.array(current_uv, float)",
a8 + "if float(np.hypot(*du)) < arrive_uv:",
a12 + "return None",
a8 + "best = None",
a8 + "for kcs, name, v in self.dirs:",
a12 + "proj = float(np.dot(du, v))",
a12 + "if proj <= 0.0:",
a12 + "    continue",
a12 + "if best is None or proj > best[0]:",
a12 + "    best = (proj, name, kcs)",
a8 + "if best is None:",
a12 + "return None",
a8 + "return (best[2], best[1])",
]
open(P, "w", encoding="utf-8").write("\n".join(L) + "\n")
py_compile.compile(P, doraise=True)
print("COMPILE_OK")
print("LINES", len(L))
print("=== PATCH_WASD_V4_DONE ===")
