"""OLIVER-MINI-LIVE v5 — живой СУХОЙ прогон + запись PNG в ФОНОВОМ потоке.
[ЗАМЕР 30.11 v2] im.save в цикле стоил ~340 мс/кадр -> 2.4 fps во время игры с --rec.
v3: писатель в отдельном потоке, очередь 16 кадров; не успевает — кадр дропается
(счётчик dropped), цикл НЕ ждёт. jsonl полный всегда. Мышь СУХАЯ по умолчанию.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_live.py --secs 90 --rec
"""
import json
import os
import queue
import signal
import sys
import threading
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from vision import mini, legacy
from vision.capture import Capture
from brain.mini_ep import MiniEp
from act.mini_mouse import MiniMouse


def arg(argv, name, default=None):
    for i, a in enumerate(argv):
        if a == "--" + name:
            return argv[i + 1] if i + 1 < len(argv) else default
        if a.startswith("--" + name + "="):
            return a.split("=", 1)[1]
    return default


def main():
    argv = sys.argv[1:]
    secs = float(arg(argv, "secs", 60))
    rec = "--rec" in argv
    wet = "--wet" in argv
    rec_max = int(arg(argv, "rec-max", 240))
    cfg = config.load()
    p = legacy.params(cfg.get("detector", {}))
    mp = dict(cfg.get("mini", {}))
    if wet:
        mp["dry_run"] = False
    ep = MiniEp(mp)
    mm = MiniMouse(cfg, dry=mp.get("dry_run", True))
    stamp = time.strftime("%Y%m%d_%H%M%S")
    out = os.path.join(config.ROOT, "logs", "mini_live", stamp)
    os.makedirs(out, exist_ok=True)
    fdir = os.path.join(out, "frames")
    if rec:
        os.makedirs(fdir, exist_ok=True)
    jf = open(os.path.join(out, "frames.jsonl"), "w", encoding="utf-8")
    q = queue.Queue(maxsize=16)
    written = [0]
    nbytes = [0]
    werr = [0]

    def writer():
        while True:
            item = q.get()
            if item is None:
                break
            path, im = item
            try:
                im.save(path)
                written[0] += 1
                nbytes[0] += os.path.getsize(path)
            except Exception:
                werr[0] += 1

    th = None
    if rec:
        th = threading.Thread(target=writer, daemon=True)
        th.start()
    cap = Capture()
    mon = cap.open()
    reg = dict(mon)
    print("мини-живой v5: %dx%d · %s · %.0f с · запись=%s · играет человек"
          % (mon["width"], mon["height"], "DRY" if mm.dry else "WET", secs,
             ("да, макс %d кадров, фон.поток" % rec_max) if rec else "нет"))
    print("каталог: %s" % out)
    t0 = time.monotonic()
    frames = saved = dropped = 0
    stop = [False]

    def onsig(*_):
        stop[0] = True

    signal.signal(signal.SIGINT, onsig)
    try:
        while not stop[0] and (time.monotonic() - t0) < secs:
            w0 = time.monotonic()
            im = cap.grab(reg)
            w1 = time.monotonic()
            m = mini.read(im, p)
            w2 = time.monotonic()
            t = (time.monotonic() - t0) * 1000.0
            st = ep.feed(t, m)
            if ep.cmd == "hold":
                mm.hold()
            else:
                mm.release()
            frames += 1
            row = dict(t=round(t, 1), ep=ep.ep, st=st, cmd=ep.cmd,
                       grab_ms=round((w1 - w0) * 1000.0, 1),
                       read_ms=round((w2 - w1) * 1000.0, 1))
            if m:
                mk = m.get("marker")
                fh = m.get("fish")
                row.update(green=m.get("green"), zone=m.get("zone"), zw=m.get("zw"),
                           blue=m.get("blue"), bx=m.get("bx"),
                           mx=mk["x"] if mk else None,
                           mn=mk["n"] if mk else None,
                           msrc=mk.get("src") if mk else None,
                           fx=fh["x"] if fh else None,
                           fn=fh["n"] if fh else None,
                           prog=m.get("prog"), inside=m.get("inside"),
                           off=m.get("off"))
                if ep.last:
                    row["zref"] = list(ep.last.get("zone") or ())
                    row["offr"] = ep.last.get("off")
                    row["inr"] = ep.last.get("inside")
            if rec and saved < rec_max:
                    name = "f%04d.png" % frames
                    try:
                        q.put_nowait((os.path.join(fdir, name), im))
                        row["file"] = name
                        saved += 1
                    except queue.Full:
                        dropped += 1
            jf.write(json.dumps(row, ensure_ascii=False) + "\n")
            if frames % 12 == 0:
                print("  %5.1fs ep%d %-7s %-7s zone=%s zw=%s mx=%s off=%s in=%s prog=%s"
                      % (t / 1000.0, ep.ep, st, ep.cmd, row.get("zone"),
                         row.get("zw"), row.get("mx"), row.get("off"),
                         row.get("inside"), row.get("prog")))
            time.sleep(max(0.001, 1.0 / 12.0 - (time.monotonic() - w0)))
    finally:
        mm.close()
        if th is not None:
            q.put(None)
            th.join(timeout=15)
        try:
            cap.sct.close()
        except Exception:
            pass
        jf.close()
    el = time.monotonic() - t0
    s = ep.stats()
    print("итог: кадров %d (%.1f fps) · эпизодов %d · catch %d · fail %d · timeout %d · press %d release %d"
          % (frames, frames / max(1e-6, el), s["episodes"], s["catch"], s["fail"],
             s["timeout"], s["presses"], s["releases"]))
    for e in s["detail"]:
        print("  эпизод %d: done=%s результат=%s prog=%s в зоне=%s press=%s"
              % (e["ep"], e.get("done"), e.get("result"), e.get("prog"),
                 e.get("inzone"), e.get("presses")))
    if rec:
        print("запись: в очереди %d · записано %d · дропнуто %d · ошибок %d · %.1f МБ"
              % (saved, written[0], dropped, werr[0], nbytes[0] / 1048576.0))
    print("jsonl: %s" % os.path.join(out, "frames.jsonl"))
    print("кнопка отпущена, выход")


if __name__ == "__main__":
    main()
