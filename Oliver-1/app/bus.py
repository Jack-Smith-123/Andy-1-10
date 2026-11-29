"""OLIVER-BUS v1: очередь журнала. Потоки пишут, Tk читает через drain()."""
import queue
import time


class Bus:
    def __init__(self):
        self.q = queue.Queue()

    def log(self, module, msg, level="info"):
        self.q.put((time.strftime("%H:%M:%S"), module, str(msg), level))

    def drain(self):
        out = []
        while True:
            try:
                out.append(self.q.get_nowait())
            except queue.Empty:
                break
        return out
