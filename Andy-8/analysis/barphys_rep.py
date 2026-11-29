"""Текстовый отчёт по физике мини-игры: сводка и переходы ввода."""
import numpy as np
from analysis import barphys as bp


def q(x, fmt="%+.0f"):
    if not len(x):
        return "нет замеров"
    a = np.asarray(x, float)
    return (fmt + " / " + fmt + " / " + fmt + "  n=%d") % (
        np.percentile(a, 25), np.median(a), np.percentile(a, 75), len(a))


def lines(R):
    keep, md, qq = R["keep"], R["md"], R["q"]
    L = []
    A = L.append
    A("интервал медиана %.1f мс · выброшено коротких пар %d: %s"
      % (md * 1000, len(R["bad"]),
         ", ".join("кадр %d (%.0f мс)" % (p["i"], p["dt"] * 1000) for p in R["bad"][:6])))
    A("мёртвая зона %.0f px/с · окно фита %d кадров" % (qq["rest"], qq["win"]))
    A("")
    for st, name in ((True, "ЛКМ зажато "), (False, "ЛКМ отпущено")):
        s = [p for p in keep if p["acc"] is st]
        if not s:
            continue
        cnt = {0: 0, 1: 0, -1: 0}
        for p in s:
            cnt[bp.state(p["v"], qq["rest"])] += 1
        A("%s: кадров %d · стоит %d (%.0f%%) · влево %d · вправо %d"
          % (name, len(s), cnt[0], 100.0 * cnt[0] / len(s), cnt[-1], cnt[1]))
        A("    шаг макс %.1f px/кадр" % max(abs(p["x1"] - p["x0"]) for p in s))
        for k, nm in ((-1, "влево "), (1, "вправо")):
            v = [p["v"] for p in s if bp.state(p["v"], qq["rest"]) == k]
            if v:
                A("    скорость %s q25/мед/q75 %s" % (nm, q(v)))
    A("")
    A("УСКОРЕНИЕ px/с² (фит позиции, ввод постоянен в окне):")
    for key, nm in (((True, 1), "зажато, вправо"), ((True, -1), "зажато, влево"),
                    ((True, 0), "зажато, стоит"), ((False, 1), "отпущено, вправо"),
                    ((False, -1), "отпущено, влево"), ((False, 0), "отпущено, стоит")):
        got = [f for f in R["F"].values() if f["acc"] is key[0]
               and bp.state(f["vm"], qq["rest"]) == key[1]]
        A("  %-20s %s" % (nm, q([f["a"] for f in got])))
        if got:
            A("  %-20s остаток фита мед %.2f px"
              % ("", float(np.median([f["res"] for f in got]))))
    A("")
    for fr, to, sign, nm in ((True, False, 1, "отпустил при движении вправо"),
                             (False, True, -1, "зажал при движении влево")):
        E = bp.events(keep, fr, to, sign, qq["ev_min"], int(qq["ev_max"]))
        A("ВЫБЕГ БЕЗ МОДЕЛИ: %s — событий %d" % (nm, len(E)))
        for e in E:
            A("   кадр %3d v=%+6.0f px/с выбег %+6.1f px за %d кадр ≈ %.0f мс"
              % (e["i"], e["v"], e["dist"], e["n"], e["n"] * md * 1000))
        if E:
            A("   медиана %.1f px, худший %.1f px"
              % (float(np.median([e["dist"] for e in E])), max(e["dist"] for e in E)))
    A("")
    A("РЫБА: стояние по расстоянию до поплавка:")
    for f in R["fish"]:
        A("  %3d..%-4d px n=%-3d стоит %3.0f%% скорость мед %+6.1f px/с"
          % (f["lo"], f["hi"], f["n"], f["stall"], f["med"]))
    return L


def trans(R):
    L = []
    A = L.append
    A("ПЕРЕХОДЫ ВВОДА: метка F3 против того, где ломается ускорение")
    if not R["flips"]:
        A("акцентов F3 в наборе нет — зажато/отпущено неизвестно")
        return L
    for k, on in R["flips"]:
        lg = bp.lag(R["F"], k)
        A("")
        A("F3 %s на кадре %d%s"
          % ("ЗАЖАТО" if on else "ОТПУЩЕНО", k,
             "" if lg is None else " · перелом ускорения кадр %d (сдвиг %+d)"
             % (lg[0], lg[1])))
        A("   кадр    t,с    ввод   поплX   v px/с   a px/с²")
        for r in bp.around(R["rows"], R["F"], k):
            v = R["pv"].get(r["i"])
            A("   %4d %6.2f %7s %7.1f %8s %9s"
              % (r["i"], r["t"], "зажат" if r["acc"] else "отпущ", r["bx"],
                 "%+.0f" % v if v is not None else "-",
                 "%+.0f" % r["a"] if r["a"] is not None else "-"))
    return L
