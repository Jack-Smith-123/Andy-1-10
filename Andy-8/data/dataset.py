import os
import shutil
from data.helpers import SHOTS, dives, next_try


def save_set(frames, hist, params, region, fps, cls, note="", root=SHOTS,
             times=None, marked=None, spans=None, audio=False):
    path = next_try(cls, root)
    os.makedirs(path, exist_ok=True)
    n = len(frames)
    w = max(2, len(str(max(0, n - 1))))
    marked = list(marked or [])
    times = list(times or [])
    spans = list(spans or [])
    for i, im in enumerate(frames):
        nm = ("%0" + str(w) + "d") % i
        if i < len(marked) and marked[i]:
            nm += "_marked"
        im.save(os.path.join(path, nm + ".png"))
    d = dives(hist)
    with open(os.path.join(path, "verdicts.txt"), "w", encoding="utf-8") as fh:
        fh.write("".join("1" if x else "0" for x in hist) + "  нырков=%d\n" % d)
    with open(os.path.join(path, "meta.txt"), "w", encoding="utf-8") as fh:
        fh.write("кадров=%d fps=%s длительность=%.3fs\n"
                 % (len(hist), fps, times[-1] if times else 0.0))
        fh.write("кадр=%s\n" % (region,))
        fh.write("параметры=%s\n" % (params,))
        fh.write("звук=%s акцентов=%d помечено_кадров=%d\n"
                 % (bool(audio), len(spans), sum(1 for m in marked if m)))
        if note:
            fh.write(note + "\n")
    L = ["АКЦЕНТЫ F3: %d" % len(spans)]
    for i, (a, b) in enumerate(spans, 1):
        idx = [j for j, t in enumerate(times[:n]) if a <= t <= b]
        L.append("  %d  %.3f .. %.3f  (%.3f s)  кадры %s"
                 % (i, a, b, b - a,
                    "%d..%d" % (idx[0], idx[-1]) if idx else "—"))
    if not spans:
        L.append("  нет")
    L.append("")
    L.append("КАДРЫ: индекс  время_с  акцент  флаг_клёва")
    for i in range(n):
        L.append("  %0*d  %8.3f  %s  %d"
                 % (w, i, times[i] if i < len(times) else 0.0,
                    "АКЦЕНТ" if (i < len(marked) and marked[i]) else "  -   ",
                    1 if hist[i] else 0))
    with open(os.path.join(path, "marks.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    return path, d


def relabel(files, folder, target, root=SHOTS):
    dest = next_try(target, root)
    os.makedirs(dest, exist_ok=True)
    for f in files:
        shutil.move(f, os.path.join(dest, os.path.basename(f)))
    try:
        if not os.listdir(folder):
            os.rmdir(folder)
    except OSError:
        pass
    return dest
