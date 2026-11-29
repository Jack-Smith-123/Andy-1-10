import os
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "shots")
RECYCLE = os.path.join(ROOT, "recycle")
SOUNDS = os.path.join(ROOT, "sounds")


def klass(p):
    s = p.lower()
    return "bite" if "bite" in s else ("idle" if "idle" in s else "?")


def gkey(p):
    return (os.path.dirname(p), klass(p))


def dives(h):
    return sum(1 for i in range(1, len(h)) if h[i] and not h[i - 1])


def ftime(ts, fmt="%d.%m %H:%M"):
    return time.strftime(fmt, time.localtime(ts)) if ts else "—"


def born_of(files, folder):
    ts = []
    for f in files:
        try:
            ts.append(os.stat(f).st_mtime)
        except OSError:
            pass
    try:
        ts.append(os.stat(folder).st_mtime)
    except OSError:
        pass
    return min(ts) if ts else 0


def next_try(cls, root=SHOTS):
    d = os.path.join(root, cls)
    os.makedirs(d, exist_ok=True)
    ns = [int(f[3:]) for f in os.listdir(d) if f.startswith("try") and f[3:].isdigit()]
    return os.path.join(d, "try%02d" % (max(ns) + 1 if ns else 1))


def base_flag(r):
    if r is None:
        return "нет красного"
    if r.get("clip"):
        return "окно у края"
    if r["n"] < 15:
        return "мало красного"
    return ""


def frame_flag(r, cls, base):
    if base:
        return base
    if r is None:
        return "нет красного"
    if cls == "idle" and r["bite"]:
        return "ЛОЖНОЕ"
    if cls == "bite" and not r["bite"]:
        return "всплытие"
    return ""


def is_problem(r, cls, base):
    if base or r is None:
        return True
    return cls == "idle" and r["bite"]


def runs(h):
    out, run = [], 0
    for v in h:
        if v:
            run += 1
        elif run:
            out.append(run)
            run = 0
    if run:
        out.append(run)
    return out


def maxrun(h):
    r = runs(h)
    return max(r) if r else 0


def is_bite(h, divthr=2, runthr=12):
    return dives(h) >= int(divthr) or maxrun(h) >= int(runthr)
