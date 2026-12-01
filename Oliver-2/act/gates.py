"""OLIVER-GATES v2: ворота безопасности — ЧИСТАЯ функция.
Ни X11, ни Tk, ни часов внутри: состояние приходит снаружи dict'ом.
Один модуль для CLI-тестов и будущего GUI. Каждые ворота — (имя, ok, причина).
"""

def check(s, cfg):
    a = cfg.get("act", {})
    out = []
    def add(name, ok, why):
        out.append((name, bool(ok), why))
    permit = s.get("permit", "wait")
    add("permit", permit == "act",
        "разрешено" if permit == "act" else "режим ЖДАТЬ")
    fm = str(a.get("focus_match", "albion")).lower()
    focus = str(s.get("focus", "")).lower()
    add("focus", fm in focus,
        "окно игры" if fm in focus else "активное окно не содержит '%s'" % fm)
    same = list(s.get("mon", [])) == list(s.get("mon_was", []))
    add("resolution", same, "то же" if same else "разрешение изменилось")
    need = float(a.get("mouse_idle_ms", 0))
    idle = float(s.get("mouse_idle_ms", 0))
    add("mouse_idle", need <= 0 or idle >= need,
        "выключено: рулишь курсором" if need <= 0 else
        ("покой %.0f мс" % idle if idle >= need else "мышь двигали %.0f мс назад (< %.0f)" % (idle, need)))
    age = float(s.get("anchor_age_ms", 1e9))
    maxage = float(a.get("anchor_max_age_ms", 250))
    fresh = (not s.get("lost")) and age <= maxage
    add("anchor", fresh,
        "якорь свежий (%.0f мс)" % age if fresh else "якорь потерян или устарел (%.0f мс)" % age)
    add("clip", not s.get("clip"),
        "внутри кадра" if not s.get("clip") else "ROI обрезан краем")
    add("overlap", not s.get("overlap"),
        "чисто" if not s.get("overlap") else "окно Оливера на цели")
    lim = int(a.get("limit", 0))
    n = int(s.get("strikes", 0))
    add("limit", lim <= 0 or n < lim,
        "без лимита (%d)" % n if lim <= 0 else
        ("%d/%d" % (n, lim) if n < lim else "лимит %d исчерпан" % lim))
    ok = all(g for _, g, _ in out)
    return ok, out
