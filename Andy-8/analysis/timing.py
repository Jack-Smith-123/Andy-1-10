"""Время и ввод из marks.txt: покадровые таймстампы и акцент F3."""
import os
import re

FALSE = ("0", "-", "нет", "false", "", "[ ]", "—")


def truth(s):
    s = str(s).strip().lower()
    if s in FALSE:
        return False
    return True


def runs_of(acc):
    out, s = [], None
    for i, a in enumerate(acc):
        if a and s is None:
            s = i
        elif not a and s is not None:
            out.append((s, i - 1))
            s = None
    if s is not None:
        out.append((s, len(acc) - 1))
    return out


def peek(folder, n=3):
    p = os.path.join(folder, "marks.txt")
    if not os.path.exists(p):
        return ["marks.txt НЕТ"]
    out, on = [], False
    for ln in open(p, encoding="utf-8"):
        if ln.startswith("КАДРЫ:"):
            on = True
        if on:
            out.append(ln.rstrip())
            if len(out) >= n + 1:
                break
    return out or ["в marks.txt нет секции КАДРЫ"]


def read(folder, n):
    p = os.path.join(folder, "marks.txt")
    times, acc = [], []
    if os.path.exists(p):
        on = False
        for ln in open(p, encoding="utf-8"):
            if ln.startswith("КАДРЫ:"):
                on = True
                continue
            if not on:
                continue
            t = ln.split()
            if len(t) < 3:
                continue
            try:
                times.append(float(t[1]))
            except ValueError:
                continue
            acc.append(truth(t[2]))
    if len(times) >= n and n > 1:
        return times[:n], acc[:n], "marks.txt покадрово"
    mp = os.path.join(folder, "meta.txt")
    if os.path.exists(mp):
        m = re.search(r"длительность=([\d.]+)", open(mp, encoding="utf-8").read())
        if m:
            d = float(m.group(1)) / max(1, n - 1)
            return [i * d for i in range(n)], [None] * n, "meta среднее (ТОЧНОСТЬ НИЖЕ)"
    return None, [None] * n, "нет времени"
