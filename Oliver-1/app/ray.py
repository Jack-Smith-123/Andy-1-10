"""OLIVER-RAY v1: луч из центра через курсор + коридор поиска вдоль него.
Без Tk, без X11, без часов: курсор и центр приходят снаружи.
Смысл: заброс идёт по направлению центр → курсор, поплавок ложится на луч.
Коридор (начало/конец/ширина) отсекает чужие поплавки и красный UI.
Детектор НЕ меняется: пространственный фильтр живёт здесь и в цикле.
"""
import math


def unit(cx, cy, px, py):
    dx, dy = float(px - cx), float(py - cy)
    L = math.hypot(dx, dy)
    if L < 1.0:
        return None
    return dx / L, dy / L, L


def corridor(cx, cy, ux, uy, d0, d1, width):
    nx, ny = -uy, ux
    h = max(1.0, float(width)) / 2.0
    a = float(d0)
    b = float(max(float(d0) + 2.0, float(d1)))
    return [(cx + ux * a + nx * h, cy + uy * a + ny * h),
            (cx + ux * b + nx * h, cy + uy * b + ny * h),
            (cx + ux * b - nx * h, cy + uy * b - ny * h),
            (cx + ux * a - nx * h, cy + uy * a - ny * h)]


def bbox(pts, mw, mh, pad=2):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0 = max(0, int(math.floor(min(xs))) - pad)
    y0 = max(0, int(math.floor(min(ys))) - pad)
    x1 = min(int(mw), int(math.ceil(max(xs))) + pad)
    y1 = min(int(mh), int(math.ceil(max(ys))) + pad)
    if x1 - x0 < 12 or y1 - y0 < 12:
        return None
    return {"left": x0, "top": y0, "width": x1 - x0, "height": y1 - y0}


def inside(x, y, cx, cy, ux, uy, d0, d1, width):
    vx, vy = float(x) - cx, float(y) - cy
    along = vx * ux + vy * uy
    perp = abs(-vx * uy + vy * ux)
    return (float(d0) <= along <= float(d1)) and perp <= max(1.0, float(width)) / 2.0


def center(cfg, mon, win=None):
    r = cfg.get("ray", {})
    mode = r.get("center", "window")
    if mode == "manual":
        return float(r.get("cx", mon[0] / 2.0)), float(r.get("cy", mon[1] / 2.0))
    if mode == "window" and win:
        return float(win["x"] + win["w"] / 2.0), float(win["y"] + win["h"] / 2.0)
    return float(mon[0] / 2.0), float(mon[1] / 2.0)


def solve(cfg, mon, ptr, win=None):
    """Всё для цикла и превью одним вызовом. None → луч не построился."""
    r = cfg.get("ray", {})
    if not r.get("on", True) or not ptr:
        return None
    cx, cy = center(cfg, mon, win)
    u = unit(cx, cy, ptr[0], ptr[1])
    if u is None:
        return None
    ux, uy, L = u
    d0 = float(r.get("d0", 60))
    d1 = float(r.get("d1", 420))
    w = float(r.get("width", 120))
    pts = corridor(cx, cy, ux, uy, d0, d1, w)
    reg = bbox(pts, mon[0], mon[1])
    if reg is None:
        return None
    return dict(cx=cx, cy=cy, ux=ux, uy=uy, length=L,
                px=float(ptr[0]), py=float(ptr[1]),
                d0=d0, d1=d1, width=w, pts=pts, reg=reg)
