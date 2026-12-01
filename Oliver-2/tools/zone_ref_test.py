"""OLIVER-ZONE-REF-TEST v1 — синтетика, без игры/X11/кадров.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/zone_ref_test.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from brain.zone_ref import ZoneRef

def main():
    print("=== ЭТАЛОН ЗОНЫ: синтетика ===")
    z = ZoneRef()
    z.feed(0, (694, 848))
    for i in range(1, 6):
        assert z.feed(i * 95, (704, 848)) == (694, 848)
    assert z.fixes == 5 and z.expands == 0
    print("  окклюзия слева: эталон держится, fixes=5 — OK")

    z = ZoneRef()
    seq = [(700, 848), (694, 848), (702, 848), (694, 848)]
    for i, zn in enumerate(seq):
        z.feed(i * 95, zn)
    assert z.ref == (694, 848) and z.expands == 1, z.ref
    print("  первый кадр закрыт + чередование: расширение подтверждено — OK")

    z = ZoneRef()
    z.feed(0, (694, 848))
    z.feed(95, (680, 848))
    for i in range(2, 8):
        z.feed(i * 95, (694, 848))
    assert z.ref == (694, 848) and z.expands == 0
    print("  одиночный глюк-кадр шире: эталон не заражён — OK")

    z = ZoneRef()
    z.feed(0, (694, 848))
    for i in range(1, 22):
        z.feed(i * 100, (760, 914))
    assert z.ref == (760, 914) and z.relocks == 1, (z.ref, z.relocks)
    print("  зона реально переехала: relock через 1.5 с — OK")

    z = ZoneRef()
    z.feed(0, (694, 848))
    assert z.feed(100, None) == (694, 848)
    assert z.feed(200, (0, 1280)) == (694, 848)
    z.reset()
    assert z.ref is None and z.fixes == 0
    print("  блип/бредовая ширина/reset — OK")
    print("ВСЁ ЗЕЛЁНОЕ: эталон зоны")

if __name__ == "__main__":
    main()
