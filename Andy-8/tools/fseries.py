# ANDY-FSERIES v1 — офлайн: серии всплесков по ШАГАМ foreign-прогона. Чужое ТОЛЬКО ЧИТАЕТ.
import json, os, sys, wave
import numpy as np
from burst import env, runs, snap, SR, THR, WINS, SRC, OUT
def main():
    stamp = sys.argv[1] if len(sys.argv) > 1 else "foreign_20261203_190509"
    wp = os.path.join(SRC, stamp + ".wav"); sp = os.path.join(SRC, stamp + ".steps.jsonl")
    for p in (wp, sp):
        if not os.path.isfile(p):
            print("FSERIES_FAIL нет файла: %s" % p); return 1
    before = snap()
    S = [json.loads(l) for l in open(sp, encoding="utf-8") if l.strip()]
    if not S:
        print("FSERIES_FAIL пустой steps"); return 1
    for s in S:
        if not s["t0"] < s["t1"]:
            print("FSERIES_FAIL шаг %s: t0>=t1" % s["i"]); return 1
    for a, b in zip(S, S[1:]):
        if a["t1"] > b["t0"] + 1e-6:
            print("FSERIES_FAIL шаги не монотонны: %s/%s" % (a["i"], b["i"])); return 1
    w = wave.open(wp, "rb")
    fmt = (w.getnchannels(), w.getsampwidth(), w.getframerate())
    x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2"); w.close()
    if fmt != (1, 2, SR):
        print("FSERIES_FAIL формат WAV: %s" % (fmt,)); return 1
    dur = x.size / float(SR)
    if S[-1]["t1"] > dur + 0.2:
        print("FSERIES_FAIL шаги длиннее WAV: %.3f > %.3f" % (S[-1]["t1"], dur)); return 1
    print("=== ANDY-FSERIES v1 | %s | WAV %.3f с | шагов %d | THR %.0f ===" % (stamp, dur, len(S), THR))
    RUN = {}
    for win in WINS:
        RUN[win] = runs(env(x, win), win)
    print("шаг kind    n20 n10  n5  span10 biggap10 last10  runs10 (мс от t0)")
    rows = []
    for s in S:
        t0, t1 = s["t0"], s["t1"]; base = int(t0 * 1000)
        rec = dict(i=s["i"], kind=s["kind"], act=s["act"], t0=t0, t1=t1); ns = []
        for win in WINS:
            rr = [(a, b) for a, b in RUN[win] if t0 * 1000 <= a < t1 * 1000]
            ns.append(len(rr)); rec["n%d" % win] = len(rr)
            if win == 10:
                rec["runs10"] = [[a - base, b - base] for a, b in rr]
        r = rec["runs10"]
        span = (r[-1][1] - r[0][0]) if r else 0
        gaps = [r[j + 1][0] - r[j][1] for j in range(len(r) - 1)]
        rec.update(span10=span, biggap10=max(gaps) if gaps else 0, last10=(r[-1][1] - r[-1][0]) if r else 0)
        print("%3d %-6s %4d %3d %3d %7d %8d %6d  %s" % (s["i"], s["kind"], ns[0], ns[1], ns[2], rec["span10"], rec["biggap10"], rec["last10"], r))
        rows.append(rec)
    assert snap() == before, "ARTEFAKTY IZMENENY"
    print("артефакты Oliver только читались")
    os.makedirs(OUT, exist_ok=True)
    dst = os.path.join(OUT, "fseries_%s.json" % stamp)
    json.dump(dict(stamp=stamp, dur=dur, thr=THR, wins=list(WINS), rows=rows), open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("отчёт: %s" % dst)
    print("FSERIES_OK")
    return 0
if __name__ == "__main__":
    sys.exit(main())
