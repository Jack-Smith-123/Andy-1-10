# ROI-SHAPES v1 — чистая геометрия rect/ellipse + единый формат. Без Tk/X11.
import math

def norm_box(x0, y0, x1, y1):
    x0, x1 = sorted((int(round(x0)), int(round(x1))))
    y0, y1 = sorted((int(round(y0)), int(round(y1))))
    return (x0, y0, x1, y1)

def clamp_box(b, w, h):
    return (max(0, min(int(b[0]), w)), max(0, min(int(b[1]), h)),
            max(0, min(int(b[2]), w)), max(0, min(int(b[3]), h)))

def valid_box(b):
    return (b[2] - b[0]) >= 2 and (b[3] - b[1]) >= 2

def to_frac(b, shape, w, h):
    d = {"fx0": round(b[0]/w, 6), "fy0": round(b[1]/h, 6),
         "fx1": round(b[2]/w, 6), "fy1": round(b[3]/h, 6)}
    if shape and shape != "rect":
        d["shape"] = shape
    return d

def from_frac(f, w, h):
    b = norm_box(f["fx0"]*w, f["fy0"]*h, f["fx1"]*w, f["fy1"]*h)
    shape = f.get("shape", "rect")
    return b, shape

def point_in_box(b, shape, x, y):
    if shape == "ellipse":
        cx = (b[0] + b[2]) / 2.0
        cy = (b[1] + b[3]) / 2.0
        rx = (b[2] - b[0]) / 2.0
        ry = (b[3] - b[1]) / 2.0
        if rx <= 0 or ry <= 0: return False
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0
    return b[0] <= x <= b[2] and b[1] <= y <= b[3]

def hit_corner(b, x, y, tol):
    cs = [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]
    best, bi = None, None
    for i, (cx, cy) in enumerate(cs):
        d = max(abs(x - cx), abs(y - cy))
        if d <= tol and (best is None or d < best):
            best, bi = d, i
    return bi

def snap_to(v, g):
    return int(round(v / g) * g) if g > 0 else int(round(v))

if __name__ == "__main__":
    b = norm_box(10.6, 20.4, 5.1, 8.9)
    assert b == (5, 9, 11, 20), b
    assert valid_box(b)
    f = to_frac(b, "rect", 100, 100)
    assert "shape" not in f, f
    f2 = to_frac(b, "ellipse", 100, 100)
    assert f2.get("shape") == "ellipse", f2
    b2, s2 = from_frac(f2, 100, 100)
    assert b2 == b and s2 == "ellipse"
    b3, s3 = from_frac(f, 100, 100)
    assert b3 == b and s3 == "rect"
    assert point_in_box((0,0,10,10), "rect", 5, 5)
    assert not point_in_box((0,0,10,10), "rect", 11, 5)
    assert point_in_box((0,0,10,10), "ellipse", 5, 5)
    assert not point_in_box((0,0,10,10), "ellipse", 0, 0)
    assert hit_corner((0,0,10,10), 1, 1, 3) == 0
    print("SHAPES_OK")
