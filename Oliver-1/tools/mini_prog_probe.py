"""OLIVER-MINI-PROG-PROBE v2 — почему рыбка едет НАЗАД (средние, эталонная зона, лаг).
[ЗАМЕР 30.11 v1] медиана на квантованном prog (шаг 1/202~0.005) даёт 0.000 даже
там, где прогресс растёт; бакеты по сырому inside заражены 29-33 фантомными кадрами.
v2: СРЕДНИЕ скорости, бакеты по ЭТАЛОННОЙ (модальной) зоне, лаг-бакеты по кадрам
после возвращения в зону (инерция рыбки?), флаг скачков >40 px/кадр с mn/msrc
(виновник vmax=765), робастная физика p95 вместо max. Только jsonl, без игры.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_prog_probe.py [папка_записи]
"""
import glob
import json
import os
import statistics as st
import sys
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DT_MAX = 500.0
JUMP_PX = 40.0

def latest():
    ds = sorted(d for d in glob.glob(os.path.join(ROOT, "logs", "mini_live", "*"))
                if os.path.isfile(os.path.join(d, "frames.jsonl")))
    return ds[-1] if ds else None

def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None

def mean(xs):
    return sum(xs) / len(xs) if xs else None

def fmt(x, w=7, p=3):
    return ("%+*.*f" % (w, p, x)) if x is not None else " " * (w - 1) + "-"

def line(name, rates):
    if not rates:
        print("  %-24s %5d %8s %8s" % (name, 0, "-", "-"))
        return
    neg = 100.0 * sum(1 for r in rates if r < -1e-6) / len(rates)
    print("  %-24s %5d %8s %7.0f%%" % (name, len(rates), fmt(mean(rates)), neg))

