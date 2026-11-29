import os
import time
from PIL import Image
from data.helpers import ftime
from report import probe
from vision import legacy


def head(cfg, p, mon, region, groups, mode):
    L = []
    A = L.append
    d = cfg["detector"]
    A("=" * 78)
    A("ОТЧЁТ ANDY-8")
    A("=" * 78)
    A("время: " + time.strftime("%Y-%m-%d %H:%M:%S"))
    A("наборы: %s (%d шт)" % (mode, len(groups)))
    A("движок: %s   красное: %s   белое: %s"
      % (d.get("engine"), d.get("red_mode"), d.get("white_mode")))
    A("монитор: %s" % (mon,))
    A("кадр захвата: %s" % (region or cfg["screen"],))
    A("fps цели: %s   кадров в наборе: %s   автокласс: %s (порог нырков %s)"
      % (cfg["screen"]["fps"], cfg["record"]["n"],
         cfg["record"]["auto"], cfg["record"]["autothr"]))
    A("")
    A("ПАРАМЕТРЫ ДЕТЕКТОРА")
    for k in sorted(p):
        A("  %s = %s" % (k, p[k]))
    A("  красное: R-G > red И R-B > red, плотность 3x3 >= thick")
    A("  белое:   max(R,G,B) > bright И (max-min)*neutral < max")
    A("  КЛЁВ если: всего < min_total ИЛИ 3x3 < min_blob")
    A("  нырки = переходы покой->клёв; первый кадр НЕ считается")
    A("")
    return L


def set_block(g, info, p):
    L = []
    A = L.append
    s = g["st"]
    folder = g["key"][0]
    A("")
    A("-" * 74)
    A("НАБОР %s  класс=%s  создан=%s"
      % (g["name"], g["cls"], ftime(g["born"], "%Y-%m-%d %H:%M:%S")))
    A("  путь=%s" % folder)
    A("  кадров=%d размер=%s годен=%s учёт=%s вердикт=%s"
      % (s["n"], g["size"], g["good"], g["use"], g["verdict"]))
    A("  нулей=%d доля=%s нырков=%d макс.серия=%d"
      % (s["zeros"], s["frac"], s["dives"], s["maxrun"]))
    A("  флаги(1=клёв): %s" % s["seq"])
    meta = os.path.join(folder, "meta.txt")
    if os.path.exists(meta):
        A("  meta.txt:")
        with open(meta, encoding="utf-8") as fh:
            for line in fh.read().rstrip().split("\n"):
                A("    " + line)
    tops, highs, wa, tot = [], [], [], []
    A("  кадры:")
    for i, f in enumerate(g["files"]):
        inf = info.get(f)
        if inf is None:
            continue
        r = inf["r"]
        if r is None:
            A("    %02d КРАСНОЕ НЕ НАЙДЕНО" % i)
            continue
        x0, y0, x1, y1 = r["box"]
        tops.append(y0)
        highs.append(y1 - y0 + 1)
        wa.append(inf["white_all"])
        tot.append(r["total"])
        A("    %02d красн=%-4d комп=%-3d верх=%-4d низ=%-4d выс=%-3d cx=%-4d "
          "roi=%-22s всего=%-3d 3x3=%-2d белых_кадр=%-3d %s %s"
          % (i, r["n"], r["ncomp"], y0, y1, y1 - y0 + 1, r["cx"], str(r["roi"]),
             r["total"], r["blob"], inf["white_all"],
             inf["flag"] or "-", "КЛЁВ" if r["bite"] else "покой"))
    if tops:
        A("  ГЕОМЕТРИЯ КРАСНОГО: верх y %d..%d, высота %d..%d"
          % (min(tops), max(tops), min(highs), max(highs)))
        A("  белое в кадре %d..%d, белое в окне %d..%d"
          % (min(wa), max(wa), min(tot), max(tot)))
        A("  (белое в кадре ≈ белое в окне => окно стоит верно,")
        A("   а белая часть поплавка реально мала или скрыта водой)")
    for i, f in enumerate(g["files"][:2]):
        try:
            r = legacy.analyze(Image.open(f).convert("RGB"), p)
        except Exception:
            continue
        if r is None:
            continue
        A("  КАРТА ОКНА кадра %02d (# белое прошло, + яркое цветное, "
          "- полутёмное, . тёмное):" % i)
        L.extend(probe.roi_map(r["arr"], r["roi"], p))
        cands = probe.white_candidates(r["arr"], p)
        if cands:
            A("  КАНДИДАТЫ В БЕЛОЕ:")
            for x, y, rgb, m, sp, ok in cands:
                A("    (%3d,%3d) RGB=%3d,%3d,%3d max=%3d spread=%3d neutral=%s"
                  % (x, y, rgb[0], rgb[1], rgb[2], m, sp, ok or "нет"))
        else:
            A("  КАНДИДАТОВ В БЕЛОЕ НЕТ — белая часть в кадре отсутствует")
    return L


def build(cfg, info, groups, mon=None, region=None, mode="выделенные"):
    p = legacy.params(cfg["detector"])
    L = head(cfg, p, mon, region, groups, mode)
    A = L.append
    if not groups:
        A("НЕТ НАБОРОВ. Выдели строки в таблице Наборы (Ctrl/Shift + клик).")
        A("=" * 78)
        return "\n".join(L)
    gi = [g for g in groups if g["cls"] == "idle"]
    gb = [g for g in groups if g["cls"] == "bite"]
    A("СВОДКА")
    A("  наборов покой %d, клёв %d" % (len(gi), len(gb)))
    if gi and gb:
        izf = max(g["st"]["frac"] for g in gi)
        bzf = min(g["st"]["frac"] for g in gb)
        idv = max(g["st"]["dives"] for g in gi)
        bdv = min(g["st"]["dives"] for g in gb)
        A("  доля нулей: покой макс %s, клёв мин %s, зазор %s"
          % (izf, bzf, round(bzf - izf, 3)))
        A("  нырки: покой макс %d, клёв мин %d, зазор %d" % (idv, bdv, bdv - idv))
    A("  ВАЖНО: класс ставился автоклассификатором по ныркам, поэтому")
    A("         длинное погружение без всплытий попадает в idle ошибочно.")
    A("")
    A("ТАБЛИЦА")
    A("  набор | класс | кадров | нулей | доля | нырков | серия | белое | красн | яркROI | вердикт")
    for g in groups:
        s = g["st"]
        A("  %s | %s | %d | %d | %s | %d | %d | %d | %d | %s | %s"
          % (g["name"], g["cls"], s["n"], s["zeros"], s["frac"], s["dives"],
             s["maxrun"], g["white_all"], g["red_max"], g["rspan"], g["verdict"]))
    for g in groups:
        L.extend(set_block(g, info, p))
    A("")
    A("=" * 78)
    A("Конец отчёта. Скопируй целиком и отправь в чат.")
    return "\n".join(L)
