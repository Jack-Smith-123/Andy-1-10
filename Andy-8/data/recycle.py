"""Корзина: набор переезжает в recycle/<класс>/<имя>, оттуда его можно вернуть или стереть."""
import os
import shutil
import time
from data.helpers import RECYCLE, ROOT, SHOTS, next_try

SAFE = {os.path.abspath(p) for p in (ROOT, SHOTS, RECYCLE)}


def _unique(base):
    if not os.path.exists(base):
        return base
    for i in range(2, 1000):
        p = "%s_%d" % (base, i)
        if not os.path.exists(p):
            return p
    return "%s_%d" % (base, int(time.time()))


def _cls(g):
    return g["cls"] if g["cls"] in ("idle", "bite") else "unknown"


def to_recycle(groups):
    moved, errs = 0, []
    for g in groups:
        folder = g["key"][0]
        if os.path.abspath(folder) in SAFE:
            errs.append("%s: это служебная папка, пропуск" % g["name"])
            continue
        dest = _unique(os.path.join(RECYCLE, _cls(g), os.path.basename(folder)))
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.move(folder, dest)
            with open(os.path.join(dest, "origin.txt"), "w", encoding="utf-8") as fh:
                fh.write("откуда=%s\nкогда=%s\n"
                         % (folder, time.strftime("%Y-%m-%d %H:%M:%S")))
            moved += 1
        except Exception as e:
            errs.append("%s: %s" % (g["name"], e))
    return moved, errs


def restore(groups):
    moved, errs = 0, []
    for g in groups:
        folder = g["key"][0]
        try:
            dest = next_try(_cls(g) if _cls(g) != "unknown" else "idle")
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.move(folder, dest)
            moved += 1
        except Exception as e:
            errs.append("%s: %s" % (g["name"], e))
    return moved, errs


def purge(groups):
    """Стирает навсегда: только известные файлы набора и пустую папку. Без rmtree."""
    n, errs = 0, []
    for g in groups:
        folder = g["key"][0]
        if os.path.abspath(folder) in SAFE:
            errs.append("%s: это служебная папка, пропуск" % g["name"])
            continue
        try:
            for f in list(g["files"]) + [os.path.join(folder, x) for x in
                                         ("meta.txt", "verdicts.txt", "origin.txt")]:
                if os.path.isfile(f):
                    os.remove(f)
            if os.path.isdir(folder) and not os.listdir(folder):
                os.rmdir(folder)
            n += 1
        except Exception as e:
            errs.append("%s: %s" % (g["name"], e))
    return n, errs
