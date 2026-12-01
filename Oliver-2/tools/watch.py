"""OLIVER-WATCH v1: живой наблюдатель БЕЗ окна, на том же app/loop.py.
Кликов нет. Запуск: ~/Apps/Andy-8/venv/bin/python tools/watch.py [секунды]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import config
from app.bus import Bus
from app.loop import Loop


def drain(bus):
    for tm, mod, msg, lv in bus.drain():
        print("%s %-7s %s" % (tm, mod, msg))


def main():
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
    cfg = config.load()
    bus = Bus()
    lp = Loop(cfg, bus)
    s = cfg["screen"]
    print("наблюдение %.0f с · ЖДАТЬ (кликов нет) · область %d,%d %dx%d @ %d fps"
          % (secs, s["x"], s["y"], s["w"], s["h"], s["fps"]))
    if not lp.start():
        print("поток уже работает")
        raise SystemExit(1)
    end = time.monotonic() + secs
    rep = 0.0
    while time.monotonic() < end and lp.active:
        drain(bus)
        lp.take()
        if time.monotonic() - rep >= 1.0:
            rep = time.monotonic()
            tr = lp.tr
            print("  %5d кадров %5.1f fps · grab %.1f + анализ %.1f = %.1f мс · серия %s · lost %s"
                  % (lp.frames, lp.fps, lp.grab_ms, lp.analyze_ms, lp.work_ms,
                     tr.run if tr else "-", tr.counts["lost"] if tr else "-"))
        time.sleep(0.05)
    lp.stop()
    drain(bus)
    tr = lp.tr
    print("")
    print("ИТОГ: кадров %d, fps %.1f, состояния %s, подтверждений клёва %d"
          % (lp.frames, lp.fps, dict(tr.counts) if tr else {}, tr.fires if tr else 0))
    if lp.error:
        print("ОШИБКА: " + lp.error)
    config.save(cfg)


if __name__ == "__main__":
    main()
