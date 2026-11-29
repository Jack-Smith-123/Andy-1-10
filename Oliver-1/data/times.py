"""OLIVER-TIMES v1: покадровые времена набора (секунды).
Формат совместим с Andy marks.txt/meta.txt (как в tools/trigger.py).
Приоритет: marks.txt реальные > meta среднее > заглушка 12 fps.
Один модуль для реплея и будущего GUI.
"""
import os
import re


def read(folder, n):
    p = os.path.join(folder, "marks.txt")
    if os.path.exists(p):
        rows, on = [], False
        for ln in open(p, encoding="utf-8"):
            if ln.startswith("КАДРЫ:"):
                on = True
                continue
            if not on:
                continue
            t = ln.split()
            if len(t) >= 4:
                try:
                    rows.append(float(t[1]))
                except ValueError:
                    pass
        if len(rows) >= n:
            return rows[:n], "marks.txt"
    p = os.path.join(folder, "meta.txt")
    if os.path.exists(p):
        m = re.search(r"длительность=([\d.]+)", open(p, encoding="utf-8").read())
        if m:
            d = float(m.group(1)) / max(1, n - 1)
            return [i * d for i in range(n)], "meta среднее"
    return [i / 12.0 for i in range(n)], "нет времени"
