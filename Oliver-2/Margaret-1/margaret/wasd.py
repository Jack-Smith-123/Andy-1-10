# MARGARET-WASD v2
"""WASD-kontroller: cel v uv -> klavisha + vremya. Edinicy soglasovany:
uderzhanie HOLD_S s klavishy k dayot smeshchenie |v_k| uv.
Kontrakt: decide(cur,tgt,dt_ms,arrive_uv) -> [(keycode, t_ms, name), ...] ili [].
Chistaya matematika: numpy, bez X11/Tk/chasov.
"""
import numpy as np
KEY_W, KEY_A, KEY_S, KEY_D = 25, 38, 39, 40
HOLD_S = 2.0
class WASDController:
    def __init__(self, calib=None):
        if calib is None:
            calib = {
                "W": np.array([-0.0047, -0.0098]),
                "D": np.array([+0.0087, -0.0014]),
                "S": np.array([+0.0036, +0.0036]),
                "A": np.array([-0.0062, -0.0011]),
            }
        self.keys = {}
        for name, kc in (("W", KEY_W), ("D", KEY_D), ("S", KEY_S), ("A", KEY_A)):
            v = np.array(calib[name], float)
            self.keys[name] = (kc, v, float(np.hypot(*v)))
    def decide(self, current_uv, target_uv, dt_ms=2000, arrive_uv=0.004):
        du = np.array(target_uv, float) - np.array(current_uv, float)
        if float(np.hypot(*du)) < arrive_uv:
            return []
        best = None
        for name, (kc, v, vm) in self.keys.items():
            proj = float(np.dot(du, v)) / vm
            if proj <= 0.0:
                continue
            if best is None or proj > best[0]:
                best = (proj, name)
        if best is None:
            return []
        proj, name = best
        kc, v, vm = self.keys[name]
        t_ms = int(HOLD_S * proj / vm * 1000.0)
        t_ms = max(120, min(int(dt_ms), t_ms))
        return [(kc, t_ms, name)]
