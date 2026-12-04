"""MARGARET-PIX v1: пиксельная механика (копия лабораторной Andy-8).
hsv: h 0..360, s 0..100, v 0..255. target_hsv -- окно по hue/tol/sat/val.
components -- связные пятна, крупные первыми (scipy.ndimage).
"""
import numpy as np
from scipy import ndimage


def rgb_to_hsv(arr):
    a = np.asarray(arr, dtype=np.float32) * (1.0 / 255.0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    d = mx - mn
    safe = np.where(d > 1e-6, d, 1.0)
    h = np.where(mx == r, (g - b) / safe,
                 np.where(mx == g, 2.0 + (b - r) / safe, 4.0 + (r - g) / safe))
    h = np.mod(h * 60.0, 360.0)
    h = np.where(d > 1e-6, h, 0.0)
    s = np.where(mx > 1e-6, d / np.where(mx > 1e-6, mx, 1.0), 0.0) * 100.0
    return h.astype(np.float32), s.astype(np.float32), (mx * 255.0).astype(np.float32)


def target_hsv(hsv, t):
    h, s, v = hsv
    d = np.abs(h - float(t["hue"])) % 360.0
    d = np.minimum(d, 360.0 - d)
    return ((d <= float(t["tol"])) &
            (s >= float(t["sat_min"])) & (s <= float(t["sat_max"])) &
            (v >= float(t["val_min"])) & (v <= float(t["val_max"])))


def components(mask, min_size=4, limit=12):
    if not mask.any():
        return []
    lab, n = ndimage.label(mask, structure=np.ones((3, 3), bool))
    sizes = np.bincount(lab.ravel())
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None or i >= len(sizes):
            continue
        size = int(sizes[i])
        if size < min_size:
            continue
        ys, xs = sl
        out.append({"size": size,
                    "box": (int(xs.start), int(ys.start), int(xs.stop), int(ys.stop))})
    out.sort(key=lambda d: -d["size"])
    return out[:limit]


def _selftest():
    a = np.zeros((4, 4, 3), np.uint8)
    a[..., 0] = 60; a[..., 1] = 200; a[..., 2] = 60
    h, s, v = rgb_to_hsv(a)
    assert abs(float(h[0, 0]) - 120.0) < 1e-3
    t = dict(hue=120, tol=20, sat_min=30, sat_max=100, val_min=50, val_max=255)
    m = target_hsv((h, s, v), t)
    assert m.all()
    cs = components(m, 4)
    assert len(cs) == 1 and cs[0]["size"] == 16
    assert cs[0]["box"] == (0, 0, 4, 4)
    print("pix selftest OK")


if __name__ == "__main__":
    _selftest()
