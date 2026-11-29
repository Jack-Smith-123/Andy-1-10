"""Группы наборов: папки внутри shots/ и перенос наборов между ними."""
import os
import shutil
from data.helpers import SHOTS, klass, next_try

GROUPS = ("group1", "group2", "group3")
TITLE = {"group1": "Группа 1", "group2": "Группа 2", "group3": "Группа 3"}


def ensure():
    for g in GROUPS:
        os.makedirs(os.path.join(SHOTS, g), exist_ok=True)


def root_of(group):
    return os.path.join(SHOTS, group) if group in GROUPS else SHOTS


def group_of(path):
    rel = os.path.relpath(str(path), SHOTS)
    if rel.startswith(".."):
        return None
    head = rel.split(os.sep)[0]
    return head if head in GROUPS else None


def move(groups, group):
    ensure()
    n, errs = 0, []
    for g in groups:
        src = g["key"][0]
        cls = g["cls"] if g["cls"] in ("idle", "bite") else klass(src)
        if cls == "?":
            errs.append("без класса, не перенесён: %s" % src)
            continue
        dst = next_try(cls, root_of(group))
        try:
            shutil.move(src, dst)
            n += 1
        except Exception as e:
            errs.append("%s: %s" % (src, e))
    return n, errs
