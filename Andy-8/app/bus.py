import time
from collections import deque


class Bus:
    """Лог по модулям + очередь событий. Про Tk ничего не знает."""

    def __init__(self, maxlen=6000):
        self.history = deque(maxlen=maxlen)
        self.pending = deque(maxlen=maxlen)
        self.signals = deque(maxlen=512)
        self.modules = ["app"]
        self.seq = 0

    def log(self, module, msg, level="info"):
        self.seq += 1
        rec = {"i": self.seq, "t": time.time(), "m": module, "l": level, "s": str(msg)}
        self.history.append(rec)
        self.pending.append(rec)
        if module not in self.modules:
            self.modules.append(module)

    def drain(self):
        out = list(self.pending)
        self.pending.clear()
        return out

    def emit(self, name, **data):
        self.signals.append({"t": time.time(), "name": name, "data": data})

    def pop_signals(self):
        out = list(self.signals)
        self.signals.clear()
        return out
