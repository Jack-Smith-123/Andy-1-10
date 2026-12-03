"""MH-COMMON v1 — общие утилиты харнесса Marshall-1.
Только моя папка: пишу в Marshall-1/reports. Чужие API не угадываю.
"""
import json
import os
import time
from contextlib import contextmanager

MH_COMMON_V1 = "MH-COMMON v1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS = os.path.join(ROOT, "reports")


@contextmanager
def ms():
    """Контекст замера: with ms() as m: ... -> m['ms']."""
    t0 = time.perf_counter()
    out = {"ms": 0.0}
    try:
        yield out
    finally:
        out["ms"] = round((time.perf_counter() - t0) * 1000.0, 3)


def check_keys(actual, base, conditional=()):
    """base должно быть подмножеством actual; conditional допустимы сверх base."""
    keys = set(actual) if isinstance(actual, dict) else set()
    return {
        "is_dict": isinstance(actual, dict),
        "missing_base": sorted(set(base) - keys),
        "unexpected": sorted(keys - set(base) - set(conditional)),
        "conditional_present": sorted(keys & set(conditional)),
        "keys": sorted(keys),
    }


def save_report(name, data):
    os.makedirs(REPORTS, exist_ok=True)
    path = os.path.join(REPORTS, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
    return path
