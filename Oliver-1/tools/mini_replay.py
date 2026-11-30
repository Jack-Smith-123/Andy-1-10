"""OLIVER-MINI-REPLAY v1: ЗАМЕР контроллера мини-игры офлайн (сухой).
Позитивы group3/mini (записи человека). Без кликов, без X11 — только файлы.
Путь кадра: vision/mini.read -> brain/mini_ctrl.feed (как будет вживую).
Читатель уже мерится tools/mini.py (measure v3) и tools/minidump.py; этот инструмент
добавляет ПРОГОН КОНТРОЛЛЕРА по тем же кадрам и косвенный замер hold_dir.
Время: data/times.read -> секунды (marks.txt хранит секунды), в ctrl.feed идёт t*1000.
Согласие направления считаем ТОЛЬКО на переходе play->play (lost/done не портят замер).
В конфиг НЕ пишет: logs/mini_replay.json.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_replay.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image

from app import config
from brain.mini_ctrl import MiniCtrl
from data.sets import load_sets
from data.times import read as read_times
from vision import legacy, mini

DX_MIN = 2.0     # px: движение меньше — шум, в замер направления не берём [ГИП]
DT_MAX = 0.5     # с: пауза больше — скорость не считаем

def med(xs):
    return float(np.median(xs)) if xs else None

def run_set(folder, fs, p, mp):
    ts, src = read_times(folder, len(fs))
    ctrl = MiniCtrl(mp)
    zone = mark = fish = 0
    zws, offs, speeds = [], [], []
    progs = []
    agree = moved = 0
    prev = None  # (t, x_or_None, cmd, st)
    for f, t in zip(fs, ts):
        with Image.open(os.path.join(folder, f)) as im:
            m = mini.read(im.convert("RGB"), p)
        st = ctrl.feed(t * 1000.0, m)
        if m is not None:
            zone += 1
            zws.append(m["zw"])
            if m.get("marker") is not None:
                mark += 1
                if m.get("off") is not None:
                    offs.append(abs(m["off"]))
            if m.get("fish") is not None:
                fish += 1
            if m.get("prog") is not None:
                progs.append(m["prog"])
            if (prev is not None and prev[3] == "play" and st == "play"
                    and m.get("marker") is not None and prev[1] is not None):
                dt = t - prev[0]
                if 0 < dt <= DT_MAX:
                    dx = m["marker"]["x"] - prev[1]
                    speeds.append(abs(dx) / dt)
                    if abs(dx) >= DX_MIN:
                        hd = int(mp.get("hold_dir", 1))
                        want = hd if prev[2] == "hold" else -hd
                        moved += 1
                        agree += 1 if (dx > 0) == (want > 0) else 0
        prev = (t, m["marker"]["x"] if m and m.get("marker") else None, ctrl.cmd, st)
    n = len(fs)
    dur = max(1e-6, ts[-1] - ts[0]) if n > 1 else 1e-6
    s = ctrl.stats()
    r = dict(frames=n, src=src, dur=dur, zone=zone, marker=mark, fish=fish,
             zw_med=med(zws), off_med=med(offs),
             v_med=med(speeds), v_max=max(speeds) if speeds else None,
             prog_first=progs[0] if progs else None,
             prog_last=progs[-1] if progs else None,
             agree=agree, moved=moved, ctrl=s)
    return r

def main():
    cfg = config.load()
    root = os.path.join(cfg["paths"]["andy_shots"], "group3")
    sets = load_sets(root, classes=("mini",))
    if not sets:
        print("нет mini-наборов в %s" % root)
        print("запиши их Andy-8: F2 во время мини-игры, папки shots/group3/mini/tryNN")
        raise SystemExit(1)
    p = legacy.params(cfg.get("detector", {}))
    mp = cfg.get("mini", {})
    probe = MiniCtrl(mp)
    eff = dict(band=probe.band, lookahead_ms=probe.lookahead_ms,
               hold_dir=probe.hold_dir, done_at=probe.done_at, max_ms=probe.max_ms)
    print("наборы: %s" % root)
    print("контроллер [ГИП до замера]: band=%s lookahead=%s hold_dir=%+d"
          % (eff["band"], eff["lookahead_ms"], eff["hold_dir"]))
    print("")
    print("=== ЧИТАТЕЛЬ mini.read ===")
    print("  %-20s %5s %7s %7s %7s %8s %9s %13s %9s"
          % ("набор", "кадр", "зона", "маркер", "рыбка", "zw мед", "off мед",
             "v мед/макс", "prog"))
    R = {}
    for name, (cls, folder, fs) in sets.items():
        r = run_set(folder, fs, p, mp)
        R[name] = r
        n = r["frames"]
        print("  %-20s %5d %6.0f%% %6.0f%% %6.0f%% %8s %9s %13s %9s"
              % (name, n, 100.0 * r["zone"] / n, 100.0 * r["marker"] / n,
                 100.0 * r["fish"] / n,
                 "%.0f" % r["zw_med"] if r["zw_med"] else "-",
                 "%.2f" % r["off_med"] if r["off_med"] is not None else "-",
                 ("%s/%s" % ("%.0f" % r["v_med"], "%.0f" % r["v_max"]))
                 if r["v_med"] else "-",
                 ("%.2f→%.2f" % (r["prog_first"], r["prog_last"]))
                 if r["prog_first"] is not None else "-"))
    print("")
    print("=== КОНТРОЛЛЕР (сухой, человек играл сам) ===")
    print("  %-20s %7s %6s %8s %9s %12s"
          % ("набор", "в зоне", "hold", "press", "press/с", "согласие dir"))
    tot_agree = tot_moved = 0
    for name, r in R.items():
        s = r["ctrl"]
        dur = r["dur"]
        tot_agree += r["agree"]; tot_moved += r["moved"]
        print("  %-20s %7s %6s %8d %9.1f %12s"
              % (name,
                 "%.2f" % s["inzone"] if s["inzone"] is not None else "-",
                 "%.2f" % s["hold"] if s["hold"] is not None else "-",
                 s["presses"], s["presses"] / dur,
                 ("%d/%d (%.0f%%)" % (r["agree"], r["moved"],
                  100.0 * r["agree"] / r["moved"])) if r["moved"] else "-"))
    print("")
    if tot_moved:
        a = 100.0 * tot_agree / tot_moved
        print("ЗАМЕР НАПРАВЛЕНИЯ: согласие %d/%d (%.0f%%)." % (tot_agree, tot_moved, a))
        if a < 40:
            print("ПОХОЖЕ hold_dir ВЫВЕРНУТ: человек двигал маркер против команды.")
            print("Это косвенный признак — пришли вывод Квену, разберём по кадрам.")
        elif a > 60:
            print("hold_dir=%+d подтверждается косвенно." % eff["hold_dir"])
        else:
            print("НЕОДНОЗНАЧНО: 40-60%% — мало данных или контроллер мажет. Нужны ещё записи.")
    vs = [r["v_med"] for r in R.values() if r["v_med"]]
    zs = [r["zw_med"] for r in R.values() if r["zw_med"]]
    if vs and zs:
        v, half = med(vs), med(zs) / 2.0
        print("ПРИКИДКА [ГИП]: при v=%.0f px/s и полузоне %.0f px кадр 83 мс = %.0f px хода;"
              % (v, half, v * 0.083))
        print("  lookahead 120 мс = %.2f полузоны — band 0.35 выглядит разумно, но ЗАМЕР решает."
              % (v * 0.120 / half))
    marks = [100.0 * r["marker"] / r["zone"] if r["zone"] else 0.0 for r in R.values()]
    if min(marks) < 90:
        print("ВНИМАНИЕ: маркер <90% ИГРОВЫХ кадров (где есть зона) — чиним mini.read.")
    else:
        print("ЧИТАТЕЛЬ OK: маркер в %.0f%%+ игровых кадров; остальные кадры — вне мини-игры." % min(marks))
    print("")
    print("=== ИТОГ ИГРЫ (done-детект v2) ===")
    for name, r in R.items():
        s = r["ctrl"]
        print("  %-20s done=%s результат=%s timeout=%s prog_last=%s"
              % (name, s["done"], s.get("result"), s["timeout"], s["prog"]))
    rep = dict(params=dict(mp), eff=eff, dx_min=DX_MIN, sets=R,
               agree=tot_agree, moved=tot_moved)
    os.makedirs(os.path.join(config.ROOT, "logs"), exist_ok=True)
    path = os.path.join(config.ROOT, "logs", "mini_replay.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=2)
    print("отчёт: logs/mini_replay.json — пришли вывод Квену :)")

if __name__ == "__main__":
    main()
