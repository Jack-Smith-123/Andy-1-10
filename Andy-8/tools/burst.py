# ANDY-BURST v1 — офлайн: серии всплесков вокруг fire, три окна. Чужое ТОЛЬКО ЧИТАЕТ.
import json, os, re, sys, wave
import numpy as np
SR = 48000
THR = 1395.0
WINS = (20, 10, 5)
PRE = 1.0
POST = 1.0
TIGHT = 0.30
SRC = os.path.expanduser("~/Apps/Oliver-2/logs/audio")
OUT = os.path.expanduser("~/Apps/Andy-8/report")
FIRE = "КЛЁВ ПОДТВЕРЖДЁН"
def env(x, win):
    W = int(SR * win / 1000)
    n = len(x) // W
    if n == 0: return np.zeros(0)
    a = x[:n * W].astype(np.float64).reshape(n, W)
    return np.sqrt((a * a).mean(axis=1))
def runs(e, win):
    r = []; i = 0
    while i < e.size:
        if e[i] > THR:
            j = i
            while j + 1 < e.size and e[j + 1] > THR: j += 1
            r.append((i * win, (j + 1) * win)); i = j + 1
        else: i += 1
    return r
def snap():
    return dict((f, (os.path.getsize(os.path.join(SRC, f)), os.path.getmtime(os.path.join(SRC, f)))) for f in os.listdir(SRC))
def main():
    stamp = sys.argv[1] if len(sys.argv) > 1 else "20261203_183139"
    wp = os.path.join(SRC, stamp + ".wav"); ep = os.path.join(SRC, stamp + ".events.jsonl")
    for p in (wp, ep):
        if not os.path.isfile(p):
            print("BURST_FAIL нет файла: %s" % p); return 1
    before = snap()
    R = [json.loads(l) for l in open(ep, encoding="utf-8") if l.strip()]
    par = fin = None
    for r in R:
        m = re.search(r"parec ([+-][0-9.]+)", r["msg"])
        if m: par = float(m.group(1)) / 1000.0
        m = re.search(r"AUDIO-FINISH ([0-9.]+) s (\d+) B", r["msg"])
        if m: fin = (float(r["t"]) / 1000.0, int(m.group(2)))
    fires = [r["t"] / 1000.0 for r in R if FIRE in r["msg"]]
    if par is None or fin is None or not fires:
        print("BURST_FAIL нет AUDIO-scale / AUDIO-FINISH / fire"); return 1
    w = wave.open(wp, "rb")
    fmt = (w.getnchannels(), w.getsampwidth(), w.getframerate())
    x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2"); w.close()
    if fmt != (1, 2, SR) or x.size * 2 != fin[1]:
        print("BURST_FAIL формат/байты: %s %d != %d" % (fmt, x.size * 2, fin[1])); return 1
    k = (fin[1] / 96000.0) / (fin[0] - par)
    print("=== ANDY-BURST v1 | %s | fire %d | k %.6f ===" % (stamp, len(fires), k))
    print("fire    t_с   wav_с  n20 n10  n5  peakAll  offAll    offT")
    rows = []
    for i, f in enumerate(fires, 1):
        cb = k * (f - par)
        s = int((cb - PRE) * SR); e2 = int((cb + POST) * SR)
        if s < 0 or e2 > x.size:
            print("%4d %7.3f %7.3f  КРАЙ — пропуск" % (i, f, cb)); continue
        clip = x[s:e2]; rec = dict(idx=i, fire_s=round(f, 4), wav_s=round(cb, 4)); ns = []
        for win in WINS:
            e = env(clip, win); rr = runs(e, win); ns.append(len(rr))
            rec["n%d" % win] = len(rr); rec["runs%d" % win] = rr
            if win == 20:
                pk = int(np.argmax(e))
                lo = int((PRE - TIGHT) * 1000 / win); hi = int((PRE + TIGHT) * 1000 / win)
                pt = lo + int(np.argmax(e[lo:hi]))
                rec["peakAll"] = round(float(e[pk]), 1)
                rec["offAll"] = round((pk + 0.5) * win - PRE * 1000, 1)
                rec["offT"] = round((pt + 0.5) * win - PRE * 1000, 1)
        print("%4d %7.3f %7.3f %4d %3d %3d %8.1f %7.1f %7.1f" % (i, f, cb, ns[0], ns[1], ns[2], rec["peakAll"], rec["offAll"], rec["offT"]))
        rows.append(rec)
    if not rows:
        print("BURST_FAIL ноль окон"); return 1
    o = [r["offAll"] for r in rows]; h = len(o) // 2
    d1 = float(np.median(o[:h])) if h else 0.0; d2 = float(np.median(o[h:]))
    far = sum(1 for v in o if abs(v) > TIGHT * 1000)
    print("смещение offAll: max|.| %.1f · разброс %.1f · 1-я пол %.1f · 2-я пол %.1f · дрейф %.1f мс · вне ±300: %d" % (max(abs(v) for v in o), max(o) - min(o), d1, d2, d2 - d1, far))
    print("счёт всплесков n20/n10/n5 — это ИЗМЕРЕНИЕ чувствительности к окну, не критерий")
    assert snap() == before, "ARTEFAKTY IZMENENY"
    print("артефакты Oliver только читались")
    os.makedirs(OUT, exist_ok=True)
    dst = os.path.join(OUT, "burst_%s.json" % stamp)
    json.dump(dict(stamp=stamp, k=k, thr=THR, wins=list(WINS), rows=rows), open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("отчёт: %s" % dst)
    print("BURST_OK")
    return 0
if __name__ == "__main__":
    sys.exit(main())
