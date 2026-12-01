"""OLIVER-MINI-LAG-TEST v1 — офлайн: мини-лаг текущий vs A vs B, замкнутая физика.
Физика из mini_sim v2 (константы импортом); контроллер и human-гейт НЕ меняются.
Лаг как в cycle_live: задержка ПЕРЕД сменой hold/release, только |off|<=0.6.
Боевой код не трогает. Запуск: ./venv/bin/python tools/mini_lag_test.py [N]
"""
import os
import random
import statistics as st
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from brain.mini_ctrl import MiniCtrl
from act.human import Human
from tools.mini_sim import FPS, W, HALF, VMAX, TAU, P_IN, P_OUT

GATE = 0.6

def make_lag(variant, hum, rng):
    def f(off):
        base = hum.mini_delay_ms(off)
        if base <= 0:
            return 0.0
        if variant == "B" and rng.random() < 0.15:
            return rng.uniform(200.0, 320.0)
        return base
    return f

def episode(seed, hd, lagf):
    rng = random.Random(seed)
    dt = 1.0 / FPS
    x = W / 2.0; v = 0.0; zc = W / 2.0; prog = 0.0
    ctrl = MiniCtrl({"hold_dir": hd})
    t = 0.0; nj = 2.5; applied = "release"
    inz = 0.0; tot = 0.0; omax = 0.0
    def step(dur, cmd):
        nonlocal x, v, zc, prog, nj, t, inz, tot, omax
        while dur > 1e-9:
            d = min(dt / 4.0, dur); dur -= d
            zc += rng.uniform(-30, 30) * d
            if t >= nj:
                zc = rng.uniform(HALF + 20, W - HALF - 20)
                nj = t + 2.5 + rng.uniform(-0.5, 1.0)
            zc = max(HALF, min(W - HALF, zc))
            tgt = VMAX * (hd if cmd == "hold" else -hd)
            v += (tgt - v) * min(1.0, d / TAU)
            x += v * d
            if x < 0: x, v = 0.0, 0.0
            if x > W: x, v = W, 0.0
            ins = (zc - HALF) <= x <= (zc + HALF)
            prog = max(0.0, min(1.0, prog + (P_IN if ins else -P_OUT) * d))
            inz += d if ins else 0.0; tot += d; t += d
            omax = max(omax, abs((x - zc) / HALF))
    while t < 60.0:
        ins = (zc - HALF) <= x <= (zc + HALF)
        m = dict(zone=(zc - HALF, zc + HALF), zw=2 * HALF,
                 marker=dict(x=x, y=10.0, n=40, w=8),
                 inside=ins, off=(x - zc) / HALF, prog=prog)
        if rng.random() < 0.03:
            m = None
        stt = ctrl.feed(t * 1000.0, m)
        if stt == "done":
            break
        cmd = ctrl.cmd
        if cmd != applied:
            lag = lagf((m or {}).get("off")) / 1000.0
            if lag > 0:
                step(lag, applied)
            applied = cmd
        step(dt, applied)
    s = ctrl.stats()
    return s, getattr(ctrl, "result", None), inz / max(tot, 1e-9), omax, t

def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    n = 2 * N
    print("=== МИНИ-ЛАГ офлайн: %d эпизодов на вариант (seed 1..%d x 2 dir) ===" % (n, N))
    print("физика [ГИП] mini_sim v2; лаг перед сменой кнопки, гейт |off|<=0.6")
    print("  вариант  уловы  timeout  в_зоне.мед  off_max.худ  press.мед  длит.мед")
    res = {}
    for name, lagms in (("текущий", (0.0, 60.0)), ("A", (60.0, 180.0)), ("B", (0.0, 100.0))):
        cat = 0; to = 0; iz = []; om = []; pr = []; du = []
        for seed in range(1, N + 1):
            for hd in (1, -1):
                hum = Human({"mini_lag_ms": lagms, "mini_safe_off": GATE}, seed=seed)
                rng = random.Random(seed * 7919 + 13)
                s, rez, izf, omf, dur = episode(seed, hd, make_lag(name, hum, rng))
                cat += 1 if rez == "catch" else 0
                to += 1 if s.get("timeout") else 0
                iz.append(izf); om.append(omf); pr.append(s.get("presses", 0)); du.append(dur)
        res[name] = (cat, to, iz, om, pr, du)
        print("  %-8s %3d/%-3d %5d   %8.3f   %9.2f   %8.1f   %7.1f"
              % (name, cat, n, to, st.median(iz), max(om), st.median(pr), st.median(du)))
    print("")
    print("ГЕЙТ [КАНДИДАТ]: уловы не хуже базовых более чем на 2 п.п., в_зоне не хуже на 0.05")
    bcat, _, biz, _, _, _ = res["текущий"]
    for name in ("A", "B"):
        cat, _, iz, _, _, _ = res[name]
        ok = cat >= bcat - int(0.02 * n) and st.median(iz) >= st.median(biz) - 0.05
        print("  %s: %s" % (name, "ПРОШЁЛ — кандидат" if ok else "НЕ ПРОШЁЛ — оставляем текущий"))
    print("финальная заморозка — после 600с WET; сим только выбирает кандидата")

if __name__ == "__main__":
    main()
