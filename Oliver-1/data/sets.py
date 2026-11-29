"""ANDY-SETS v1 — общий поиск наборов для CLI-инструментов.

Класс берётся из пути (idle/bite), группы обходятся вглубь:
shots/group1/idle/try01, shots/idle/try01 и т.п.
Папки без класса в пути (mini, water, ...) в выборку НЕ попадают.
"""
import os

CLASSES = ("idle", "bite")
SKIP_DIRS = {"recycle", "sounds", "logs", "venv", "__pycache__"}


def load_sets(root, skip=(), classes=CLASSES, min_frames=6):
    """dict: имя (путь от root) -> (класс, папка, [png по порядку])."""
    out = {}
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames
                             if d not in SKIP_DIRS and not d.startswith("."))
        rel = os.path.relpath(dirpath, root)
        parts = [] if rel == "." else rel.replace(os.sep, "/").split("/")
        cls = next((p for p in reversed(parts) if p in classes), None)
        if cls is None:
            continue
        fs = sorted(f for f in filenames if f.lower().endswith(".png"))
        if len(fs) < min_frames:
            continue
        name = "/".join(parts)
        if any(s and s in name for s in skip):
            continue
        out[name] = (cls, dirpath, fs)
    return dict(sorted(out.items()))