def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else latest()
    if not folder or not os.path.isfile(os.path.join(folder, "frames.jsonl")):
        print("нет записи"); raise SystemExit(1)
    rows = [json.loads(l) for l in
            open(os.path.join(folder, "frames.jsonl"), encoding="utf-8") if l.strip()]
    print("запись: %s · строк %d" % (folder, len(rows)))
    for ep in sorted(set(r.get("ep", 1) for r in rows)):
        play = [r for r in rows if r.get("ep", 1) == ep and r.get("zone")
                and r.get("prog") is not None and r.get("mx") is not None]
        print("")
        print("=== эпизод %d: игровых кадров %d ===" % (ep, len(play)))
        if len(play) < 5:
            print("  мало кадров — пропускаю")
            continue
        zx = Counter(tuple(r["zone"]) for r in play).most_common(1)[0][0]
        x0, x1 = zx
        c = (x0 + x1) / 2.0
        h = max(1.0, (x1 - x0) / 2.0)
        dts = [b["t"] - a["t"] for a, b in zip(play, play[1:])
               if 0 < b["t"] - a["t"] <= DT_MAX]
        dtmed = med(dts) or 90.0
        print("  эталонная зона (мода): %s · полузона %.0f px · кадр %.0f мс"
              % (str(zx), h, dtmed))
        tin = [x0 <= r["mx"] <= x1 for r in play]
        toff = [(r["mx"] - c) / h for r in play]
        buckets = {}
        for i, (a, b) in enumerate(zip(play, play[1:])):
            dt = b["t"] - a["t"]
            if not (0 < dt <= DT_MAX):
                continue
            rate = (b["prog"] - a["prog"]) / dt * 1000.0
            buckets.setdefault((tin[i], a.get("cmd")), []).append(rate)
        print("")
        print("  --- ПРОГРЕСС: СРЕДНИЕ по эталонной зоне ---")
        print("  %-24s %5s %8s %8s" % ("состояние кадра", "n", "prog/с", "падений"))
        line("в зоне + hold", buckets.get((True, "hold"), []))
        line("в зоне + release", buckets.get((True, "release"), []))
        line("ВНЕ + hold", buckets.get((False, "hold"), []))
        line("ВНЕ + release", buckets.get((False, "release"), []))
        mh = mean(buckets.get((True, "hold"), []))
        mr = mean(buckets.get((True, "release"), []))
        mo = mean(buckets.get((False, "hold"), [])
                  + buckets.get((False, "release"), []))
        if mh is not None and mr is not None and mo is not None:
            if mh > 0.005 and mr > 0.005 and mo <= 0.005:
                print("  [ВЫВОД] в зоне растёт при ОБЕИХ кнопках, вне — стоит/назад"
                      " -> [ГИП-A]: решает ЗОНА, не кнопка")
            elif mr < -0.005 and mh > 0.005:
                print("  [ВЫВОД] в зоне при release ПАДАЕТ -> [ГИП-B]: решает КНОПКА")
            else:
                print("  [ВЫВОД] смешано: hold %s release %s вне %s — смотри лаг"
                      % (fmt(mh), fmt(mr), fmt(mo)))
        sin = [0] * len(play)
        sout = [0] * len(play)
        ki = ko = 0
        for i, v in enumerate(tin):
            ki = ki + 1 if v else 0
            ko = 0 if v else ko + 1
            sin[i] = ki
            sout[i] = ko
        lag = {"возврат 1-3 кадр": [], "возврат 4-6": [], "в зоне давно 7+": [],
               "вне 1-3 кадр": [], "вне 4+": []}
        for i, (a, b) in enumerate(zip(play, play[1:])):
            dt = b["t"] - a["t"]
            if not (0 < dt <= DT_MAX):
                continue
            rate = (b["prog"] - a["prog"]) / dt * 1000.0
            if tin[i]:
                k = sin[i]
                key = ("возврат 1-3 кадр" if k <= 3 else
                       "возврат 4-6" if k <= 6 else "в зоне давно 7+")
            else:
                key = "вне 1-3 кадр" if sout[i] <= 3 else "вне 4+"
            lag[key].append(rate)
        print("")
        print("  --- ЛАГ: инерция рыбки после возвращения в зону? ---")
        for k in ("возврат 1-3 кадр", "возврат 4-6", "в зоне давно 7+",
                  "вне 1-3 кадр", "вне 4+"):
            line(k, lag[k])
        print("")
        print("  --- СКАЧКИ МАРКЕРА >%.0f px/кадр (кандидаты vmax=765) ---" % JUMP_PX)
        jumps = []
        for a, b in zip(play, play[1:]):
            dt = (b["t"] - a["t"]) / 1000.0
            if 0 < dt <= 0.5 and abs(b["mx"] - a["mx"]) > JUMP_PX:
                jumps.append((a, b, dt))
        print("  скачков: %d" % len(jumps))
        for a, b, dt in jumps[:6]:
            print("    t%.2f mx %.1f->%.1f (%+.0f px, %.0f px/s) mn %s->%s src %s->%s cmd %s"
                  % (a["t"] / 1000.0, a["mx"], b["mx"], b["mx"] - a["mx"],
                     abs(b["mx"] - a["mx"]) / dt, a.get("mn"), b.get("mn"),
                     a.get("msrc"), b.get("msrc"), a.get("cmd")))
        vs = []
        for a, b in zip(play, play[1:]):
            dt = (b["t"] - a["t"]) / 1000.0
            if 0 < dt <= 0.5 and abs(b["mx"] - a["mx"]) <= JUMP_PX:
                vs.append(((a["t"] + b["t"]) / 2.0,
                           (b["mx"] - a["mx"]) / dt, a.get("cmd")))
        brake = []
        for (t1, v1, c1), (t2, v2, c2) in zip(vs, vs[1:]):
            dt = (t2 - t1) / 1000.0
            if not (0 < dt <= 0.5) or c1 != c2:
                continue
            if (c1 == "hold" and v1 < -5) or (c1 == "release" and v1 > 5):
                brake.append(abs((v2 - v1) / dt))
        speeds = sorted(abs(v) for _, v, _ in vs)
        vmed = med(speeds) or 0.0
        p95 = speeds[int(0.95 * (len(speeds) - 1))] if speeds else 0.0
        vmax = speeds[-1] if speeds else 0.0
        ab = med(brake)
        print("")
        print("  --- ФИЗИКА (без скачков): мед %.0f p95 %.0f макс %.0f px/s ---"
              % (vmed, p95, vmax))
        if ab:
            stop = p95 * p95 / (2 * ab)
            margin = h * (1.0 - 0.35)
            print("  тормоз %.0f px/s² (n%d) · путь с p95: %.0f px"
                  % (ab, len(brake), stop))
            print("  против полузоны %.0f px: %s · против запаса после band 0.35 (%.0f px): %s"
                  % (h, "успевает" if stop <= h else "НЕ успевает",
                     margin, "успевает" if stop <= margin else "вылетает"))
            print("  время до остановки с p95: %.0f мс (lookahead 120 мс)"
                  % (1000.0 * p95 / ab))
        zw_bad = [r for r in play if (r.get("zw") or 0) < (x1 - x0) - 1]
        raw_l = sum(1 for r in play if (r.get("off") or 0.0) < -1.0)
        true_l = sum(1 for o in toff if o < -1.0)
        flip = sum(1 for r in play if bool(r.get("inside")) != (x0 <= r["mx"] <= x1))
        runs = []
        cur = []
        for r, o in zip(play, toff):
            if abs(o) > 1.0:
                cur.append((r, o))
            elif cur:
                runs.append(cur); cur = []
        if cur:
            runs.append(cur)
        print("")
        print("  --- ЗОНА (как в v1, для сверки) ---")
        print("  суженных кадров %d · выходы влево: лог %d -> эталон %d · inside неверен %d"
              % (len(zw_bad), raw_l, true_l, flip))
        print("  в зоне: лог %.3f -> эталон %.3f"
              % (sum(1 for r in play if r.get("inside")) / float(len(play)),
                 sum(1 for o in toff if abs(o) <= 1.0) / float(len(play))))
        if runs:
            durs = [(g[-1][0]["t"] - g[0][0]["t"]) + dtmed for g in runs]
            over = [max(abs(o) - 1.0 for _, o in g) * h for g in runs]
            print("  вылазок %d · мед %.0f мс макс %.0f мс · вылет мед %.1f px макс %.1f px"
                  % (len(runs), med(durs), max(durs), med(over), max(over)))
        else:
            print("  вылазок нет")
    print("")
    print("=== ГОТОВО ===")

if __name__ == "__main__":
    main()
