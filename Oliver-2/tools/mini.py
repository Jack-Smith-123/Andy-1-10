"""OLIVER-MINI-MEASURE v3: траектория ПОПЛАВКА + прогресс рыбки, верный scale времён.
marks.txt хранит время в СЕКундах — v2 делил как на мс и завышал скорость в 1000 раз.
Запуск: ./venv/bin/python tools/mini.py   (офлайн, игра не нужна)
"""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
from app import config
from data.sets import load_sets
from vision import mini, legacy

cfg = config.load()
p = legacy.params(cfg.get("detector", {}))
sets = load_sets(os.path.join(cfg["paths"]["andy_shots"], "group3"), classes=("mini",))
if not sets:
    print("нет group3/mini"); raise SystemExit(1)


def times(folder, n):
    """Время кадров в МС. marks.txt может быть в секундах — определяем по медиане."""
    mp = os.path.join(folder, "marks.txt")
    ts = []
    if os.path.exists(mp):
        for ln in open(mp, encoding="utf-8", errors="replace"):
            m = re.match(r"\s*(\d+)\s+(\d+(?:\.\d+)?)", ln)
            if m:
                ts.append(float(m.group(2)))
    if len(ts) >= n:
        t = np.array(ts[:n], dtype=float)
        d = np.diff(t)
        med = float(np.median(d)) if len(d) else 0.0
        if 0.0 < med < 1.0:
            return t * 1000.0, "marks.txt сек→мс"
        if med >= 1.0:
            return t, "marks.txt мс"
    fps = 12.0
    mt = os.path.join(folder, "meta.txt")
    if os.path.exists(mt):
        m = re.search(r"fps=(\d+)", open(mt, encoding="utf-8", errors="replace").read())
        if m:
            fps = float(m.group(1))
    return np.arange(n) * (1000.0 / fps), "meta fps=%.0f" % fps


out = {}
for name, (cls, folder, fs) in sorted(sets.items()):
    rows = [mini.read(Image.open(os.path.join(folder, f)), p) for f in fs]
    have = [i for i, r in enumerate(rows) if r]
    mk = [i for i in have if rows[i]["marker"]]
    fk = [i for i in have if rows[i].get("fish")]
    print("=== %s: кадров %d · зона %d · маркер %d · рыбка %d ==="
          % (name, len(fs), len(have), len(mk), len(fk)))
    if not mk:
        print("  маркер не найден"); continue
    ts, src = times(folder, len(fs))
    dt_all = np.diff(ts)
    xs = np.array([rows[i]["marker"]["x"] for i in mk], dtype=float)
    tt = np.array([ts[i] for i in mk], dtype=float)
    zw = np.array([rows[i]["zw"] for i in have], dtype=float)
    ins = sum(1 for i in mk if rows[i]["inside"])
    dt = np.diff(tt); dx = np.diff(xs)
    ok = dt > 1.0
    v = np.abs(dx[ok] / dt[ok]) * 1000.0 if ok.any() else np.array([0.0])
    rev = sum(1 for i in range(1, len(dx)) if dx[i] * dx[i-1] < 0)
    print("  dt: %s · медиана %.0f мс" % (src, float(np.median(dt_all)) if len(dt_all) else 0))
    print("  зона w: мед %.0f мин %.0f макс %.0f" % (np.median(zw), zw.min(), zw.max()))
    print("  маркер x: мин %.0f макс %.0f · размах %.0f px" % (xs.min(), xs.max(), xs.max()-xs.min()))
    print("  скорость px/с: мед %.0f макс %.0f · разворотов %d" % (np.median(v), v.max(), rev))
    print("  в зоне: %d/%d (%.0f%%)" % (ins, len(mk), 100.0*ins/len(mk)))
    print("  первые 16 x: " + ", ".join("%.0f" % x for x in xs[:16]))
    ser = []
    if fk:
        pr = np.array([rows[i]["prog"] for i in fk], dtype=float)
        rises = sum(1 for i in range(1, len(pr)) if pr[i] > pr[i-1] + 0.005)
        print("  прогресс рыбки: %.2f → %.2f · растёт в %d/%d шагов"
              % (pr[0], pr[-1], rises, len(pr)-1))
        ser = [dict(t=float(ts[i]), prog=rows[i]["prog"]) for i in fk]
    out[name] = dict(frames=len(fs), zone=len(have), marker=len(mk), fish=len(fk),
                     dt_src=src, dt_med=float(np.median(dt_all)) if len(dt_all) else 0,
                     zw_med=float(np.median(zw)), zw_min=float(zw.min()), zw_max=float(zw.max()),
                     x_min=float(xs.min()), x_max=float(xs.max()),
                     v_med=float(np.median(v)), v_max=float(v.max()), reversals=int(rev),
                     inside=ins, dt_ms=dt.tolist(), dx_px=dx.tolist(),
                     series=[dict(t=float(ts[i]), x=rows[i]["marker"]["x"],
                                  z=list(rows[i]["zone"]), off=rows[i].get("off"),
                                  inside=rows[i]["inside"]) for i in mk],
                     progress=ser)

with open("logs/mini_measure.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)
print("")
print("отчёт: logs/mini_measure.json")
print("КРИТЕРИЙ: dt ~90 мс, скорость десятки px/с (не тысячи), маркер в большинстве кадров зоны")
