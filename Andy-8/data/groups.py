import os
from data.folders import group_of
from app import config
from data.helpers import born_of, gkey
from vision import core_legacy as core


def stats_of(fs, info, p):
    pairs = [(info[f]["r"]["total"], info[f]["r"]["blob"])
             for f in fs if info[f]["r"] is not None]
    if not pairs:
        return dict(n=0, zeros=0, dives=0, maxrun=0, frac=0.0, seq="")
    return core.seq_stats(pairs, p)


def agg(fs, info, key, fn):
    vals = [info[f]["r"].get(key, 0) for f in fs if info[f]["r"] is not None]
    return int(fn(vals)) if vals else 0


def verdict_of(cls, st, good, why):
    if not good:
        return why, "bad"
    run = int(st.get("maxrun", 0))
    thr = int(config.load().get("record", {}).get("runthr", 12))
    if cls == "idle":
        if st["frac"] >= 0.85:
            return "БЕЛОГО НЕ ВИДНО", "bad"
        if run >= thr:
            return "ДОЛГОЕ ПОГРУЖЕНИЕ", "bad"
        if st["dives"] > 0 or st["frac"] > 0.15:
            return "ЛОЖНЫЕ НЫРКИ", "bad"
        return "OK", "ok"
    if st["dives"] >= 2:
        return "OK ритм", "ok"
    if run >= thr:
        if st["frac"] >= 0.999:
            return "НЕТ ПОКОЯ ДЛЯ СРАВНЕНИЯ", "bad"
        return "OK погружение", "ok"
    if st["frac"] >= 0.95:
        return "БЕЛОГО НЕ ВИДНО", "bad"
    return "МАЛО СИГНАЛА", "bad"


def build(files, info, p, use_map):
    raw = {}
    for f in files:
        raw.setdefault(gkey(f), []).append(f)
    out = []
    for (folder, cls), fs in sorted(raw.items()):
        sizes = {info[f]["size"] for f in fs}
        nored = sum(1 for f in fs if info[f]["r"] is None)
        st = stats_of(fs, info, p)
        good = len(fs) >= 6 and len(sizes) == 1 and cls != "?" and nored <= len(fs) * 0.3
        why = "" if good else ("мало кадров" if len(fs) < 6 else
                               ("разные размеры" if len(sizes) > 1 else
                                ("нет класса" if cls == "?" else "много без красного")))
        verdict, tag = verdict_of(cls, st, good, why)
        key = (folder, cls)
        rlo = agg(fs, info, "roi_max", min)
        rhi = agg(fs, info, "roi_max", max)
        out.append(dict(key=key, cls=cls, files=fs, st=st, good=good, why=why,
                        group=group_of(folder) or "—",
                        ok=(good and verdict == "OK"),
                        use=use_map.get(key, True), verdict=verdict, tag=tag,
                        white_all=agg(fs, info, "white_all", max),
                        red_max=agg(fs, info, "n", max),
                        rlo=rlo, rhi=rhi, rspan="%d..%d" % (rlo, rhi),
                        born=born_of(fs, folder),
                        size="x".join(map(str, next(iter(sizes)))) if len(sizes) == 1 else "разные",
                        name=os.path.join(os.path.basename(os.path.dirname(folder)),
                                          os.path.basename(folder))))
    return out
