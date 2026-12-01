"""OLIVER-VERIFY-SCAN v2: замер признака мини-игры ОФЛАЙН.
Позитивы group3/mini, негативы group1 (покой+клёв).
v2: вердикт НЕ по «90% кадров» (это было тупое правило: mini-набор содержит
моменты без полосы). Гейт годен, если: ложных на негативах 0, полосы
находятся, и ВСЕ пропущенные кадры — без зелёного вообще (не промах).
В конфиг НЕ пишет: отчёт logs/verify_gate.json.
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
from app import config
from data.sets import load_sets
from act import verify

CAND = dict(min_row=40, min_h=4, min_w=60)
SOFT = dict(min_row=10, min_h=2, min_w=10)


def scan(sets):
    out = {}
    for name, (cls, folder, fs) in sets.items():
        rows = []
        for f in fs:
            with Image.open(os.path.join(folder, f)) as im:
                a = np.asarray(im.convert("RGB"))
            rows.append((verify.band(a, **SOFT), verify.band(a, **CAND)))
        out[name] = (cls, rows)
    return out


def report(title, data):
    print("=== %s ===" % title)
    print("  %-22s %-8s %5s %9s %10s %10s %9s"
          % ("набор", "класс", "кадр", "найдено", "h мед/мин", "w мед/мин", "rows_max"))
    for name, (cls, rows) in data.items():
        hs = [s["h"] for s, _ in rows if s["found"]]
        ws = [s["w"] for s, _ in rows if s["found"]]
        rm = max(s["rows_max"] for s, _ in rows)
        hit = sum(1 for _, t in rows if t["found"])
        print("  %-22s %-8s %5d %4d/%-4d %10s %10s %9d"
              % (name, cls, len(rows), hit, len(rows),
                 ("%d/%d" % (int(np.median(hs)), min(hs))) if hs else "-",
                 ("%d/%d" % (int(np.median(ws)), min(ws))) if ws else "-", rm))
    print("")


def main():
    cfg = config.load()
    root = cfg["paths"]["andy_shots"]
    mini = load_sets(os.path.join(root, "group3"), classes=("mini",))
    neg = load_sets(os.path.join(root, "group1"))
    if not mini or not neg:
        print("нет наборов: mini=%d group1=%d" % (len(mini), len(neg)))
        raise SystemExit(1)
    print("порог-кандидат: %s" % CAND)
    print("")
    dm, dn = scan(mini), scan(neg)
    report("МИНИ-ИГРА (позитивы)", dm)
    report("НЕГАТИВЫ: покой + клёв group1", dn)
    npos = sum(len(r) for _, r in dm.values())
    hit = sum(1 for _, rows in dm.values() for _, t in rows if t["found"])
    miss = [s["rows_max"] for _, rows in dm.values() for s, t in rows if not t["found"]]
    bare = sum(1 for x in miss if x < 10)
    nfalse = sum(1 for _, rows in dn.values() for _, t in rows if t["found"])
    neg_rm = max(s["rows_max"] for _, rows in dn.values() for s, _ in rows)
    ws = [s["w"] for _, rows in dm.values() for s, _ in rows if s["found"]]
    hs = [s["h"] for _, rows in dm.values() for s, _ in rows if s["found"]]
    passed = (nfalse == 0 and hit >= 50 and bare == len(miss))
    print("ИТОГ: полос найдено %d/%d (%.0f%%)" % (hit, npos, 100.0 * hit / npos))
    print("  ложных на негативах: %d (максимум зелёного в строке: %d)" % (nfalse, neg_rm))
    print("  пропущено кадров: %d, из них БЕЗ зелёного вообще: %d" % (len(miss), bare))
    if ws:
        print("  размер найденной полосы: w мин %d, h мин %d (порог w>=60, h>=4)"
              % (min(ws), min(hs)))
    rep = dict(candidate=CAND, mini_hit=hit, mini_total=npos,
               coverage=round(hit / float(npos), 3) if npos else 0.0,
               neg_false=nfalse, neg_rows_max=neg_rm,
               missed=len(miss), missed_bare=bare,
               mini_w_min=min(ws) if ws else None,
               mini_h_min=min(hs) if hs else None, passed=passed)
    with open(os.path.join(config.ROOT, "logs", "verify_gate.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=2)
    print("отчёт: logs/verify_gate.json")
    if passed:
        print("ГЕЙТ ПРОЙДЕН: ложных ноль, промахов ноль — признак мини-игры годен")
    else:
        print("ГЕЙТ НЕ ПРОЙДЕН: act/ остаётся сухим, разбираем по цифрам выше")


if __name__ == "__main__":
    main()
