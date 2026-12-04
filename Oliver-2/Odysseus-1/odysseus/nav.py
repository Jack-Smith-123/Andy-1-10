"""MARGARET-NAV v3: путь по сетке зоны + клик-ту-мув (поле от цели, кэш).
Контракт: Nav(p).feed(t_ms, pos, reds, exits) -> {click:(dx,dy)|None, state, ...}.
A = матрица uv->ЭКРАННЫЕ px (2x2), калибруется замкнутым контуром (navcal).
A нет -> click None, state uncalibrated (безопасный дефолт).
v3: связность = компоненты (label), привязка = кэш EDT, путь = поле расстояний
ОТ ЦЕЛИ (один BFS на цель) -> тик без BFS. numpy/scipy, без X11/Tk/часов.
"""
import numpy as np
from scipy import ndimage
from odysseus import zone
class Nav:
    def __init__(self, p):
        self.grid = p["grid"]
        self.N = int(p["N"])
        self.rmax = int(p.get("rmax", 6))
        self.look = int(p.get("path_len", 8))
        self.arrive = int(p.get("arrive_cells", 2))
        self.max_px = float(p.get("max_px", 0.0))
        a = p.get("A")
        self.A = np.array(a, float) if a is not None else None
        self._flat = self.grid.ravel().tolist()
        self._lab = ndimage.label(self.grid >= 0)[0]
        self._snap = {}
        self._field = {}
    def _uv(self, cell):
        return [(cell[1] + 0.5) / self.N, (cell[0] + 0.5) / self.N]
    def _snap_of(self, start):
        lab = int(self._lab[start])
        if lab == 0:
            return None
        if lab not in self._snap:
            self._snap[lab] = ndimage.distance_transform_edt(self._lab != lab, return_indices=True)
        return self._snap[lab]
    def _goal_for(self, cell, snap):
        dist, idx = snap
        i, j = cell
        d = float(dist[i, j])
        if d > self.rmax:
            return None, d
        return (int(idx[0, i, j]), int(idx[1, i, j])), d
    def _dist_field(self, goal):
        if goal in self._field:
            return self._field[goal]
        N = self.N
        g = self._flat
        total = N * N
        f = [-1] * total
        s = goal[0] * N + goal[1]
        if g[s] < 0:
            self._field[goal] = None
            return None
        f[s] = 0
        q = [s]
        head = 0
        while head < len(q):
            cur = q[head]
            head += 1
            d = f[cur] + 1
            j = cur % N
            nb = []
            if cur >= N:
                nb.append(cur - N)
            if cur < total - N:
                nb.append(cur + N)
            if j > 0:
                nb.append(cur - 1)
            if j < N - 1:
                nb.append(cur + 1)
            for k in nb:
                if f[k] < 0 and g[k] >= 0:
                    f[k] = d
                    q.append(k)
        self._field[goal] = f
        return f
    def feed(self, t_ms, pos, reds, exits):
        out = dict(click=None, state="no_data", goal=None, wp=None, duv=None, dist=None)
        if not pos or not exits:
            return out
        N = self.N
        start = zone.cell_of(pos, N)
        snap = self._snap_of(start)
        if snap is None:
            out["state"] = "start_blocked"
            return out
        best = None
        for e in exits:
            goal, dd = self._goal_for(zone.cell_of(e, N), snap)
            if goal is None:
                continue
            d = float(np.hypot(e[0] - pos[0], e[1] - pos[1]))
            if best is None or d < best[0]:
                best = (d, e, goal, dd)
        if best is None:
            out["state"] = "no_goal"
            return out
        d, e, goal, dd = best
        out["goal"] = [round(float(t), 4) for t in e]
        out["snap"] = round(float(dd), 1)
        f = self._dist_field(goal)
        cur = start[0] * N + start[1]
        if f is None or f[cur] < 0:
            out["state"] = "no_path"
            return out
        steps = f[cur]
        out["dist"] = int(steps)
        if steps <= self.arrive:
            out["state"] = "arrived"
            return out
        for _ in range(min(self.look, steps)):
            j = cur % N
            nb = []
            if cur >= N:
                nb.append(cur - N)
            if cur < N * N - N:
                nb.append(cur + N)
            if j > 0:
                nb.append(cur - 1)
            if j < N - 1:
                nb.append(cur + 1)
            nxt, bv = cur, f[cur]
            for k in nb:
                if 0 <= f[k] < bv:
                    bv, nxt = f[k], k
            if nxt == cur:
                break
            cur = nxt
        wp = (cur // N, cur % N)
        wuv = self._uv(wp)
        duv = [wuv[0] - pos[0], wuv[1] - pos[1]]
        out["wp"] = list(wp)
        out["duv"] = [round(float(t), 4) for t in duv]
        if self.A is None:
            out["state"] = "uncalibrated"
            return out
        c = self.A @ np.array(duv, float)
        if self.max_px > 0:
            n = float(np.hypot(c[0], c[1]))
            if n > self.max_px:
                c = c * (self.max_px / n)
        out["click"] = (int(round(c[0])), int(round(c[1])))
        out["state"] = "moving"
        return out
