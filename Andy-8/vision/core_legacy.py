import numpy as np
from PIL import Image

P = dict(red=40, thick=6, bright=110, neutral=8, rw=8, up=2, down=12, min_total=3, min_blob=4)

def comps(mask):
    pts = set(map(tuple, np.argwhere(mask)))
    out = []
    while pts:
        s = pts.pop(); stack = [s]; c = [s]
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    n = (y+dy, x+dx)
                    if n in pts:
                        pts.remove(n); stack.append(n); c.append(n)
        out.append(c)
    return out

def red_mask(a, red, k):
    R, G, B = a[:,:,0], a[:,:,1], a[:,:,2]
    m = ((R-G > red) & (R-B > red)).astype(np.int16)
    if k <= 1: return m.astype(bool)
    h, w = m.shape
    cnt = np.zeros_like(m)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ys = slice(max(0,dy), h+min(0,dy)); xs = slice(max(0,dx), w+min(0,dx))
            ys2 = slice(max(0,-dy), h+min(0,-dy)); xs2 = slice(max(0,-dx), w+min(0,-dx))
            cnt[ys, xs] += m[ys2, xs2]
    return (m > 0) & (cnt >= k)

def anchor(a, red=40, thick=6):
    cs = comps(red_mask(a, red, thick))
    if not cs: cs = comps(red_mask(a, red, 1))
    if not cs: return None
    def score(c):
        ys = [y for y,x in c]; xs = [x for y,x in c]
        box = (max(ys)-min(ys)+1) * (max(xs)-min(xs)+1)
        return len(c) * len(c) / box
    c = max(cs, key=score)
    ys = [int(y) for y,x in c]; xs = [int(x) for y,x in c]
    return dict(n=int(len(c)), cx=(min(xs)+max(xs))//2, by=max(ys),
                box=(min(xs), min(ys), max(xs), max(ys)), ncomp=int(len(cs)))

def white(a, bright, neutral):
    mx = a.max(2); mn = a.min(2)
    return (mx > bright) & ((mx-mn)*neutral < mx)

def roi_box(an, p, h, w):
    return (int(max(0, an["cx"]-p["rw"])), int(max(0, an["by"]-p["up"])),
            int(min(w, an["cx"]+p["rw"]+1)), int(min(h, an["by"]+p["down"]+1)))

def blob_of(mask, an, p):
    h, w = mask.shape
    x0, y0, x1, y1 = roi_box(an, p, h, w)
    m = mask[y0:y1, x0:x1].astype(np.int16)
    total = int(m.sum()); best = 0
    if m.shape[0] >= 3 and m.shape[1] >= 3:
        s = np.zeros((m.shape[0]-2, m.shape[1]-2), dtype=np.int16)
        for dy in range(3):
            for dx in range(3):
                s += m[dy:dy+s.shape[0], dx:dx+s.shape[1]]
        best = int(s.max())
    clip = (x0 == 0 or y0 == 0 or x1 == w or y1 == h)
    return total, best, (x0,y0,x1,y1), clip

def measure(a, an, p):
    wm = white(a, p["bright"], p["neutral"])
    total, best, roi, clip = blob_of(wm, an, p)
    x0, y0, x1, y1 = roi
    sub = a[y0:y1, x0:x1]
    if sub.size:
        mx = sub.max(2)
        rmax = int(mx.max()); rmin = int(mx.min()); rmean = round(float(mx.mean()), 1)
    else:
        rmax = rmin = 0; rmean = 0.0
    return dict(total=total, blob=best, roi=roi, clip=clip,
                bite=(total < p["min_total"] or best < p["min_blob"]),
                roi_max=rmax, roi_min=rmin, roi_mean=rmean, white_all=int(wm.sum()))

def analyze(im, p=P):
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    an = anchor(a, p["red"], p.get("thick", 6))
    if an is None: return None
    r = measure(a, an, p); r.update(an); r["arr"] = a
    return r

