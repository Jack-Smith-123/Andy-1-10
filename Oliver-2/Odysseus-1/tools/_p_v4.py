import shutil, py_compile, time

P1 = "act/keys.py"
s1 = open(P1, encoding="utf-8").read()
if "def down(" not in s1:
    assert s1.splitlines()[0] == "# MARGARET-ACT-KEYS v2 SAFE", "keys mark"
    shutil.copyfile(P1, P1 + ".bak.v2_" + time.strftime("%Y%m%d_%H%M%S"))
    a4 = " " * 4
    a8 = " " * 8
    new_m = "\n" + a4 + "def down(self, keycode):\n" + a8 + "xtest.fake_input(self.dpy, X.KeyPress, keycode)\n" + a8 + "self.dpy.sync()\n" + a8 + "return True\n" + a4 + "def up(self, keycode):\n" + a8 + "xtest.fake_input(self.dpy, X.KeyRelease, keycode)\n" + a8 + "self.dpy.sync()\n" + a8 + "return True\n"
    s1 = s1.replace("    def release_all(self):", new_m + "    def release_all(self):")
    s1 = s1.replace("# MARGARET-ACT-KEYS v2 SAFE", "# MARGARET-ACT-KEYS v3 EXEC", 1)
    open(P1, "w", encoding="utf-8").write(s1)
    py_compile.compile(P1, doraise=True)
    print("KEYS_V3_OK")
else:
    print("KEYS_ALREADY_V3")

P2 = "odysseus/wasd.py"
s2 = open(P2, encoding="utf-8").read()
if "def decide8(" not in s2:
    assert s2.splitlines()[0] == "# MARGARET-WASD v3", "wasd mark"
    shutil.copyfile(P2, P2 + ".bak.v3_" + time.strftime("%Y%m%d_%H%M%S"))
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
    open(P2, "w", encoding="utf-8").write("\n".join(L) + "\n")
    py_compile.compile(P2, doraise=True)
    print("WASD_V4_OK")
else:
    print("WASD_ALREADY_V4")
