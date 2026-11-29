"""OLIVER-SESSION-REPORT v1: разбор живого дампа logs/sessions/*.jsonl.
Тот же Trigger, что вживую → эпизоды клёва, fire на эпизод, джиттер кадров.
Запуск: python tools/session.py [файл]   (без аргумента — самый свежий)
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np

from app import config
from brain.trigger import Trigger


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
    print("интервал кадров: медиана %.0f мс (%.1f fps)  q25 %.0f  q75 %.0f  мин %.0f  макс %.0f"
          % (float(np.median(dt)), 1000.0 / float(np.median(dt)),
             float(np.percentile(dt, 25)), float(np.percentile(dt, 75)),
             float(dt.min()), float(dt.max())))
    cfg = config.load()
    tr = Trigger(cfg["trigger"])
    flags = []
    for r in rows:
        rr = None if r["st"] == "lost" else r
        flags.append(tr.feed(r["t_ms"], rr) == "bite")
    print("состояния: %s" % dict(tr.counts))
    rr = runs_of(flags)
    br = [x for x in rr if x[0]]
    gaps = []
    if br:
        first, last = br[0][1], br[-1][2]
        gaps = [ts[b] - ts[a] for v, a, b in rr if not v and a > first and b < last]
    print("")
    print("ЭПИЗОДОВ КЛЁВА %d · FIRE %d · взвод %.0f мс"
          % (tr.episodes, tr.fires, tr.rearm_ms))
    if gaps:
        print("зазоры покоя внутри series: медиана %.0f мс, максимум %.0f мс"
              % (float(np.median(gaps)), max(gaps)))
    print("")
    print("=== СОБЫТИЯ ===")
    for t, name in tr.events:
        print("  %8.0f мс  %s" % (t, "КЛЁВ → подсечка" if name == "fire" else "взвод"))
    print("")
    if tr.episodes and tr.fires > tr.episodes:
        print("ПЛОХО: fire больше, чем эпизодов — повторные срабатывания остались")
    else:
        print("ХОРОШО: не больше одного fire на эпизод клёва")


if __name__ == "__main__":
    main()
