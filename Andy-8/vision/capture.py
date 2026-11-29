from PIL import Image


class Capture:
    def __init__(self):
        self.sct = None
        self.mon = None

    def open(self):
        from mss import mss
        self.sct = mss()
        self.mon = self.sct.monitors[1]
        return self.mon

    def region(self, cfg):
        if not self.mon:
            return None
        s = cfg["screen"]
        if not s.get("use_region"):
            return dict(self.mon)
        mw, mh = self.mon["width"], self.mon["height"]
        w = max(40, min(int(s["w"]), mw))
        h = max(30, min(int(s["h"]), mh))
        x = max(0, min(int(s["x"]), mw - w))
        y = max(0, min(int(s["y"]), mh - h))
        return {"left": self.mon["left"] + x, "top": self.mon["top"] + y,
                "width": w, "height": h}

    def grab(self, region):
        s = self.sct.grab(region)
        return Image.frombytes("RGB", s.size, s.bgra, "raw", "BGRX")
