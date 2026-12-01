"""OLIVER-MINI-EP-GLITCH-TEST v1 — персистентная глюк-зона не ломает done/gap."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mini_ep_test import game, gone, run

def glitch(t0, n):
    g = dict(zone=(736.0, 1112.0), zw=376.0, marker=None, prog=0.423, inside=False)
    return [(t0 + i * 90, g) for i in range(n)]

def main():
    print("=== ГЛЮК-ЗОНА: синтетика ===")
    it = game(0) + glitch(1890, 180) + game(18090) + glitch(19980, 300)
    e, rows = run(it)
    s = e.stats()
    assert s["episodes"] == 2 and s["catch"] == 2 and s["timeout"] == 0, s
    print("  рыба+глюк+рыба: 2 эпизода, catch 2, timeout 0 — OK")
    it = game(0) + glitch(1890, 60) + game(7290) + gone(9180)
    e, rows = run(it)
    s = e.stats()
    assert s["episodes"] == 2 and s["catch"] == 2, s
    print("  глюк между рыбами не блокирует перезапуск — OK")
    print("ВСЁ ЗЕЛЁНОЕ: глюк-зона")

if __name__ == "__main__":
    main()
