"""MARGARET-GEOM v1: ромб карты -> единичные координаты зоны (u,v).
Чистая математика: numpy, без X11/Tk/часов. top/right/left задают аффинную
базу B, bottom -- контроль параллелограмма (para, px).
"""
import numpy as np


def frame(top, right, bot, left):
    top, right, bot, left = (np.array(c, float) for c in (top, right, bot, left))
    B = np.stack([right - top, left - top], axis=1)
    if abs(np.linalg.det(B)) < 1e-6:
        return None
    M = np.linalg.inv(B)
    para = float(np.hypot(*(bot - right - left + top)))
    return M, top, B, para


def uv(M, top, x, y):
    return (M @ (np.array([x, y], float) - top)).tolist()


def xy(top, B, u, v):
    return (top + B @ np.array([u, v], float)).tolist()


def _selftest():
    top = (100.0, 20.0); right = (300.0, 120.0)
    left = (60.0, 140.0); bot = (260.0, 240.0)
    M, t, B, para = frame(top, right, bot, left)
    assert para < 1e-6, para
    assert uv(M, t, *top) == [0.0, 0.0]
    u, v = uv(M, t, *right)
    assert abs(u - 1) < 1e-9 and abs(v) < 1e-9
    cx, cy = xy(t, B, 0.5, 0.5)
    u2, v2 = uv(M, t, cx, cy)
    assert abs(u2 - 0.5) < 1e-9 and abs(v2 - 0.5) < 1e-9
    print("geom selftest OK, para=%.3f" % para)


if __name__ == "__main__":
    _selftest()
