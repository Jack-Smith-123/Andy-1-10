# ANDY-FCLIP v1 — признаки одного WAV-клипа. Импортирует env/runs из burst.
import json, os, sys, wave
import numpy as np
from burst import env, runs, SR, THR, WINS
def analyze(path):
    if not os.path.isfile(path): return None
    w = wave.open(path, "rb")
    fmt = (w.getnchannels(), w.getsampwidth(), w.getframerate())
    x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    w.close()
    if fmt != (1, 2, SR): return None
    rec = dict(file=os.path.basename(path), dur=round(x.size/SR, 3))
    for win in WINS:
        e = env(x, win)
        rr = runs(e, win)
        rec["n%d" % win] = len(rr)
        if win == 10 and rr:
            rec["span"] = rr[-1][1] - rr[0][0]
            gaps = [rr[j+1][0] - rr[j][1] for j in range(len(rr)-1)]
            rec["biggap"] = max(gaps) if gaps else 0
            rec["last"] = rr[-1][1] - rr[-1][0]
        elif win == 10:
            rec.update(span=0, biggap=0, last=0)
    return rec
def main():
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Apps/Oliver-2/sounds/foreign")
    if not os.path.isdir(d):
        print("FCLIP_FAIL нет папки: %s" % d)
        return 1
    wavs = sorted([f for f in os.listdir(d) if f.endswith(".wav")])
    if not wavs:
        print("FCLIP_FAIL нет WAV в %s" % d)
        return 1
    step_map = {1:2, 2:2, 3:2, 4:2, 5:2, 6:2, 7:6, 8:6, 9:6, 10:7, 11:7, 12:7}
    kind_map = {2:"cast", 6:"cast", 7:"wait"}
    print("=== ANDY-FCLIP v1 | %d клипов | THR %.0f ===" % (len(wavs), THR))
    print("имя                      шаг kind  n20 n10  n5  span biggap last")
    rows = []
    for i, f in enumerate(wavs, 1):
        rec = analyze(os.path.join(d, f))
        if rec is None:
            print("%s ПРОПУСК (формат)" % f)
            continue
        step = step_map.get(i, 0)
        kind = kind_map.get(step, "?")
        rec.update(idx=i, step=step, kind=kind)
        print("%-24s %3d %-5s %4d %3d %3d %5d %6d %4d" % (
            f, step, kind, rec.get("n20",0), rec.get("n10",0), rec.get("n5",0),
            rec.get("span",0), rec.get("biggap",0), rec.get("last",0)))
        rows.append(rec)
    out = os.path.expanduser("~/Apps/Andy-8/report")
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, "foreign_clips.json")
    json.dump(dict(thr=THR, wins=list(WINS), rows=rows), open(dst, "w"), ensure_ascii=False, indent=1)
    print("отчёт: %s" % dst)
    print("FCLIP_OK")
    return 0
if __name__ == "__main__":
    sys.exit(main())
