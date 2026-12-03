# OLIVER-APP-AUDIOREC v1 — копия Andy-8/audio/rec.py blob 5a27f271, тело байт-в-байт
"""Запись звука игры через parec + WAV и текстовый лог с огибающей."""
import subprocess
import threading
import time
import wave
import numpy as np


class AudioRec:
    def __init__(self, cfg, log=None):
        self.cfg = cfg
        self.log = log or (lambda *a, **k: None)
        self.proc = None
        self.thread = None
        self.chunks = []
        self.t0 = None
        self._stop = threading.Event()
        a = cfg["audio"]
        self.rate = int(a.get("rate", 48000))
        self.ch = int(a.get("channels", 1))
        self.device = a.get("device", "")

    @property
    def active(self):
        return self.proc is not None

    def start(self):
        if self.active:
            return False
        cmd = ["parec", "--device=%s" % self.device, "--rate=%d" % self.rate,
               "--channels=%d" % self.ch, "--format=s16le", "--raw",
               "--latency-msec=20"]
        try:
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL)
        except Exception as e:
            self.log("audio", "parec не запустился: %s" % e, "err")
            self.proc = None
            return False
        self.chunks = []
        self._stop.clear()
        self.t0 = time.monotonic()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        self.log("audio", "звук пишется: %s %d Гц" % (self.device, self.rate), "ok")
        return True

    def _run(self):
        block = max(256, int(self.rate * 0.02)) * 2 * self.ch
        try:
            f = self.proc.stdout
        except Exception:
            return
        while not self._stop.is_set():
            try:
                data = f.read(block)
            except Exception:
                break
            if not data:
                break
            self.chunks.append(data)

    def stop(self):
        if not self.active:
            return None
        self._stop.set()
        try:
            self.proc.terminate()
            self.proc.wait(timeout=1.0)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass
        if self.thread is not None:
            self.thread.join(timeout=1.0)
        raw = b"".join(self.chunks)
        info = {"raw": raw, "rate": self.rate, "ch": self.ch, "device": self.device,
                "dur": len(raw) / float(max(1, 2 * self.ch * self.rate))}
        self.proc, self.thread, self.chunks = None, None, []
        self.log("audio", "звук записан: %.2f s, %d байт" % (info["dur"], len(raw)), "ok")
        return info


def save_wav(path, info):
    with wave.open(path, "wb") as w:
        w.setnchannels(info["ch"])
        w.setsampwidth(2)
        w.setframerate(info["rate"])
        w.writeframes(info["raw"])


def envelope(info, max_lines=360):
    a = np.frombuffer(info["raw"], dtype=np.int16).astype(np.float32) / 32768.0
    if a.size < 16:
        return []
    hop = max(int(info["rate"] * 0.05), a.size // max_lines + 1)
    out = []
    for i in range(0, a.size - hop + 1, hop):
        seg = a[i:i + hop]
        rms = float(np.sqrt(np.mean(seg * seg)))
        out.append((i / float(info["rate"]), 20.0 * float(np.log10(max(rms, 1e-6)))))
    return out


def write_log(path, info, spans, events, note=""):
    L = []
    A = L.append
    A("ЗВУК ANDY-8")
    A("устройство=%s" % info["device"])
    A("частота=%d  каналов=%d  длительность=%.3fs" % (info["rate"], info["ch"], info["dur"]))
    A("файл=audio.wav")
    if note:
        A("примечание=" + note)
    A("")
    A("АКЦЕНТЫ (зажата F3) — %d шт" % len(spans))
    for i, (a, b) in enumerate(spans, 1):
        A("  %d  %.3f .. %.3f  (%.3f s)" % (i, a, b, b - a))
    if not spans:
        A("  нет")
    A("")
    A("СОБЫТИЯ")
    for e in events:
        A("  " + e)
    A("")
    A("ОГИБАЮЩАЯ RMS")
    for t, db in envelope(info):
        mark = any(a <= t <= b for a, b in spans)
        bars = "#" * max(0, min(40, int((db + 70) / 1.75)))
        A("  t=%7.2fs %7.1f dB %-40s%s" % (t, db, bars, "  <== АКЦЕНТ" if mark else ""))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
