"""OLIVER-SESSION-REPORT v2.1: разбор живого дампа logs/sessions/*.jsonl.
Тот же Trigger, что вживую. Зазоры — ПО ЭПИЗОДАМ (паузы между клёвами не в счёт).
Задержка первого fire от первого нырка — сверка с эталоном 176/179 мс.
Запуск: ./venv/bin/python tools/session.py [файл]
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np

from app import config
from brain.trigger import Trigger

WINDOW_MS = 3000.0


def latest():
    fs = sorted(glob.glob(os.path.join(config.ROOT, "logs", "sessions", "*.jsonl")))
    return fs[-1] if fs else None


def runs_of(flags):
    out, i = [], 0
    while i < len(flags):
        j = i
        while j < len(flags) and flags[j] == flags[i]:
            j += 1
        out.append((flags[i], i, j - 1))
        i = j
    return out


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else latest()
    if not path or not os.path.exists(path):
        print("нет дампа — запусти Оливера, поймай клёв, нажми СТОП")
        raise SystemExit(1)
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    if len(rows) < 5:
        print("дамп слишком короткий: %d кадров" % len(rows))
        raise SystemExit(1)
    ts = [r["t_ms"] for r in rows]
    dt = np.diff(ts)
    print("файл: %s" % path)
    print("кадров %d, длительность %.1f с" % (len(rows), (ts[-1] - ts[0]) / 1000.0))
    print("интервал: медиана %.0f мс (%.1f fps)  q25 %.0f  q75 %.0f  мин %.0f  макс %.0f"
          % (float(np.median(dt)), 1000.0 / float(np.median(dt)),
             float(np.percentile(dt, 25)), float(np.percentile(dt, 75)),
             float(dt.min()), float(dt.max())))
    cfg = config.load()
    tr = Trigger(cfg["trigger"])
    flags, ep_of, fires = [], [], []
    prev = 0
    for r in rows:
        rr = None if r["st"] == "lost" else r
        flags.append(tr.feed(r["t_ms"], rr) == "bite")
        ep_of.append(tr.episodes)
        if tr.fires > prev:
            fires.append(len(flags) - 1)
            prev = tr.fires
    print("состояния: %s" % dict(tr.counts))
    groups = {}
    for i, k in enumerate(ep_of):
        groups.setdefault(k, []).append(i)
    eps = []
    for k in sorted(groups):
        idx = [i for i in groups[k] if flags[i]]
        if not idx:
            continue
        a, b = idx[0], idx[-1]
        rr = runs_of(flags[a:b + 1])
        first = next(x[1] for x in rr if x[0])
        last = max(x[2] for x in rr if x[0])
        gaps = [ts[a + y] - ts[a + x] for v, x, y in rr
                if not v and x > first and y < last]
        fs = [i for i in fires if a <= i <= b]
        eps.append(dict(k=k, a=a, b=b, dives=sum(1 for v, _, _ in rr if v), gaps=gaps,
                        nf=len(fs), lat=(ts[fs[0]] - ts[a]) if fs else None))
    print("")
    print("=== ЭПИЗОДЫ КЛЁВА (граница: покой >= %.0f мс) ===" % tr.rearm_ms)
    print("  №  начало,с  длит,с  нырков  fire  задержка  зазоры покоя внутри, мс")
    inner = []
    for e in eps:
        inner.extend(e["gaps"])
        print("  %-2d %8.2f %7.2f %7d %5d %8s  %s"
              % (e["k"], ts[e["a"]] / 1000.0, (ts[e["b"]] - ts[e["a"]]) / 1000.0,
                 e["dives"], e["nf"],
                 ("%.0fмс" % e["lat"]) if e["lat"] is not None else "—",
                 " ".join("%.0f" % g for g in e["gaps"]) if e["gaps"] else "нет"))
    lats = [e["lat"] for e in eps if e["lat"] is not None]
    print("")
    print("ИТОГО: эпизодов %d · fire %d · взвод %.0f мс" % (len(eps), tr.fires, tr.rearm_ms))
    if lats:
        print("ЗАДЕРЖКА подсечки: медиана %.0f мс, худшая %.0f мс (эталон 176/179, окно %.0f мс)"
              % (float(np.median(lats)), max(lats), WINDOW_MS))
    if inner:
        mx = max(inner)
        print("зазоры ВНУТРИ клёва: %d шт, медиана %.0f, максимум %.0f мс, запас %.1f×"
              % (len(inner), float(np.median(inner)), mx, tr.rearm_ms / mx))
        if tr.rearm_ms < 3.0 * mx:
            print("ВНИМАНИЕ: запас меньше 3× — пришли вывод Квену")
    if len(eps) > 1:
        pauses = [ts[eps[i + 1]["a"]] - ts[eps[i]["b"]] for i in range(len(eps) - 1)]
        print("паузы МЕЖДУ клёвами: мин %.0f, медиана %.0f, макс %.0f мс"
              % (min(pauses), float(np.median(pauses)), max(pauses)))
    print("")
    bad = [e for e in eps if e["nf"] > 1]
    if bad:
        for e in bad:
            print("ПЛОХО: эпизод %d — fire %d раз" % (e["k"], e["nf"]))
    elif tr.fires > len(eps):
        print("ПЛОХО: fire больше, чем эпизодов")
    else:
        print("ХОРОШО: не больше одного fire на эпизод клёва")
    if len(eps) < 3:
        print("МАЛО ДАННЫХ: эпизодов %d — нужно 3-4 клёва за одну сессию" % len(eps))
    print("сверь число эпизодов с тем, сколько клёвов ты видел глазами")


if __name__ == "__main__":
    main()
