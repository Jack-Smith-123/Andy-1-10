"""OLIVER-BUS v2: очередь журнала + постоянный файл logs/journal.log.
Раньше журнал жил только в памяти Tk, поэтому logs/last.log был пуст.
Файл пишется с буферизацией по строкам, ротация при 2 МБ. Потоки безопасны.
"""
import os
import queue
import threading
import time
from app import config


class Bus:
    def __init__(self, path=None):
        self.q = queue.Queue()
        self.path = path or os.path.join(config.ROOT, "logs", "journal.log")
        self._fh = None
        self._lock = threading.Lock()
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
        except Exception:
            pass

    def _file(self):
        if self._fh is None:
            try:
                if os.path.exists(self.path) and os.path.getsize(self.path) > 2000000:
                    os.replace(self.path, self.path + ".1")
                self._fh = open(self.path, "a", encoding="utf-8", buffering=1)
            except Exception:
                self._fh = False
        return self._fh or None

    def log(self, module, msg, level="info"):
        tm = time.strftime("%H:%M:%S")
        text = str(msg)
        self.q.put((tm, module, text, level))
        with self._lock:
            fh = self._file()
            if fh:
                try:
                    fh.write("%s %-8s %-5s %s\n" % (tm, module, level, text))
                except Exception:
                    pass

    def drain(self):
        out = []
        while True:
            try:
                out.append(self.q.get_nowait())
            except queue.Empty:
                break
        return out
