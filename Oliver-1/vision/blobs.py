import numpy as np

try:
    from scipy import ndimage
except Exception:
    ndimage = None


def components(mask, min_size=4, limit=12):
    """Связные пятна, крупные первыми."""
    if not mask.any():
        return []
    if ndimage is None:
        ys, xs = np.nonzero(mask)
        return [{"size": int(mask.sum()),
                 "box": (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)}]
    lab, n = ndimage.label(mask)
    sizes = np.bincount(lab.ravel())
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        size = int(sizes[i]) if i < len(sizes) else 0
        if size < min_size:
            continue
        ys, xs = sl
        out.append({"size": size,
                    "box": (int(xs.start), int(ys.start), int(xs.stop), int(ys.stop))})
    out.sort(key=lambda d: -d["size"])
    return out[:limit]


def dense3(mask):
    """Плотность 3x3 для каждого пикселя (0..9). Девять сдвигов, без циклов по пикселям."""
    m = np.asarray(mask, dtype=np.uint8)
    p = np.pad(m, 1)
    h, w = m.shape
    acc = np.zeros((h, w), dtype=np.uint8)
    for dy in range(3):
        for dx in range(3):
            acc += p[dy:dy + h, dx:dx + w]
    return acc
