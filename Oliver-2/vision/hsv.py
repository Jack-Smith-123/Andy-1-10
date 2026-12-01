import numpy as np


def rgb_to_hsv(arr):
    """uint8 HxWx3 -> h(0..360), s(0..100), v(0..255). Векторно, без циклов."""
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
