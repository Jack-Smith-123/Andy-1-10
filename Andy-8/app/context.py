from collections import deque

from app import config
from app.marks import Marks


class Context:
    def __init__(self, cfg, bus):
        self.cfg = cfg
        self.bus = bus
        self.running = False
        self.frame = None
        self.result = None
        self.region = None
        self.frame_ms = 0.0
        self.grab_ms = 0.0
        self.analyze_ms = 0.0
        self.fps_real = 0.0
        self.frames = 0
        self.hist = deque(maxlen=64)
        self.marks = Marks()

    def log(self, module, msg, level="info"):
        self.bus.log(module, msg, level)

    def save(self):
        try:
            config.save(self.cfg)
        except Exception as e:
            self.log("app", "конфиг не сохранён: %s" % e, "err")
