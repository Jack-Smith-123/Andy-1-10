"""MARGARET-ZONE v5: модель зоны (большая карта) -> сетка проходимости + рельеф.
Классы: -1 obstacle, -2 water, 0 low, 1 high, 2 road/connector, 3 bright, -9 outside.
Шаг: нельзя obstacle/water; обрыв = полоса obstacle (уже blocked); плавный склон проходим.
Прыгать с высот нельзя: обрывы режет obstacle-маска [СЛОВ пользователя]. numpy, без X11/Tk.
"""
import numpy as np
from collections import deque
from scipy import ndimage
OB, WA, LOW, HIGH, ROAD, BRIGHT, OUT = -1, -2, 0, 1, 2, 3, -9
UNK = -8
def classify(h, s, v, inside, ignore=None):
    green = inside & (h >= 75) & (h <= 165) & (s >= 25)
    water = inside & (h >= 180) & (h <= 230) & (s >= 15)
    road = inside & (h >= 20) & (h <= 55) & (s >= 15) & (s <= 70)
    cls = np.full(h.shape, OUT, np.int8)
    cls[green & (v >= 110)] = BRIGHT
    cls[green & (v >= 80) & (v < 110)] = HIGH
    cls[green & (v >= 56) & (v < 80)] = LOW
    cls[green & (v < 56)] = OB
    cls[road] = ROAD
    cls[water] = WA
    cls[inside & (cls == OUT)] = UNK
    if ignore is not None:
        cls[inside & ignore] = UNK
    cls[~inside] = OUT
    return cls
def downsample(cls, u, v, N, ring=None):
    gx = np.clip((u * N).astype(np.int32), 0, N - 1)
    gy = np.clip((v * N).astype(np.int32), 0, N - 1)
    flat = (gy * N + gx).ravel()
    def cnt(m):
        return np.bincount(flat[m.ravel()], minlength=N * N).reshape(N, N)
    tot = cnt(cls != OUT)
    c_ob = cnt(cls == OB); c_wa = cnt(cls == WA); c_road = cnt(cls == ROAD)
    c_low = cnt(cls == LOW); c_high = cnt(cls == HIGH); c_br = cnt(cls == BRIGHT)
    known = c_ob + c_wa + c_road + c_low + c_high + c_br
    den = np.maximum(known, 1)
    grid = np.full((N, N), OUT, np.int8)
    has = tot > 0
    blocked = has & ((c_ob + c_wa) > 0.50 * den)
    grid[blocked & (c_ob >= c_wa)] = OB
    grid[blocked & (c_ob < c_wa)] = WA
    roadm = has & ~blocked & (c_road > 0.30 * den)
    grid[roadm] = ROAD
    brm = has & ~blocked & ~roadm & (c_br > 0.30 * den)
    grid[brm] = BRIGHT
    rest = has & ~blocked & ~roadm & ~brm & (known > 0)
    grid[rest & (c_high >= c_low)] = HIGH
    grid[rest & (c_high < c_low)] = LOW
    holes = has & (known == 0)
    if holes.any() and not holes.all():
        idx = ndimage.distance_transform_edt(holes, return_distances=False, return_indices=True)
        grid[holes] = grid[tuple(idx[:, holes])]
    if ring is not None:
        c_ring = cnt(ring)
        grid[c_ring > 0.50 * np.maximum(tot, 1)] = OUT
    return grid
def step_ok(a, b):
    return a >= 0 and b >= 0
def reachable(grid, start):
    N = grid.shape[0]
    seen = np.zeros((N, N), bool)
    si, sj = start
    if not (0 <= si < N and 0 <= sj < N) or grid[si, sj] < 0:
        return seen
    seen[si, sj] = True
    dq = deque([(si, sj)])
    while dq:
        i, j = dq.popleft()
        a = int(grid[i, j])
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ni, nj = i + di, j + dj
            if 0 <= ni < N and 0 <= nj < N and not seen[ni, nj]:
                if step_ok(a, int(grid[ni, nj])):
                    seen[ni, nj] = True
                    dq.append((ni, nj))
    return seen
def path(grid, start, goal):
    N = grid.shape[0]
    si, sj = start; gi, gj = goal
    if grid[si, sj] < 0 or grid[gi, gj] < 0:
        return None
    prev = {(si, sj): None}
    dq = deque([(si, sj)])
    while dq:
        cur = dq.popleft()
        if cur == (gi, gj):
            out = []
            while cur is not None:
                out.append(cur); cur = prev[cur]
            return out[::-1]
        i, j = cur; a = int(grid[i, j])
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ni, nj = i + di, j + dj
            if 0 <= ni < N and 0 <= nj < N and (ni, nj) not in prev:
                if step_ok(a, int(grid[ni, nj])):
                    prev[(ni, nj)] = cur
                    dq.append((ni, nj))
    return None


def cell_of(uv, N):
    u, v = float(uv[0]), float(uv[1])
    return (int(np.clip(v, 0.0, 0.999) * N), int(np.clip(u, 0.0, 0.999) * N))


def snap_goal(reach, cell, rmax=6):
    N = reach.shape[0]
    i = int(np.clip(cell[0], 0, N - 1))
    j = int(np.clip(cell[1], 0, N - 1))
    if reach[i, j]:
        return (i, j), 0.0
    dist, idx = ndimage.distance_transform_edt(~reach, return_indices=True)
    d = float(dist[i, j])
    if not np.isfinite(d) or d > float(rmax):
        return None, d
    return (int(idx[0, i, j]), int(idx[1, i, j])), d
