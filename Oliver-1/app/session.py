"""OLIVER-SESSION v1: покадровый дамп живой сессии → logs/sessions/*.jsonl.
Копим в памяти (deque, O(1)), пишем один раз при остановке — не в горячем пути.
Нужно, чтобы живые данные можно было реплеить, а не только верить журналу.
"""
import json
import os
import time
from collections import deque

from app import config

MAX_ROWS = 60000


class Session:
    def __init__(self):
        self.rows = deque(maxlen=MAX_ROWS)
        self.dir = os.path.join(config.ROOT, "logs", "sessions")

    def reset(self):
        self.rows.clear()

    def add(self, t_ms, st, r):
        row = {"t_ms": round(float(t_ms), 1), "st": st}
        if r is not None:
            row.update(n=int(r["n"]), total=int(r["total"]), blob=int(r["blob"]),
                       by=int(r["by"]), bite=bool(r["bite"]))
        self.rows.append(row)

    def save(self):
        if not self.rows:
            return None
        os.makedirs(self.dir, exist_ok=True)
        path = os.path.join(self.dir, time.strftime("s_%Y%m%d_%H%M%S.jsonl"))
        with open(path, "w", encoding="utf-8") as fh:
            for row in self.rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return path
