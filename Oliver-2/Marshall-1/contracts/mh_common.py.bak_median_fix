"""MH-COMMON v2 — утилиты харнесса (с медианой и проверкой ключей)."""
import time, statistics, os, json
from contextlib import contextmanager

MH_COMMON_V2 = "MH-COMMON v2"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS = os.path.join(ROOT, "reports")

@contextmanager
def ms():
    t0 = time.perf_counter()
    out = {"ms": 0.0}
    try: yield out
    finally: out["ms"] = round((time.perf_counter() - t0) * 1000.0, 3)

def median_ms(fn, n=7, warmup=2):
    """Гоняет fn() n раз, отбрасывает warmup, возвращает медиану/мин/макс."""
    times = []
    for _ in range(n):
        with ms() as m: fn()
        times.append(m["ms"])
    valid = sorted(times)[warmup:]
    if not valid: return {"med": 0, "min": 0, "max": 0, "raw": times}
    return {
        "med": round(statistics.median(valid), 3),
        "min": round(min(valid), 3),
        "max": round(max(valid), 3),
        "raw": [round(t, 3) for t in times]
    }

def check_keys(actual, base, conditional=()):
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
