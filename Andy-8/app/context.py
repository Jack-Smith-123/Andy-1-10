import time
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
        self.pre = deque(maxlen=24)
        self.marks = Marks()

    def pre_want(self):
        try:
            return max(0, int(self.cfg["record"].get("pre", 24)))
        except Exception:
            return 24

    def push_pre(self, im, r):
        want = self.pre_want()
        if want <= 0:
            if len(self.pre):
                self.pre.clear()
            return
        if self.pre.maxlen != want:
            self.pre = deque(list(self.pre)[-want:], maxlen=want)
        t = time.monotonic()
        try:
            mk = bool(self.marks.marked_at(t))
        except Exception:
            mk = False
        self.pre.append((im, r, t, mk))

    def pre_frames(self):
        return list(self.pre)

    def log(self, module, msg, level="info"):
        self.bus.log(module, msg, level)

    def save(self):
        try:
            config.save(self.cfg)
        except Exception as e:
            self.log("app", "конфиг не сохранён: %s" % e, "err")
