import hashlib, json, os, re, sys, wave
from collections import Counter
D = "logs/audio"
LAB = "data/audio_labels_v2.jsonl"
SR = 48000
FLY_S = 4.0
def h16(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
def jl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
bad = []
if not os.path.isfile(LAB):
    print("AUDIT_FAIL: нет файла меток " + LAB); sys.exit(1)
rows = jl(LAB)
dig = h16(LAB)
nb = sum(1 for r in rows if r["label"] == "bite")
nc = sum(1 for r in rows if r["label"] == "cast")
print("метки: %d строк | sha256 %s | клёв %d заброс %d" % (len(rows), dig, nb, nc))
if len(rows) != 92: bad.append("строк %d != 92" % len(rows))
if dig != "8b09b46f64d6e0f7": bad.append("sha256 меток уехал")
if nb != 89 or nc != 3: bad.append("классы %d/%d != 89/3" % (nb, nc))
if bad:
    print("AUDIT_FAIL: " + "; ".join(bad)); sys.exit(1)
print("GUARD_OK: метки целы")
lsrc = set(r["src"] for r in rows) - set(["foreign"])
runs = {}
short = []
for wp in sorted(os.listdir(D)):
    if not (wp.startswith("2026") and wp.endswith(".wav")): continue
    w = wave.open(D + "/" + wp, "rb")
    nf = w.getnframes(); w.close()
    if nf < SR:
        short.append((wp, nf / float(SR))); continue
    ep = D + "/" + wp[:-4] + ".events.jsonl"
    if not os.path.isfile(ep): continue
    R = jl(ep)
    par = None; fin = None
    for r in R:
        m = re.search(r"parec ([+-][0-9.]+)", r["msg"])
        if m: par = float(m.group(1)) / 1000.0
        m = re.search(r"AUDIO-FINISH ([0-9.]+) s (\d+) B", r["msg"])
        if m: fin = (float(r["t"]) / 1000.0, int(m.group(2)))
    if par is None or fin is None: continue
    run = wp[9:15]
    fires = [r["t"] / 1000.0 for r in R if "КЛЁВ ПОДТВЕРЖДЁН" in r["msg"]]
    casts = [r["t"] / 1000.0 for r in R if r["msg"].startswith("ЗАБРОС")]
    frozen = [r["t"] / 1000.0 for r in R if "луч заморожен" in r["msg"]]
    recov = [r["t"] / 1000.0 for r in R if "пауза 20-40" in r["msg"]]
    scanfail = [r["t"] / 1000.0 for r in R if "поплавок не найден" in r["msg"]]
    dur = fin[1] / 96000.0
    k = dur / (fin[0] - par)
    runs[run] = dict(par=par, k=k, fires=fires, casts=casts, frozen=frozen,
                     recov=recov, scanfail=scanfail, dur=dur)
print("=== ПРОПУЩЕНЫ КОРОТКИЕ (<1 с): %d ===" % len(short))
for wp, d in short:
    print("  %s | %.3f с | в метках нет и не должно быть" % (wp, d))
totfire = sum(len(d["fires"]) for d in runs.values())
miss = sorted(lsrc - set(runs.keys()))
print("прогонов >=1 с %d (жду 8) | fire %d (жду 83) | покрытие меток %d/%d" % (
    len(runs), totfire, len(lsrc) - len(miss), len(lsrc)))
if len(runs) != 8: bad.append("прогонов %d != 8" % len(runs))
if totfire != 83: bad.append("fire %d != 83" % totfire)
if miss: bad.append("нет прогонов из меток: " + ",".join(miss))
if bad:
    print("AUDIT_FAIL: " + "; ".join(bad)); sys.exit(1)
print("GUARD2_OK: база аудитора == база меток")
print("=== АУДИТ: звук vs зрение ===")
print("прогон  длит_с  fire  звук  промах  1пол_f/b  2пол_f/b")
miss_ctx = []
for run in sorted(runs):
    d = runs[run]
    bites = [r for r in rows if r["src"] == run and r["label"] == "bite"]
    missb = [r for r in bites if r["label_src"] != "fire"]
    fw = [d["k"] * (f - d["par"]) for f in d["fires"]]
    half = d["dur"] / 2.0
    f1 = sum(1 for v in fw if v < half); f2 = len(fw) - f1
    b1 = sum(1 for r in bites if r["t"] < half); b2 = len(bites) - b1
    print("%s %7.1f %5d %5d %6d    %2d/%-2d     %2d/%-2d" % (
        run, d["dur"], len(fw), len(bites), len(missb), f1, b1, f2, b2))
    for r in missb:
        tl = d["par"] + r["t"] / d["k"]
        ctx = "BITE"
        if d["casts"] and tl < min(d["casts"]): ctx = "pre-CAST"
        elif any(z <= tl <= z + FLY_S for z in d["frozen"]): ctx = "FLY"
        elif d["recov"] and tl >= min(d["recov"]): ctx = "RECOVERY"
        elif d["scanfail"] and tl >= min(d["scanfail"]): ctx = "SCAN-fail"
        miss_ctx.append((run, r["t"], tl, r["span"], r["owner"], ctx))
print("=== ПРОМАХИ: контекст цикла ===")
for run, tw, tl, sp, ow, ctx in miss_ctx:
    print("  %s t_WAV %.3f t_log %.3f span %d owner %s -> %s" % (run, tw, tl, sp, ow, ctx))
cc = Counter(x[5] for x in miss_ctx)
blind = sum(v for key, v in cc.items() if key != "BITE")
real = cc.get("BITE", 0)
print("слепые окна %d | РЕАЛЬНЫЙ промах в BITE %d" % (blind, real))
print("=== ДЕГРАДАЦИЯ: длинные прогоны >=120 с ===")
deg = []
nlong = 0
for run in sorted(runs):
    d = runs[run]
    if d["dur"] < 120: continue
    nlong += 1
    fw = [d["k"] * (f - d["par"]) for f in d["fires"]]
    half = d["dur"] / 2.0
    f2 = sum(1 for v in fw if v >= half)
    b2 = sum(1 for r in rows if r["src"] == run and r["label"] == "bite" and r["t"] >= half)
    sig = (f2 == 0 and b2 > 0)
    print("  %s длит %.1f | fire 2я пол %d | звук 2я пол %d | сигнал %s" % (
        run, d["dur"], f2, b2, "ДА" if sig else "нет"))
    if sig: deg.append(run)
print("длинных %d | сигнал деградации %d" % (nlong, len(deg)))
fr = [r for r in rows if r["src"] == "foreign"]
print("foreign: %d серии (ручная запись, без цикла) — в аудит зрения не идут" % len(fr))
print("=== ВЕРДИКТ ===")
if real == 0:
    print("зрение НЕ виновато на этих данных: все промахи в слепых окнах")
else:
    print("ЕСТЬ реальный промах в BITE -> смотреть named выше")
if deg:
    print("ДЕГРАДАЦИЯ подтверждена на: " + ", ".join(deg))
else:
    print("деградация на этих данных НЕ воспроизведена -> нужен новый длинный WET+audio")
print("AUDIT_DONE")
