"""Замер полос: положение, скорость, разгон, тормозной путь."""
import os
import re
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from vision import bar

OUT = os.path.join(config.ROOT, "logs")
os.makedirs(OUT, exist_ok=True)


def timing(folder, n):
    p = os.path.join(folder, "meta.txt")
    if not os.path.exists(p):
        return None, None
    txt = open(p, encoding="utf-8").read()
    d = re.search(r"длительность=([\d.]+)", txt)
    f = re.search(r"fps=(\d+)", txt)
    dur = float(d.group(1)) if d else None
    dt = dur / max(1, n - 1) if dur else None
    return dt, (int(f.group(1)) if f else None)


def runs_of(deltas, minlen=4):
    out, cur, sign = [], [], 0
    for d in deltas:
        s = 1 if d > 0.05 else (-1 if d < -0.05 else 0)
        if s != sign:
            if len(cur) >= minlen:
                out.append((sign, cur))
            cur, sign = [], s
        if s:
            cur.append(d)
    if len(cur) >= minlen:
        out.append((sign, cur))
    return out


def run(folder):
    fs = sorted(f for f in os.listdir(folder) if f.lower().endswith(".png"))
    if not fs:
        print("нет кадров: " + folder)
        return
    ims = [np.asarray(Image.open(os.path.join(folder, f)).convert("RGB")) for f in fs]
    a0 = ims[0]
    gb = bar.rows_band(bar.mask(a0, bar.PRESETS["green"]))
    bb = bar.rows_band(bar.mask(a0, bar.PRESETS["blue"]))
    dt, fps_set = timing(folder, len(fs))
    print("=== %s  кадров %d  %dx%d ==="
          % ("/".join(folder.rstrip("/").split("/")[-2:]), len(fs), a0.shape[1], a0.shape[0]))
    print("  интервал кадров: %s   (fps в настройках был %s)"
          % ("%.1f мс" % (dt * 1000) if dt else "НЕИЗВЕСТНО — нет meta.txt", fps_set))
    if gb is None and bb is None:
        print("ПОЛОСЫ НЕ НАЙДЕНЫ")
        return
    rows, zl_all, zr_all, dup, gmax = [], [], [], 0, 1
    prev = (None, None)
    for i, a in enumerate(ims):
        bx = fx = None
        if gb:
            sub = a[gb[0]:gb[1]]
            mk = bar.marker(bar.mask(sub, bar.PRESETS["white"]))
            bx = mk["x"] if mk else None
            gmax = max(gmax, mk["groups"] if mk else 1)
            ext = bar.cols_extent(bar.mask(sub, bar.PRESETS["green"]))
            if ext:
                zl_all.append(ext[0])
                zr_all.append(ext[1])
        if bb:
            mk = bar.marker(bar.mask(a[bb[0]:bb[1]], bar.PRESETS["white"]))
            fx = mk["x"] if mk else None
            gmax = max(gmax, mk["groups"] if mk else 1)
        if bx is not None and prev[0] is not None and bx == prev[0] and fx == prev[1]:
            dup += 1
        rows.append((i, bx, fx))
        prev = (bx, fx)
    zl = int(np.median(zl_all)) if zl_all else None
    zr = int(np.median(zr_all)) if zr_all else None
    print("  зелёная полоса y %s..%s   синяя y %s..%s"
          % (gb[0] if gb else "-", gb[1] if gb else "-",
             bb[0] if bb else "-", bb[1] if bb else "-"))
    print("  ЗОНА (медиана): x %s..%s  ширина %s  центр %s"
          % (zl, zr, (zr - zl) if zl else "-", (zl + zr) // 2 if zl else "-"))
    print("  белых пятен в полосе макс %d · одинаковых соседних кадров %d" % (gmax, dup))
    print("  кадр  поплавокX   Δpx    px/с      рыбаX   Δpx    в_зоне")
    db_all, df_all = [], []
    for k in range(len(rows)):
        i, bx, fx = rows[k]
        pb, pf = rows[k - 1][1:] if k else (None, None)
        db = bx - pb if (bx is not None and pb is not None) else None
        df = fx - pf if (fx is not None and pf is not None) else None
        if db is not None:
            db_all.append(db)
        if df is not None:
            df_all.append(df)
        ins = (zl is not None and bx is not None and zl <= bx <= zr)
        print("  %4d  %9s %6s %8s  %8s %6s   %s"
              % (i, "%.1f" % bx if bx is not None else "—",
                 "%+.1f" % db if db is not None else "—",
                 "%.0f" % (db / dt) if (db is not None and dt) else "—",
                 "%.1f" % fx if fx is not None else "—",
                 "%+.1f" % df if df is not None else "—",
                 "да" if ins else ("НЕТ" if bx is not None else "—")))
    print("")
    acc = {}
    for sign, seq in runs_of(db_all):
        a = float(np.polyfit(np.arange(len(seq)), seq, 1)[0])
        acc.setdefault(sign, []).append(a)
    vmax = {}
    for sign, seq in runs_of(db_all, 1):
        vmax[sign] = max(vmax.get(sign, 0.0), max(abs(v) for v in seq))
    for sign, name in ((1, "вправо (зажато)"), (-1, "влево (отпущено)")):
        if sign not in acc:
            continue
        a = float(np.median(acc[sign]))
        v = vmax.get(sign, 0.0)
        stop = v * v / (2 * abs(a)) if abs(a) > 1e-6 else float("inf")
        print("  %s: разгон %.3f px/кадр²  макс |v| %.1f px/кадр  тормозной путь %.0f px"
              % (name, abs(a), v, stop))
        if dt:
            print("      в секундах: разгон %.0f px/с²  макс |v| %.0f px/с"
                  % (abs(a) / dt / dt, v / dt))
    print("  полуширина зоны %s px — тормозной путь должен быть меньше"
          % ((zr - zl) // 2 if zl else "?"))
    path = os.path.join(OUT, "bar_" + "_".join(folder.rstrip("/").split("/")[-2:]) + ".csv")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("кадр,поплавокX,рыбаX,зонаL,зонаR\n")
        for i, bx, fx in rows:
            fh.write("%d,%s,%s,%s,%s\n" % (i, bx, fx, zl, zr))
    print("  сохранено: " + path)


for folder in (sys.argv[1:] or [os.path.join(config.ROOT, "mini", "try01")]):
    run(folder)