def seq_stats(pairs, p):
    f = [(t < p["min_total"] or b < p["min_blob"]) for t, b in pairs]
    n = len(f); zeros = sum(f)
    dv = sum(1 for i in range(1, n) if f[i] and not f[i-1])
    run = mx = 0
    for v in f:
        run = run+1 if v else 0
        mx = max(mx, run)
    return dict(n=n, zeros=zeros, dives=dv, maxrun=mx,
                frac=round(zeros/n, 3) if n else 0.0,
                seq="".join("1" if v else "0" for v in f))

def calibrate(sets, base=None):
    p0 = dict(base or P); data = {}
    for cls, ims in sets.items():
        arrs = []
        for im in ims:
            a = np.asarray(im.convert("RGB"), dtype=np.int16)
            an = anchor(a, p0["red"], p0.get("thick", 6))
            if an: arrs.append((a, an))
        data[cls] = arrs
    best = None
    for bright in (90, 110, 130, 150, 170):
        for neutral in (4, 6, 8, 10, 12):
            for rw in (6, 8, 10):
                p = dict(p0, bright=bright, neutral=neutral, rw=rw)
                vals = {c: [measure(a, an, p) for a, an in arrs] for c, arrs in data.items()}
                if not vals.get("idle") or not vals.get("bite"): continue
                mi = min(v["blob"] for v in vals["idle"]); mb = max(v["blob"] for v in vals["bite"])
                ti = min(v["total"] for v in vals["idle"]); tb = max(v["total"] for v in vals["bite"])
                key = (min(mi-mb, ti-tb), mi+ti)
                if best is None or key > best[0]:
                    best = (key, p, dict(gap=min(mi-mb, ti-tb), idle_blob=mi, bite_blob=mb,
                                         idle_total=ti, bite_total=tb))
    return best

def calibrate_seq(groups, base=None, progress=None, collect=None):
    p0 = dict(base or P); data = {}
    for cls, seqs in groups.items():
        out = []
        for seq in seqs:
            items = []
            for im in seq:
                a = np.asarray(im.convert("RGB"), dtype=np.int16)
                an = anchor(a, p0["red"], p0.get("thick", 6))
                if an is not None: items.append((a, an))
            if len(items) >= 4: out.append(items)
        data[cls] = out
    if not data.get("idle") or not data.get("bite"): return None
    best = None; steps = 0
    for bright in (70, 90, 110, 130):
        for neutral in (3, 4, 6, 8, 10):
            masks = {c: [[(white(a, bright, neutral), an) for a, an in seq] for seq in seqs]
                     for c, seqs in data.items()}
            for rw in (5, 6, 8):
                for down in (8, 10, 12):
                    for mb in (2, 3, 4):
                        p = dict(p0, bright=bright, neutral=neutral, rw=rw, down=down, min_blob=mb)
                        st = {}
                        for c, seqs in masks.items():
                            st[c] = [seq_stats([blob_of(m, an, p)[:2] for m, an in seq], p) for seq in seqs]
                        izf = max(s["frac"] for s in st["idle"]); bzf = min(s["frac"] for s in st["bite"])
                        idv = max(s["dives"] for s in st["idle"]); bdv = min(s["dives"] for s in st["bite"])
                        fgap = round(bzf - izf, 3); dgap = bdv - idv
                        key = (fgap, dgap)
                        rep = dict(frac_gap=fgap, dive_gap=dgap,
                                   idle_frac=izf, bite_frac=bzf, idle_dives=idv, bite_dives=bdv,
                                   idle_zeros=max(s["zeros"] for s in st["idle"]),
                                   bite_zeros=min(s["zeros"] for s in st["bite"]),
                                   idle_maxrun=max(s["maxrun"] for s in st["idle"]),
                                   bite_maxrun=min(s["maxrun"] for s in st["bite"]))
                        if collect is not None: collect.append((key, dict(p), rep))
                        if best is None or key > best[0]: best = (key, dict(p), rep)
            steps += 1
            if progress: progress(steps, 20)
    return best
