"""CLI-замеры полос. Без аргументов берёт самый большой набор."""
import os
import sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from analysis import bars, timing
from data.helpers import RECYCLE, SHOTS


def largest():
    best, n = None, 0
    for root in (SHOTS, RECYCLE, os.path.join(config.ROOT, "mini")):
        for r, _, fs in os.walk(root):
            k = sum(1 for f in fs if f.lower().endswith(".png"))
            if k > n:
                best, n = r, k
    return best


for folder in (sys.argv[1:] or [largest()]):
    if not folder or not os.path.isdir(folder):
        print("нет набора: %s" % folder)
        continue
    fs = sorted(f for f in os.listdir(folder) if f.lower().endswith(".png"))
    if not fs:
        print("нет кадров: " + folder)
        continue
    ims = [Image.open(os.path.join(folder, f)).convert("RGB") for f in fs]
    times, acc, src = timing.read(folder, len(ims))
    print("=== %s  кадров %d  %dx%d ===" % (folder, len(ims), ims[0].width, ims[0].height))
    print("время: %s   кадров с акцентом F3: %d" % (src, sum(1 for a in acc if a)))
    for a, b in timing.runs_of(acc):
        print("  акцент F3: кадры %d..%d  (%d кадров)" % (a, b, b - a + 1))
    p = config.load().get("bars", {})
    res = bars.scan(ims, p, times=times, acc=acc)
    if not res:
        print("ПОЛОСЫ НЕ НАЙДЕНЫ")
        continue
    res["tsrc"] = src
    print("\n".join(bars.stats(res, None)["lines"]))
    print("")
    print("ПОДБОР ЗАЛИВКИ: bright_min -> сигма края, длина")
    probe = bars.fill_probe(ims, res, bars.params(p))
    for br, sd, ln, n in probe:
        print("  %3d  сигма=%5.1f px  длина %3d px  кадров %d" % (br, sd, ln, n))
    if probe:
        best = max(probe, key=lambda t: t[1])
        print("лучший порог: %d (сигма=%.1f)" % (best[0], best[1]))
        if best[1] > 3.0 and best[0] != int(res["q"]["fill_bright"]):
            r2 = bars.scan(ims, dict(p, fill_bright=best[0]), times=times, acc=acc)
            if r2:
                r2["tsrc"] = src
                print("")
                print("=== ПОВТОРНЫЙ ЗАМЕР, ПОРОГ ЗАЛИВКИ %d ===" % best[0])
                print("\n".join(bars.stats(r2, None)["lines"]))
                res = r2
    print("")
    print("  кадр   t,с   поплX   рыбаX  заливX  нач  кон  длина")
    for r in res["rows"][:20]:
        print("  %4d %6.2f %7s %7s %7s %4s %4s %5s"
              % (r["i"], r["t"] or 0,
                 "%.1f" % r["bx"] if r["bx"] is not None else "-",
                 "%.1f" % r["fx"] if r["fx"] is not None else "-",
                 "%.1f" % r["fillx"] if r["fillx"] is not None else "-",
                 r["fs"], r["fe"], r["flen"]))
    out = os.path.join(config.ROOT, "logs", "bars_%s.csv" % os.path.basename(folder))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("кадр,t,акцент,поплавокX,рыбаX,заливкаX,начало,конец,длина,"
                 "зонаL,зонаR,полосаA_L,полосаA_R,полосаB_L,полосаB_R\n")
        for r in res["rows"]:
            fh.write("%d,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s\n"
                     % (r["i"], r["t"], r["acc"], r["bx"], r["fx"], r["fillx"],
                        r["fs"], r["fe"], r["flen"], r["zl"], r["zr"],
                        r["zlf"], r["zrf"], r["zl2"], r["zr2"]))
    print("csv: " + out)
