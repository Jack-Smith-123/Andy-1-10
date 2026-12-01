"""OLIVER-MINI-LIVE v1: живой СУХОЙ прогон мини-контроллера против реальной игры.
Захват всего монитора (mini.read v3 находит полосу где угодно), mini.read -> MiniCtrl ->
MiniMouse (по умолчанию DRY). Человек играет сам; бот только логирует hold/release.
Ctrl+C или --secs N -> release_all и выход. Реальные клики ТОЛЬКО с --wet.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_live.py [--secs 60] [--wet]
"""
import os
import sys
import time
import signal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from vision import mini, legacy
from vision.capture import Capture
from brain.mini_ctrl import MiniCtrl
from act.mini_mouse import MiniMouse


def main():
    secs = 60.0
    wet = False
    argv = sys.argv[1:]
    for i, a in enumerate(argv):
        if a.startswith("--secs"):
            secs = float(a.split("=", 1)[1]) if "=" in a else float(argv[i + 1])
        if a == "--wet":
            wet = True
    cfg = config.load()
    p = legacy.params(cfg.get("detector", {}))
    mp = dict(cfg.get("mini", {}))
    if wet:
        mp["dry_run"] = False
    ctrl = MiniCtrl(mp)
    mm = MiniMouse(cfg, dry=mp.get("dry_run", True))
    cap = Capture()
    mon = cap.open()
    reg = dict(mon)
    print("мини-живой: %dx%d · %s · %.0f с · человек играет, бот %s"
          % (mon["width"], mon["height"], "DRY" if mm.dry else "WET", secs,
             "логирует" if mm.dry else "КЛИКАЕТ"))
    t0 = time.monotonic()
    frames = 0
    stop = [False]

    def onsig(*_):
        stop[0] = True
    signal.signal(signal.SIGINT, onsig)
    try:
        while not stop[0] and (time.monotonic() - t0) < secs:
            w0 = time.perf_counter()
            im = cap.grab(reg)
            m = mini.read(im, p)
            t = (time.monotonic() - t0) * 1000.0
            st = ctrl.feed(t, m)
            if ctrl.cmd == "hold":
                mm.hold()
            else:
                mm.release()
            frames += 1
            if frames % 12 == 0:
                mk = m["marker"]["x"] if m and m.get("marker") else None
                print("  %5.1fs st=%-7s cmd=%-7s marker=%s prog=%s"
                      % (t / 1000.0, st, ctrl.cmd,
                         ("%.0f" % mk) if mk is not None else "-",
                         m.get("prog") if m else "-"))
            period = 1.0 / 12.0
            time.sleep(max(0.001, period - (time.perf_counter() - w0)))
    finally:
        mm.close()
        try:
            cap.sct.close()
        except Exception:
            pass
    s = ctrl.stats()
    print("итог: кадров %d · states %s · press %d release %d · done=%s result=%s"
          % (frames, s["states"], s["presses"], s["releases"], s["done"], s.get("result")))
    print("кнопка отпущена, выход")


if __name__ == "__main__":
    main()
