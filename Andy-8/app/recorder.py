import os
import time
from audio import rec as arec
from data import dataset
from data import folders
from data.helpers import SOUNDS, dives, is_bite, next_try

class Recorder:
    def __init__(self, ctx):
        self.ctx = ctx
        self.rec = None

    @property
    def active(self):
        return self.rec is not None

    @property
    def count(self):
        return len(self.rec["times"]) if self.rec else 0

    def start(self, im, r, n, fps, region, params, video=True):
        pre = self.ctx.pre_frames()
        t0 = pre[0][2] if pre else time.monotonic()
        self.rec = {"frames": [], "hist": [], "times": [], "marked": [],
                    "n": max(1, int(n)), "t0": t0, "fps": fps,
                    "region": region, "params": dict(params), "video": bool(video)}
        for pim, pr, pt, pm in pre:
            if self.rec["video"] and pim is not None:
                self.rec["frames"].append(pim)
                self.rec["marked"].append(bool(pm))
            self.rec["hist"].append(bool(pr and pr["bite"]))
            self.rec["times"].append(round(pt - t0, 4))
        self.push(im, r)
        return self.rec

    def push(self, im, r):
        now = time.monotonic()
        if self.rec["video"] and im is not None:
            self.rec["frames"].append(im)
            self.rec["marked"].append(bool(self.ctx.marks.marked_at(now)))
        self.rec["hist"].append(bool(r and r["bite"]))
        self.rec["times"].append(round(now - self.rec["t0"], 4))

    def add(self, im, r):
        if not self.rec:
            return False
        self.push(im, r)
        return self.count >= self.rec["n"]

    def finish(self, note="", audio=None):
        rec = self.rec
        self.rec = None
        if rec is None:
            return None
        end = time.monotonic()
        spans = self.ctx.marks.spans(rec["t0"], end)
        rc = self.ctx.cfg["record"]
        h = rec["hist"]
        d = dives(h)
        cls = ("bite" if is_bite(h, rc["autothr"], rc.get("runthr", 12)) else "idle") if rc["auto"] else rc["manual"]
        events = ["0.000  запись начата (%s)" % ("видео" if rec["video"] else "звук")]
        for a, b in spans:
            events.append("%.3f  акцент начат" % a)
            events.append("%.3f  акцент закончен" % b)
        events.append("%.3f  запись закончена" % (end - rec["t0"]))
        if rec["video"]:
            root = folders.root_of(rc.get("group", ""))
            path, d = dataset.save_set(rec["frames"], h, rec["params"], rec["region"],
                                       rec["fps"], cls, note,
                                       times=rec["times"], marked=rec["marked"],
                                       spans=spans, audio=bool(audio), root=root)
        else:
            path = next_try(cls, SOUNDS)
            os.makedirs(path, exist_ok=True)
            with open(os.path.join(path, "meta.txt"), "w", encoding="utf-8") as fh:
                fh.write("режим=только звук\nкадров_наблюдения=%d fps=%s\n"
                         % (len(h), rec["fps"]))
                fh.write("нырков=%d акцентов=%d\n" % (d, len(spans)))
                fh.write("флаги=%s\n" % "".join("1" if x else "0" for x in h))
                if note:
                    fh.write(note + "\n")
        if audio:
            arec.save_wav(os.path.join(path, "audio.wav"), audio)
            arec.write_log(os.path.join(path, "audio.txt"), audio, spans, events, note)
        return {"path": path, "cls": cls, "n": len(rec["times"]), "dives": d,
                "flags": "".join("1" if x else "0" for x in h),
                "marked": sum(1 for m in rec["marked"] if m),
                "spans": len(spans), "audio": bool(audio)}
