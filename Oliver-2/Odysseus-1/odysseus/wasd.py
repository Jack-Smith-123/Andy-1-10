# MARGARET-WASD v4
"""WASD: cel v uv -> klavisha ili akkord. Tolko NAPRAVLENIE.
Model: v uv odinochnye = diagonali, akkordy = osi (geometriya).
Kontrakt decide(cur,tgt,arrive_uv) -> (keycode,name) | None [kak v3].
Kontrakt decide8(cur,tgt,arrive_uv) -> ((kc,...),name) | None [8 napravlenij].
Chistaya matematika: numpy, bez X11/Tk/chasov.
"""
import numpy as np
KEY_W, KEY_A, KEY_S, KEY_D = 25, 38, 39, 40
SPEED_UV = 0.0059
class WASDController:
    def __init__(self, calib=None):
        if calib is None:
            calib = {"W": (-1.0, -1.0), "A": (-1.0, 1.0), "S": (1.0, 1.0), "D": (1.0, -1.0)}
        self.keys = {}
        for name, kc in (("W", KEY_W), ("A", KEY_A), ("S", KEY_S), ("D", KEY_D)):
            v = np.array(calib[name], float)
            n = float(np.hypot(*v))
            self.keys[name] = (kc, v / n if n > 0 else v)
        self.dirs = []
        for name in ("W", "A", "S", "D"):
            kc, v = self.keys[name]
            self.dirs.append(((kc,), name, v))
        for name, a, b in (("WD", "W", "D"), ("WA", "W", "A"), ("SA", "S", "A"), ("SD", "S", "D")):
            v = self.keys[a][1] + self.keys[b][1]
            n = float(np.hypot(*v))
            self.dirs.append(((self.keys[a][0], self.keys[b][0]), name, v / n))
    def decide(self, current_uv, target_uv, arrive_uv=0.010):
        du = np.array(target_uv, float) - np.array(current_uv, float)
        if float(np.hypot(*du)) < arrive_uv:
            return None
        best = None
        for name, (kc, v) in self.keys.items():
            proj = float(np.dot(du, v))
            if proj <= 0.0:
                continue
            if best is None or proj > best[0]:
                best = (proj, name, kc)
        if best is None:
            return None
        return (best[2], best[1])
    def decide8(self, current_uv, target_uv, arrive_uv=0.010):
        du = np.array(target_uv, float) - np.array(current_uv, float)
        if float(np.hypot(*du)) < arrive_uv:
            return None
        best = None
        for kcs, name, v in self.dirs:
            proj = float(np.dot(du, v))
            if proj <= 0.0:
                continue
            if best is None or proj > best[0]:
                best = (proj, name, kcs)
        if best is None:
            return None
        return (best[2], best[1])
