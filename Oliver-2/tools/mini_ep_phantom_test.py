"""OLIVER-MINI-EP-PHANTOM-TEST v1 — глюк-зоны на простое не рождают эпизод."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mini_ep_test import game, gone, run

def main():
    print("=== ФАНТОМ: синтетика ===")
    gl = dict(zone=(0.0, 100.0), zw=100.0, marker=None, prog=None)
    it = game(0) + gone(1890)
    it += [(2790 + i * 90, gl if i % 8 < 3 else None) for i in range(30)]
    e, rows = run(it)
    s = e.stats()
    assert e.ep == 1 and s["catch"] == 1 and s["timeout"] == 0, s
    print("  глюк-зоны на простое: фантома нет — OK")
    it += game(5600) + gone(7490)
    e, rows = run(it)
    s = e.stats()
    assert s["episodes"] == 2 and s["catch"] == 2, s
    print("  игра после глюков: эпизод 2 — OK")
    print("ВСЁ ЗЕЛЁНОЕ: фантом")

if __name__ == "__main__":
    main()
