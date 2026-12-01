"""OLIVER-MINI-PROG-PROBE v1 — почему рыбка едет НАЗАД и сколько выходов влево настоящие.
[НАБЛЮДЕНИЕ 30.11, wet 204825] на сложной рыбе рыбка при отпускании кнопки чуть едет назад.
Две гипотезы, различимые по уже записанному jsonl (кадры ~90 мс, есть prog/inside/off/cmd):
  [ГИП-A] prog падает, когда МАРКЕР ВНЕ зоны (кнопка ни при чём);
  [ГИП-B] prog падает, когда КНОПКА ОТПУЩЕНА (зона ни при чём).
Плюс артефакт зоны: zw<154 бывает ровно когда маркер на левом крае (плюмаж закрывает
зелёные колонки) -> off завышен по модулю, inside=False ложно. Модальная зона эпизода
= эталон (зона статична), пересчитываем off/inside и сравниваем.
Физика для настройки: тормозное ускорение и тормозной путь против полузоны.
Без игры, без X11, без кадров — только jsonl.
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


def latest():
    ds = sorted(d for d in glob.glob(os.path.join(ROOT, "logs", "mini_live", "*"))
                if os.path.isfile(os.path.join(d, "frames.jsonl")))
    return ds[-1] if ds else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def fmt(x, w=7, p=3):
    return ("%+*.*f" % (w, p, x)) if x is not None else " " * (w - 1) + "-"


def line(name, rates):
    if not rates:
        print("  %-18s %5d %8s %8s" % (name, 0, "-", "-"))
        return
    neg = 100.0 * sum(1 for r in rates if r < -1e-6) / len(rates)
    print("  %-18s %5d %8s %7.0f%%" % (name, len(rates), fmt(med(rates)), neg))


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else latest()
    if not folder or not os.path.isfile(os.path.join(folder, "frames.jsonl")):
        print("нет записи; сначала: tools/mini_live.py --secs 90 --wet")
        raise SystemExit(1)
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

        buckets = {}
        for a, b in zip(play, play[1:]):
            dt = b["t"] - a["t"]
            if not (0 < dt <= DT_MAX):
                continue
            rate = (b["prog"] - a["prog"]) / dt * 1000.0
            buckets.setdefault((bool(a.get("inside")), a.get("cmd")), []).append(rate)
        print("")
        print("  --- ПРОГРЕСС: что двигает рыбку назад ---")
        print("  %-18s %5s %8s %8s" % ("состояние кадра", "n", "prog/с", "падений"))
        line("в зоне + hold", buckets.get((True, "hold"), []))
        line("в зоне + release", buckets.get((True, "release"), []))
        line("ВНЕ + hold", buckets.get((False, "hold"), []))
        line("ВНЕ + release", buckets.get((False, "release"), []))
        ins = buckets.get((True, "hold"), []) + buckets.get((True, "release"), [])
        out = buckets.get((False, "hold"), []) + buckets.get((False, "release"), [])
        hold = buckets.get((True, "hold"), []) + buckets.get((False, "hold"), [])
        rel = buckets.get((True, "release"), []) + buckets.get((False, "release"), [])
        print("  по зоне:   в зоне %s · вне %s" % (fmt(med(ins)), fmt(med(out))))
        print("  по кнопке: hold   %s · release %s" % (fmt(med(hold)), fmt(med(rel))))
        mi, mo = med(ins), med(out)
        mh = med(buckets.get((True, "hold"), []))
        mr = med(buckets.get((True, "release"), []))
        if mi is not None and mo is not None and mi > 0 > mo:
            if mh is not None and mr is not None and mh > 0 and mr > 0:
                print("  [ВЫВОД] знак задаёт ЗОНА, не кнопка -> [ГИП-A]: вне зоны прогресс падает")
            else:
                print("  [ВЫВОД] вне зоны падает; в зоне release тоже минус -> кнопка тоже влияет")
        elif mh is not None and mr is not None and mh > 0 > mr:
            print("  [ВЫВОД] знак задаёт КНОПКА -> [ГИП-B]: отпустил = рыбка назад")
        else:
            print("  [ВЫВОД] неоднозначно — мало кадров, нужен ещё прогон")

        print("")
        print("  --- ЗОНА: сколько выходов влево НАСТОЯЩИЕ ---")
        zw_bad = [r for r in play if (r.get("zw") or 0) < (x1 - x0) - 1]
        raw_l = sum(1 for r in play if (r.get("off") or 0.0) < -1.0)
        raw_r = sum(1 for r in play if (r.get("off") or 0.0) > 1.0)
        toff = [(r["mx"] - c) / h for r in play]
        true_l = sum(1 for o in toff if o < -1.0)
        true_r = sum(1 for o in toff if o > 1.0)
        flip = sum(1 for r in play
                   if bool(r.get("inside")) != (x0 <= r["mx"] <= x1))
        print("  кадров с суженной зоной zw<%d: %d" % (x1 - x0, len(zw_bad)))
        if zw_bad:
            print("    примеры: " + "; ".join(
                "mx%.1f zone%s zw%s off%s" % (r["mx"], r["zone"], r["zw"], r["off"])
                for r in zw_bad[:3]))
        print("  выходы ВЛЕВО: по логу %d кадров -> по эталонной зоне %d" % (raw_l, true_l))
        print("  выходы ВПРАВО: по логу %d -> %d" % (raw_r, true_r))
        print("  inside неверен в %d кадрах · в зоне: лог %.3f -> эталон %.3f"
              % (flip,
                 sum(1 for r in play if r.get("inside")) / float(len(play)),
                 sum(1 for o in toff if -1.0 <= o <= 1.0) / float(len(play))))
        runs = []
        cur = []
        for r, o in zip(play, toff):
            if o < -1.0 or o > 1.0:
                cur.append((r, o))
            elif cur:
                runs.append(cur)
                cur = []
        if cur:
            runs.append(cur)
        if runs:
            durs = [(g[-1][0]["t"] - g[0][0]["t"]) + dtmed for g in runs]
            over = [max(abs(o) - 1.0 for _, o in g) * h for g in runs]
            print("  вылазок %d · медиана %.0f мс · макс %.0f мс · вылет мед %.1f px макс %.1f px"
                  % (len(runs), med(durs), max(durs), med(over), max(over)))
        else:
            print("  вылазок нет")

        print("")
        print("  --- ФИЗИКА: успевает ли маркер затормозить ---")
        vs = []
        for a, b in zip(play, play[1:]):
            dt = (b["t"] - a["t"]) / 1000.0
            if 0 < dt <= 0.5:
                vs.append(((a["t"] + b["t"]) / 2.0,
                           (b["mx"] - a["mx"]) / dt, a.get("cmd")))
        brake = []
        for (t1, v1, c1), (t2, v2, c2) in zip(vs, vs[1:]):
            dt = (t2 - t1) / 1000.0
            if not (0 < dt <= 0.5) or c1 != c2:
                continue
            if (c1 == "hold" and v1 < -5) or (c1 == "release" and v1 > 5):
                brake.append(abs((v2 - v1) / dt))
        vmax = max((abs(v) for _, v, _ in vs), default=0.0)
        vmed = med([abs(v) for _, v, _ in vs]) or 0.0
        ab = med(brake)
        print("  скорость: мед %.0f макс %.0f px/s · тормозное ускорение мед %s px/s² (n%d)"
              % (vmed, vmax, ("%.0f" % ab) if ab else "-", len(brake)))
        if ab:
            stop = vmax * vmax / (2 * ab)
            print("  тормозной путь с макс скорости: %.0f px при полузоне %.0f px -> %s"
                  % (stop, h, "НЕ успевает" if stop > h else "успевает"))
            print("  время до остановки с макс скорости: %.0f мс (lookahead сейчас 120 мс)"
                  % (1000.0 * vmax / ab))
    print("")
    print("=== ГОТОВО ===")


if __name__ == "__main__":
    main()
