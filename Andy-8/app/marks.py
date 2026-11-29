"""Акценты: интервалы, когда зажата F3. Про Tk ничего не знает."""
import time


class Marks:
    def __init__(self):
        self.active = False
        self.t0 = None
        self.intervals = []

    def press(self, t=None):
        if self.active:
            return False
        self.active = True
        self.t0 = time.monotonic() if t is None else float(t)
        return True

    def release(self, t=None):
        if not self.active:
            return False
        now = time.monotonic() if t is None else float(t)
        self.intervals.append((self.t0, max(self.t0, now)))
        self.active = False
        self.t0 = None
        return True

    def marked_at(self, t):
        if self.active and self.t0 is not None and t >= self.t0:
            return True
        return any(a <= t <= b for a, b in self.intervals)

    def spans(self, base, end):
        """Интервалы, обрезанные по окну записи, в секундах от base."""
        items = list(self.intervals)
        if self.active and self.t0 is not None:
            items.append((self.t0, end))
        out = []
        for a, b in items:
            a2, b2 = max(a, base), min(b, end)
            if b2 > a2:
                out.append((round(a2 - base, 3), round(b2 - base, 3)))
        return sorted(out)
