# AUDIOCUT v3 — каноническая нарезка: поправка k НА ПРОГОН, окно -1.0..+1.0 с
# k = WAV_длительность / wall (AUDIO-scale + AUDIO-FINISH): гостевые часы отстают.
# centered в манифесте — ДИАГНОСТИКА при PROBE_THR=1200, это НЕ порог детектора.
# Порог детектора 1395 = 0.70 x мин пика обучения (правило фиксировано).
# Запуск: python tools/audiocut.py [--out DIR] [--k1]
import json, os, re, sys, wave
import numpy as np
SR = 48000
WIN = 20
PROBE_THR = 1200.0
PRE = 1.0
POST = 1.0
TIGHT = 0.30
D = "logs/audio"
def env20(x):
    W = int(SR * WIN / 1000)
    n = len(x) // W
    if n == 0: return np.zeros(0)
    a = x[:n * W].astype(np.float64).reshape(n, W)
    return np.sqrt((a * a).mean(axis=1))
def probe(x):
    e = env20(x)
    if e.size == 0: return False, 0.0, 0.0
    c = len(x) / 2.0 / SR
    lo = int(max(0.0, c - TIGHT) / (WIN / 1000.0))
    hi = int(min(e.size * WIN / 1000.0, c + TIGHT) / (WIN / 1000.0))
    seg = e[lo:hi]
    pk = int(np.argmax(e))
    return bool(seg.size and seg.max() > PROBE_THR), float(e[pk]), ((pk + 0.5) * WIN / 1000.0 - c) * 1000.0
def main():
    argv = sys.argv[1:]
    k1 = "--k1" in argv
    out = "sounds/_neg_k1" if k1 else "sounds/bite_v3"
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    arts = dict((f, (os.path.getsize(D + "/" + f), os.path.getmtime(D + "/" + f))) for f in os.listdir(D))
    os.makedirs(out, exist_ok=True)
    man = open(out + "/manifest.jsonl", "w", encoding="utf-8")
    print("=== AUDIOCUT v3: окно -%.1f..+%.1f с | поправка k НА ПРОГОН%s ===" % (PRE, POST, " | НЕГАТИВ k=1" if k1 else ""))
    print("прогон        k      клёв нарезано центрB центрA")
    tot = 0; hB = 0; hA = 0; skip = 0; nf_all = 0
    for wp in sorted(os.listdir(D)):
        if not (wp.startswith("2026") and wp.endswith(".wav")): continue
        ep = D + "/" + wp[:-4] + ".events.jsonl"
        if not os.path.isfile(ep): continue
        R = [json.loads(l) for l in open(ep, encoding="utf-8") if l.strip()]
        par = None; fin = None
        for r in R:
            m = re.search(r"parec ([+-][0-9.]+)", r["msg"])
            if m: par = float(m.group(1)) / 1000.0
            m = re.search(r"AUDIO-FINISH ([0-9.]+) s (\d+) B", r["msg"])
            if m: fin = (float(r["t"]) / 1000.0, int(m.group(2)))
        fires = [r["t"] / 1000.0 for r in R if "КЛЁВ ПОДТВЕРЖДЁН" in r["msg"]]
        if par is None or fin is None or not fires: continue
        k = 1.0 if k1 else (fin[1] / 96000.0) / (fin[0] - par)
        w = wave.open(D + "/" + wp, "rb")
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2"); w.close()
        run = wp[9:15]; nf_all += len(fires)
        nc = 0; hb = 0; ha = 0
        for i, f in enumerate(fires, 1):
            cb = k * (f - par)
            s = int((cb - PRE) * SR); e2 = int((cb + POST) * SR)
            if s < 0 or e2 > len(x):
                skip += 1
                continue
            clip = x[s:e2]
            p = "%s/%s_%03d_%.3fs.wav" % (out, run, i, f)
            ww = wave.open(p, "wb"); ww.setnchannels(1); ww.setsampwidth(2); ww.setframerate(SR)
            ww.writeframes(clip.tobytes()); ww.close()
            okB, pk, off = probe(clip)
            sa = int((f - PRE) * SR); ea = int((f + POST) * SR)
            okA = probe(x[sa:ea])[0] if (sa >= 0 and ea <= len(x)) else False
            nc += 1; hb += int(okB); ha += int(okA)
            man.write(json.dumps(dict(run=run, idx=i, fire_t0_s=round(f, 4), fire_wav_s=round(cb, 4),
                k=round(k, 6), clip=os.path.basename(p), peak_rms=round(pk, 1),
                peak_off_ms=round(off, 1), centered=bool(okB)), ensure_ascii=False) + "\n")
        tot += nc; hB += hb; hA += ha
        print("%s %.6f %5d %8d %6d %6d" % (run, k, len(fires), nc, hb, ha))
    man.close()
    pB = 100.0 * hB / max(1, tot); pA = 100.0 * hA / max(1, tot)
    print("клёвов %d | нарезано %d | пропущено %d | центрB %.1f%% | центрA %.1f%%" % (nf_all, tot, skip, pB, pA))
    open(out + "/report.txt", "w", encoding="utf-8").write(
        "AUDIOCUT v3\nокно -%.1f..+%.1f с\nклёвов %d нарезано %d\nцентрB %.1f%% центрA %.1f%%\n" % (PRE, POST, nf_all, tot, pB, pA))
    now = dict((f, (os.path.getsize(D + "/" + f), os.path.getmtime(D + "/" + f))) for f in os.listdir(D))
    assert now == arts, "ARTEFAKTY logs/audio IZMENENY"
    print("артефакты logs/audio только читались")
    if tot == 0:
        print("AUDIOCUT_FAIL: ноль клипов")
        return 1
    print("AUDIOCUT_OK")
    return 0
if __name__ == "__main__":
    sys.exit(main())
