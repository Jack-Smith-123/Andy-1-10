"""OLIVER-MINI-EP-TEST v1 — синтетика, без игры/X11/кадров.
Проверяем: два эпизода подряд, блип не перезапускает, одиночный глюк-кадр не
перезапускает, timeout -> новый эпизод, release на done/lost/timeout.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_ep_test.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from brain.mini_ep import MiniEp


def mk(prog, x=50.0):
    return dict(zone=(0.0, 100.0), zw=100.0,
                marker=dict(x=x, y=10.0, n=40, w=8),
                inside=True, off=(x - 50.0) / 50.0, prog=prog)


def game(t0, n=21, p0=0.10, step=0.0425):
    return [(t0 + i * 90, mk(min(0.95, p0 + step * i))) for i in range(n)]


def gone(t0, n=10):
    return [(t0 + i * 90, None) for i in range(n)]


def run(items, p=None):
    e = MiniEp(p or {})
    rows = []
    for t, m in items:
        st = e.feed(t, m)
        rows.append((t, st, e.cmd, e.ep))
    return e, rows


def main():
    print("=== ЭПИЗОДЫ: синтетика ===")
    it = game(0) + gone(1890) + game(2790) + gone(4680)
    e, rows = run(it)
    s = e.stats()
    assert s["episodes"] == 2, s
    assert s["catch"] == 2, s
    print("  две игры подряд: эпизодов 2, catch 2 — OK")

    it = game(0, n=10) + [(900, None), (990, None)] + game(1080, n=5, p0=0.5)
    e, rows = run(it)
    assert e.ep == 1 and not e.ctrl._done, e.stats()
    print("  блип 180 мс посреди игры: не перезапуск — OK")

    it = game(0) + gone(1890) + [(2790, mk(0.2)), (2880, None), (2970, None)]
    e, rows = run(it)
    assert e.ep == 1, e.stats()
    print("  одиночный кадр зоны после done: не перезапуск — OK")

    it = [(i * 90, mk(0.30)) for i in range(40)] + gone(3600) + game(4500, n=5)
    e, rows = run(it, dict(max_ms=2000))
    s = e.stats()
    assert s["timeout"] >= 1 and e.ep == 2, s
    print("  timeout -> новая игра: эпизод 2 — OK")

    it = game(0) + gone(1890) + game(2790) + gone(4680)
    e, rows = run(it)
    assert all(c == "release" for _, st, c, _ in rows
               if st in ("done", "timeout", "lost"))
    print("  безопасность: release на done/timeout/lost — OK")
    print("ВСЁ ЗЕЛЁНОЕ: эпизоды")


if __name__ == "__main__":
    main()
