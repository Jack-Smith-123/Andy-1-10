import numpy as np

from vision.hsv import rgb_to_hsv


def red_rgb(arr, p):
    a = np.asarray(arr, dtype=np.int16)
    t = int(p.get("red", 20))
    return (a[..., 0] - a[..., 1] > t) & (a[..., 0] - a[..., 2] > t)


def white_rgb(arr, p):
    a = np.asarray(arr, dtype=np.int16)
    mx = a.max(axis=-1)
    mn = a.min(axis=-1)
    return (mx > int(p.get("bright", 60))) & ((mx - mn) * int(p.get("neutral", 2)) < mx)


def target_hsv(hsv, t):
    h, s, v = hsv
    d = np.abs(h - float(t["hue"])) % 360.0
    d = np.minimum(d, 360.0 - d)
    return ((d <= float(t["tol"])) &
            (s >= float(t["sat_min"])) & (s <= float(t["sat_max"])) &
            (v >= float(t["val_min"])) & (v <= float(t["val_max"])))


def mask_for(arr, cache, p, kind):
    """kind = 'red' | 'white'. Режим: rgb | hsv | and | or. HSV считается лениво."""
    mode = p.get(kind + "_mode", "rgb")
    m_rgb = m_hsv = None
    if mode in ("rgb", "and", "or"):
        m_rgb = red_rgb(arr, p) if kind == "red" else white_rgb(arr, p)
    if mode in ("hsv", "and", "or"):
        if cache[0] is None:
            cache[0] = rgb_to_hsv(arr)
        m_hsv = target_hsv(cache[0], p["targets"][kind])
    if mode == "rgb":
        return m_rgb
    if mode == "hsv":
        return m_hsv
    if mode == "and":
        return m_rgb & m_hsv
    return m_rgb | m_hsv
