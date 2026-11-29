"""Цветовые блоки отчёта: HSV, RGB, палитра по выборке кадров набора."""
import numpy as np
from PIL import Image
from vision import hsvstat as hs, palette as pal

PARTS = (("roi", "окно поплавка", "нет"), ("white", "окно · белое", "white"),
         ("red", "bbox красного", "red"))


def sample(files, k):
    k = max(1, int(k))
    if len(files) <= k:
        return list(files)
    step = len(files) / float(k)
    return [files[int(i * step)] for i in range(k)]


def rgb_stat(arr, box, filt):
    x0, y0, x1, y1 = box
    sub = np.asarray(arr, dtype=np.int16)[y0:y1, x0:x1]
    if filt != "нет":
        from vision import bar as vbar
        m = vbar.mask(sub, vbar.PRESETS[filt])
        px = sub[m]
    else:
        px = sub.reshape(-1, 3)
    if px.shape[0] == 0:
        return None
    med = [int(np.median(px[:, i])) for i in range(3)]
    lo = [int(np.percentile(px[:, i], 5)) for i in range(3)]
    hi = [int(np.percentile(px[:, i], 95)) for i in range(3)]
    spread = int(np.median(px.max(1) - px.min(1)))
    return dict(n=int(px.shape[0]), med=med, lo=lo, hi=hi, spread=spread)


def block(g, info, cfg):
    rc = cfg.get("report", {})
    want_h, want_r, want_p = rc.get("hsv", True), rc.get("rgb", True), rc.get("pal", False)
    if not (want_h or want_r or want_p):
        return []
    fs = sample(g["files"], rc.get("color_frames", 6))
    L = []
    A = L.append
    got = {}
    pal_res = None
    for f in fs:
        inf = info.get(f)
        if not inf:
            continue
        try:
            im = Image.open(f).convert("RGB")
        except Exception:
            continue
        arr = np.asarray(im)
        r = inf["r"]
        for key, title, filt in PARTS:
            box = (r or {}).get("box" if key == "red" else "roi")
            if not box:
                continue
            if want_h:
                got.setdefault((key, title, "h"), []).append(
                    hs.measure(arr, tuple(box), filt))
            if want_r:
                got.setdefault((key, title, "r"), []).append(
                    rgb_stat(arr, tuple(box), filt))
        if want_p and pal_res is None:
            pal_res = pal.analyze(im, min_frac=float(rc.get("pal_min", 0.5)), top=8)
    if want_h:
        A("  HSV ПО ОБЛАСТЯМ (медиана по %d кадрам):" % len(fs))
        for (key, title, kind), ms in got.items():
            if kind != "h":
                continue
            gg = hs.group(ms)
            if not gg:
                continue
            A("    %-16s H %.0f±%.0f  S %.0f..%.0f (мед %.0f)  V %.0f..%.0f (мед %.0f)"
              % (title, gg["hc"], gg["htol"], gg["s"]["lo"], gg["s"]["hi"],
                 gg["s"]["med"], gg["v"]["lo"], gg["v"]["hi"], gg["v"]["med"]))
    if want_r:
        A("  RGB ПО ОБЛАСТЯМ:")
        for (key, title, kind), ms in got.items():
            if kind != "r":
                continue
            ok = [m for m in ms if m]
            if not ok:
                continue
            med = [int(np.median([m["med"][i] for m in ok])) for i in range(3)]
            lo = [min(m["lo"][i] for m in ok) for i in range(3)]
            hi = [max(m["hi"][i] for m in ok) for i in range(3)]
            sp = int(np.median([m["spread"] for m in ok]))
            A("    %-16s мед %d,%d,%d  5%% %d,%d,%d  95%% %d,%d,%d  разброс %d"
              % (title, med[0], med[1], med[2], lo[0], lo[1], lo[2],
                 hi[0], hi[1], hi[2], sp))
    if pal_res:
        A("  ПАЛИТРА ПЕРВОГО КАДРА (весь кадр, топ-8):")
        for t in pal.report(pal_res, g["name"])[2:]:
            A("  " + t)
    return L
