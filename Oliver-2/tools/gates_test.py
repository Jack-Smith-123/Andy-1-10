"""OLIVER-GATES-TEST v2: офлайн-тест ворот на выдуманных состояниях.
Ни X11, ни игры: чистая функция gates.check.
Запуск: ./venv/bin/python tools/gates_test.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from act import gates

def main():
    cfg = config.load()
    cfg.setdefault("act", {})["mouse_idle_ms"] = 400
    cfg["act"]["limit"] = 3
    base = dict(permit="act", focus="albion online client", mon=[1280, 800],
                mon_was=[1280, 800], mouse_idle_ms=900.0, anchor_age_ms=80.0,
                lost=False, clip=False, overlap=False, strikes=0)
    ok, res = gates.check(base, cfg)
    assert ok, "базовое состояние должно проходить: %s" % res
    print("базовое состояние: все ворота открыты")
    cases = [
        ("permit", dict(permit="wait")),
        ("focus", dict(focus="xfce4-terminal")),
        ("resolution", dict(mon=[1440, 900])),
        ("mouse_idle", dict(mouse_idle_ms=100.0)),
        ("anchor", dict(anchor_age_ms=900.0)),
        ("anchor", dict(lost=True)),
        ("clip", dict(clip=True)),
        ("overlap", dict(overlap=True)),
        ("limit", dict(strikes=3)),
    ]
    print("  ворота        ожидание   результат")
    bad = 0
    for name, patch in cases:
        s = dict(base)
        s.update(patch)
        ok, res = gates.check(s, cfg)
        failed = [n for n, g, _ in res if not g]
        good = (not ok) and (name in failed)
        bad += 0 if good else 1
        print("  %-12s  закрыто    %s %s" % (name, "OK" if good else "ОШИБКА", failed))
    assert bad == 0, "ворота работают неверно"
    print("ТЕСТ ВОРОТ ПРОЙДЕН: %d случаев, каждый закрывает свои ворота" % len(cases))

if __name__ == "__main__":
    main()
