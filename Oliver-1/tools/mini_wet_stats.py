"""OLIVER-MINI-WET-STATS v1 — разбор ЖИВЫХ прогонов (dry/wet) по frames.jsonl.
[ЗАМЕР 30.11 wet#1] catch при inzone 1.0, press 3; wet#2 обрезан --secs 30 на prog 0.783,
все выходы из зоны ВЛЕВО (off -1.05..-1.21) -> смотрим момент переключения hold/release.
По эпизодам: inzone, выходы влево/вправо, размах/скорость маркера, доля hold, press/release,
скорость prog, fps, артефакт zw<150; трасса первых двух левых выходов (+-4 кадра).
Без игры, без X11, без кадров — только jsonl.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_wet_stats.py [папка_записи]
"""
import glob
import json
import os
import statistics as st
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def latest():
    ds = sorted(d for d in glob.glob(os.path.join(ROOT, "logs", "mini_live", "*"))
                if os.path.isfile(os.path.join(d, "frames.jsonl")))
    return ds[-1] if ds else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else latest()
    if not folder or not os.path.isfile(os.path.join(folder, "frames.jsonl")):
        print("нет записи; сначала: tools/mini_live.py --secs 90 --wet")
        raise SystemExit(1)
    rows = [json.loads(l) for l in
            open(os.path.join(folder, "frames.jsonl"), encoding="utf-8") if l.strip()]
    print("запись: %s · строк %d" % (folder, len(rows)))
    for ep in sorted(set(r["ep"] for r in rows)):
        er = [r for r in rows if r["ep"] == ep]
        play = [r for r in er if r.get("zone") and r.get("mx") is not None]
        print("")
        print("=== эпизод %d: строк %d · игровых %d ===" % (ep, len(er), len(play)))
        if not play:
            print("  игровых кадров нет")
            continue
        dur = (play[-1]["t"] - play[0]["t"]) / 1000.0
        inz = sum(1 for r in play if r.get("inside")) / float(len(play))
        left = [i for i, r in enumerate(play) if (r.get("off") or 0.0) < -1.0]
        right = [i for i, r in enumerate(play) if (r.get("off") or 0.0) > 1.0]
        mxs = [r["mx"] for r in play]
        speeds = []
        for a, b in zip(play, play[1:]):
            dt = (b["t"] - a["t"]) / 1000.0
            if 0 < dt <= 0.5:
                speeds.append(abs(b["mx"] - a["mx"]) / dt)
        hold = sum(1 for r in play if r["cmd"] == "hold") / float(len(play))
        presses = sum(1 for a, b in zip(play, play[1:])
                      if a["cmd"] != "hold" and b["cmd"] == "hold")
        releases = sum(1 for a, b in zip(play, play[1:])
                       if a["cmd"] == "hold" and b["cmd"] != "hold")
        pr = [r["prog"] for r in play if r.get("prog") is not None]
        rate = (pr[-1] - pr[0]) / dur if pr and dur > 0 else None
        zwn = sum(1 for r in play if (r.get("zw") or 154) < 150)
        print("  игра %.1f с · в зоне %.3f · выходы ВЛЕВО %d ВПРАВО %d"
              % (dur, inz, len(left), len(right)))
        print("  маркер: размах %.1f px · скорость мед %s макс %s px/s"
              % (max(mxs) - min(mxs),
                 ("%.0f" % med(speeds)) if speeds else "-",
                 ("%.0f" % max(speeds)) if speeds else "-"))
        print("  hold %.2f · press %d release %d · prog %s->%s (%s/с)"
              % (hold, presses, releases,
                 pr[0] if pr else "-", pr[-1] if pr else "-",
                 ("%.3f" % rate) if rate is not None else "-"))
        print("  артефакт zw<150 (маркер на крае): %d кадров" % zwn)
        for i in left[:2]:
            lo, hi = max(0, i - 4), min(len(play), i + 5)
            print("  трасса левого выхода @%.1fs:" % (play[i]["t"] / 1000.0))
            for r in play[lo:hi]:
                print("    t%6.2f mx%7.1f off%6.2f in=%-5s %s"
                      % (r["t"] / 1000.0, r["mx"], r.get("off") or 0.0,
                         r.get("inside"), r["cmd"]))
    last = rows[-1]
    print("")
    print("финальная команда: %s · %s"
          % (last["cmd"], "OK (отпущена)" if last["cmd"] == "release"
             else "ВНИМАНИЕ: не release"))
    dts = [b["t"] - a["t"] for a, b in zip(rows, rows[1:])]
    m = med(dts)
    print("fps по всему прогону: %.1f" % (1000.0 / m) if m else "fps: -")
    print("=== ГОТОВО ===")


if __name__ == "__main__":
    main()
