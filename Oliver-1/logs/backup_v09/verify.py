"""OLIVER-VERIFY-SCAN v1: замер признака мини-игры ОФЛАЙН, до первого клика.
Позитивы: group3/mini. Негативы: group1 (покой+клёв). unsorted — справка.
В конфиг НЕ пишет: отчёт logs/verify_gate.json + вывод. Решение — по цифрам.
Запуск: ./venv/bin/python tools/verify.py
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
    unsort = load_sets(os.path.join(root, "group3"), classes=("unsorted",))
    neg = load_sets(os.path.join(root, "group1"))
    if not mini or not neg:
        print("нет наборов: mini=%d group1=%d" % (len(mini), len(neg)))
        raise SystemExit(1)
    print("кандидат порога [ГИП]: %s" % CAND)
    print("")
    dm, du, dn = scan(mini), scan(unsort), scan(neg)
    report("МИНИ-ИГРА (позитивы)", dm)
    report("НЕГАТИВЫ: покой + клёв group1", dn)
    report("UNSORTED (справка, в решении не участвует)", du)
    npos = sum(len(r) for _, r in dm.values())
    hit = sum(1 for _, rows in dm.values() for _, t in rows if t["found"])
    nfalse = sum(1 for _, rows in dn.values() for _, t in rows if t["found"])
    neg_rm = max(s["rows_max"] for _, rows in dn.values() for s, _ in rows)
    pos_ws = [s["w"] for _, rows in dm.values() for s, _ in rows if s["found"]]
    pos_hs = [s["h"] for _, rows in dm.values() for s, _ in rows if s["found"]]
    cov = hit / float(npos) if npos else 0.0
    print("ИТОГ: мини-игра %d/%d (%.0f%%), ложных на негативах %d" % (hit, npos, cov * 100, nfalse))
    if pos_ws:
        print("полоса в мини-игре: w мин %d, h мин %d; негативы rows_max <= %d"
              % (min(pos_ws), min(pos_hs), neg_rm))
    passed = nfalse == 0 and cov >= 0.9
    rep = dict(candidate=CAND, mini_hit=hit, mini_total=npos, coverage=round(cov, 3),
               neg_false=nfalse, neg_rows_max=neg_rm,
               mini_w_min=min(pos_ws) if pos_ws else None,
               mini_h_min=min(pos_hs) if pos_hs else None, passed=passed)
    with open(os.path.join(config.ROOT, "logs", "verify_gate.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=2)
    print("отчёт: logs/verify_gate.json (в конфиг НЕ пишется)")
    if passed:
        print("ГЕЙТ ПРОЙДЕН: полоса видна стабильно, ложных нет — пороги замораживаем следующим шагом")
    else:
        print("ГЕЙТ НЕ ПРОЙДЕН: act/ остаётся сухим, пороги пересмотрим по этим цифрам")

if __name__ == "__main__":
    main()
