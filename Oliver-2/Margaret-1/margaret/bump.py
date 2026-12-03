# MARGARET-BUMP v1
"""Pamyat uporov: overlej neprohodimyh kletok poverh setki zony.
Chistaya matematika: numpy, bez X11/Tk/chasov (vremya prihodit kak t_ms).
Kontrakt: BumpMem(grid).note_bump(cell,t_ms) / note_pass(cell,t_ms) / grid_now(t_ms).
Pometka zhivyot expire_ms; snimaetsya MGNOVENNO esli personazh vstal na neyo (oproverzhenie).
S 2-go upora v tu zhe kletku - rasshirenie radius 1. Telemetriya: self.ev (spisok slovarej).
"""
import numpy as np

OB = -1


class BumpMem:
    def __init__(self, grid, expire_ms=90000, expand_n=2):
        self.base = np.array(grid, np.int8)
        self.N = int(self.base.shape[0])
        self.expire_ms = int(expire_ms)
        self.expand_n = int(expand_n)
        self.marks = {}
        self.ev = []
        self.dirty = False

    def _log(self, t_ms, kind, cell, n=0):
        self.ev.append(dict(t=int(t_ms), k=kind, cell=[int(cell[0]), int(cell[1])], n=int(n)))

    def note_bump(self, cell, t_ms):
        cell = (int(cell[0]), int(cell[1]))
        m = self.marks.get(cell)
        if m is None:
            self.marks[cell] = [int(t_ms), 1, int(t_ms) + self.expire_ms]
            self._log(t_ms, "mark", cell, 1)
        else:
            m[0] = int(t_ms)
            m[1] += 1
            m[2] = int(t_ms) + self.expire_ms
            self._log(t_ms, "remark", cell, m[1])
        self.dirty = True
        return self.marks[cell][1]

    def note_pass(self, cell, t_ms):
        cell = (int(cell[0]), int(cell[1]))
        m = self.marks.pop(cell, None)
        if m is None:
            return False
        self._log(t_ms, "refute", cell, m[1])
        self.dirty = True
        return True

    def active(self, t_ms):
        dead = [c for c, m in self.marks.items() if m[2] <= int(t_ms)]
        for c in dead:
            self._log(t_ms, "expire", c, self.marks.pop(c)[1])
            self.dirty = True
        out = set()
        for c, m in self.marks.items():
            out.add(c)
            if m[1] >= self.expand_n:
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        r = c[0] + dr
                        k = c[1] + dc
                        if 0 <= r < self.N and 0 <= k < self.N:
                            out.add((r, k))
        return out

    def grid_now(self, t_ms):
        g = self.base.copy()
        for (r, k) in self.active(t_ms):
            g[r, k] = OB
        return g

    def take_dirty(self):
        d = self.dirty
        self.dirty = False
        return d
