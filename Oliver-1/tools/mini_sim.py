"""OLIVER-MINI-SIM v2: физика-сим + юнит-тесты done-детекта v2. Без игры/X11/кадров.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_sim.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from brain.mini_ctrl import MiniCtrl

FPS = 12.0
W = 520.0
HALF = 55.0
VMAX = 260.0
TAU = 0.06
P_IN = 0.08
P_OUT = 0.12

def episode(seed, hold_dir, ctrl_p=None, lost_p=0.03, jump_every=2.5):
    rng = random.Random(seed)
    dt = 1.0 / FPS
    x = W / 2.0; v = 0.0; zc = W / 2.0; prog = 0.0
    ctrl = MiniCtrl(dict(ctrl_p or {}, hold_dir=hold_dir))
    t = 0.0; next_jump = jump_every; rows = []
    while t < 60.0:
        zc += rng.uniform(-30, 30) * dt
        if t >= next_jump:
            zc = rng.uniform(HALF + 20, W - HALF - 20)
            next_jump = t + jump_every + rng.uniform(-0.5, 1.0)
        zc = max(HALF, min(W - HALF, zc))
        x0, x1 = zc - HALF, zc + HALF
        inside = x0 <= x <= x1
        off = (x - zc) / HALF
        m = dict(zone=(x0, x1), zw=2 * HALF,
                 marker=dict(x=x, y=10.0, n=40, w=8),
                 inside=inside, off=off, prog=prog)
        if rng.random() < lost_p:
            m = None
        st = ctrl.feed(t * 1000.0, m)
        rows.append((t, st, ctrl.cmd))
        if st == "done":
            break
        target = VMAX * (hold_dir if ctrl.cmd == "hold" else -hold_dir)
        v += (target - v) * min(1.0, dt / TAU)
        x += v * dt
        if x < 0: x, v = 0.0, 0.0
        if x > W: x, v = W, 0.0
        prog = max(0.0, min(1.0, prog + (P_IN if inside else -P_OUT) * dt))
        t += dt
    return ctrl, rows

def mk(prog, x=50.0, zone=(0.0, 100.0), inside=True):
    return dict(zone=zone, zw=zone[1] - zone[0],
                marker=dict(x=x, y=10.0, n=40, w=8), inside=inside,
                off=(x - (zone[0] + zone[1]) / 2) / ((zone[1] - zone[0]) / 2), prog=prog)

def run(items):
    c = MiniCtrl({}); last = None
    for t, m in items:
        last = c.feed(t, m)
    return c, last

def endings():
    print("=== DONE-ДЕТЕКТ v2: юнит-тесты ===")
    it = [(i * 90, mk(0.1 + 0.0425 * i)) for i in range(21)]
    t = 21 * 90
    it += [(t + i * 90, None) for i in range(10)]
    c, _ = run(it)
    assert c.st == "done" and c.result == "catch"
    print("  catch (prog->.95, зона пропала): done/catch OK")
    it = [(i * 90, mk(0.3)) for i in range(10)]
    t = 10 * 90
    it += [(t + i * 90, None) for i in range(10)]
    c, _ = run(it)
    assert c.st == "done" and c.result == "fail"
    print("  fail (prog низкий, зона пропала): done/fail OK")
    it = [(i * 90, mk(0.5)) for i in range(5)]
    it += [(450, None), (540, None)]
    it += [(630 + i * 90, mk(0.55)) for i in range(5)]
    c, last = run(it)
    assert not c._done and last == "play"
    print("  blip (потеря 180мс посреди игры): не done OK")
    it = [(i * 90, None) for i in range(10)]
    it += [(900 + i * 90, mk(0.2)) for i in range(5)]
    c, last = run(it)
    assert not c._done and last == "play"
    print("  start-lost (потеря до игры): не done OK")
    it = [(0, mk(0.95))] + [(90 + i * 90, mk(0.16 + 0.01 * i)) for i in range(20)]
    c, last = run(it)
    assert not c._done and last == "play"
    print("  glitch (первый кадр prog .95, зона жива): не done OK")
    c, _ = run([(0, mk(0.9))] + [(90 + i * 90, None) for i in range(8)])
    assert c.cmd == "release"
    print("  safety (release на done): OK")

def main():
    print("=== МИНИ-СИМ: физика [ГИП], проверка логики автомата ===")
    print("  seed  dir  итог     длит,с  в зоне  press  release  off_max")
    bad = 0
    for hold_dir in (1, -1):
        for seed in (1, 2, 3, 4):
            ctrl, rows = episode(seed, hold_dir)
            s = ctrl.stats()
            ok = (s["done"] and not s["timeout"]
                  and s["inzone"] >= 0.65 and s["presses"] <= 60)
            lost_ok = all(cmd == "release" for _, st, cmd in rows
                          if st in ("lost", "done", "timeout"))
            ok = ok and lost_ok
            bad += 0 if ok else 1
            print("  %4d  %+d  %-8s %6.1f  %6.2f  %5d  %7d  %7.2f  %s"
                  % (seed, hold_dir, "DONE" if s["done"] else "FAIL",
                     rows[-1][0], s["inzone"], s["presses"], s["releases"],
                     s["off_max"], "OK" if ok else "ОШИБКА"))
    assert bad == 0, "контроллер не справился: %d прогонов" % bad
    print("ТЕСТ МИНИ-КОНТРОЛЛЕРА ПРОЙДЕН: 8 прогонов, оба hold_dir, lost безопасен")
    endings()
    print("ВСЁ ЗЕЛЁНОЕ: физика + done-детект v2")

if __name__ == "__main__":
    main()
