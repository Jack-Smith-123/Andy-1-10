"""OLIVER-REPORT v1.1 — полный отчёт для нейросети. Один модуль на GUI и CLI.
Только чтение: конфиг, маркеры, окружение, окно игры, клавиши, ворота,
VERIFY, реплей group1, разбор последней сессии, журнал, дерево, PROVENANCE.
Диагностика запускается подпроцессом тем же интерпретатором (read-only).
"""
import glob
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = re.compile(r"(?:OLIVER|ANDY)-[A-Z0-9\-]+ v[0-9.]+")
SKIP = {"venv", "__pycache__", ".git", ".idea"}


def _run(script, timeout=300):
    if not os.path.exists(os.path.join(ROOT, script)):
        return "(нет %s)" % script
    try:
        p = subprocess.run([sys.executable, script], cwd=ROOT,
                           capture_output=True, text=True, timeout=timeout)
        out = (p.stdout or "").rstrip()
        if p.stderr and p.stderr.strip():
            out += "\n[stderr]\n" + p.stderr.strip()
        return out or "(пусто)"
    except Exception as e:
        return "не удалось запустить %s: %s" % (script, e)


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().rstrip()
    except Exception as e:
        return "(нет: %s)" % e


def _tail(path, n):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return "".join(fh.readlines()[-n:]).rstrip()
    except Exception as e:
        return "(нет: %s)" % e


def markers():
    rows = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = sorted(d for d in dn if d not in SKIP and d != "logs")
        for f in sorted(fn):
            if not f.endswith(".py"):
                continue
            p = os.path.join(dp, f)
            try:
                head = open(p, encoding="utf-8", errors="replace").read(2500)
            except Exception:
                continue
            m = MARK.search(head)
            rows.append("  %-32s %s" % (os.path.relpath(p, ROOT),
                                        m.group(0) if m else "—"))
    return "\n".join(rows)


def tree():
    rows = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = sorted(d for d in dn if d not in SKIP)
        rel = os.path.relpath(dp, ROOT)
        for f in sorted(fn):
            if not f.endswith((".py", ".sh", ".json", ".txt")):
                continue
            name = f if rel == "." else os.path.join(rel, f)
            if name.startswith("logs/") and not name.endswith(".json"):
                continue
            try:
                n = os.path.getsize(os.path.join(dp, f))
            except Exception:
                n = 0
            rows.append("  %8d  %s" % (n, name))
    return "\n".join(rows)


def env():
    rows = ["  python      %s" % sys.version.split()[0],
            "  executable  %s" % sys.executable,
            "  DISPLAY     %s" % os.environ.get("DISPLAY", "(не задан)")]
    for name in ("numpy", "scipy", "mss", "PIL", "Xlib"):
        try:
            mod = __import__(name)
            rows.append("  %-11s %s" % (name, getattr(mod, "__version__", "ok")))
        except Exception as e:
            rows.append("  %-11s НЕТ: %s" % (name, e))
    return "\n".join(rows)


def xinfo():
    rows = []
    try:
        from act import winfind
        ws = winfind.find("albion")
        if ws:
            for w in ws:
                rows.append("  окно игры: id=%s %dx%d+%d+%d class=%r title=%r"
                            % (w["id"], w["w"], w["h"], w["x"], w["y"],
                               w["cls"], w["title"]))
        else:
            rows.append("  окно игры: НЕ НАЙДЕНО (Albion не запущен?)")
    except Exception as e:
        rows.append("  окно игры: ошибка %s" % e)
    try:
        from act import xstate as xs
        xr = xs.XRead()
        try:
            rows.append("  курсор: %s" % (xr.pointer(),))
            rows.append("  экран: %dx%d" % xr.size())
            rows.append("  активное окно: %s" % (xr.active() or "(не определено)"))
        finally:
            xr.close()
    except Exception as e:
        rows.append("  X-состояние: ошибка %s" % e)
    return "\n".join(rows)


def keys():
    try:
        from act import panic
    except Exception as e:
        return "  act/panic недоступен: %s" % e
    rows = []
    for k in panic.FALLBACK:
        try:
            ok, msg = panic.try_grab(k)
        except Exception as e:
            ok, msg = False, "ошибка %s" % e
        rows.append("  %-12s %s" % (k, "СВОБОДНА" if ok else msg))
    return "\n".join(rows)


def sessions():
    fs = sorted(glob.glob(os.path.join(ROOT, "logs", "sessions", "*.jsonl")))
    if not fs:
        return "  (дампов сессий нет)"
    rows = []
    for p in fs[-8:]:
        try:
            n = sum(1 for _ in open(p, encoding="utf-8"))
        except Exception:
            n = 0
        rows.append("  %-44s %5d кадров" % (os.path.relpath(p, ROOT), n))
    return "\n".join(rows)


def build(cfg=None, live=None, quick=False):
    from app import config
    cfg = cfg if cfg is not None else config.load()
    live = live or {}
    a = cfg.get("act", {})
    d, t = cfg["detector"], cfg["trigger"]
    L = []

    def sec(title):
        L.append("")
        L.append("=" * 70)
        L.append("== " + title)
        L.append("=" * 70)

    L.append("OLIVER-1 — ОТЧЁТ ДЛЯ НЕЙРОСЕТИ")
    L.append("собран: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    L.append("проект: %s" % ROOT)
    L.append("игра: Albion Online · Linux X11 (VMware) · экран %s"
             % (cfg.get("screen", {}).get("mon"),))
    L.append("этап: v0.2 «только подсечка», заброс делает человек")

    sec("1. СОСТОЯНИЕ КОРОТКО")
    L.append("  реальные клики: %s"
             % ("РАЗРЕШЕНЫ" if a.get("enabled") else "ЗАПРЕЩЕНЫ (enabled=False)"))
    L.append("  dry_run: %s · лимит подсечек: %s · паника: %s"
             % (a.get("dry_run", True), a.get("limit"), a.get("panic_key")))
    L.append("  детектор ЗАМОРОЖЕН: mt=%s mb=%s K=%s D=%s min_n=%s rearm_ms=%s"
             % (d["min_total"], d["min_blob"], t["need_run"], t["min_shift"],
                t["min_n"], t.get("rearm_ms")))
    L.append("  эталон Andy group1: 0 ложных на 330 кадрах покоя, 4/4 клёва,")
    L.append("  задержка медиана 176 мс / худшая 179 мс, окно клёва ~3000 мс")
    L.append("  движок: fire → ворота → сухой план мыши → VERIFY (полоса мини-игры)")

    sec("2. ВЕРСИИ МОДУЛЕЙ (маркеры)")
    L.append(markers())

    sec("3. ОКРУЖЕНИЕ")
    L.append(env())

    sec("4. ОКНО ИГРЫ И X-СОСТОЯНИЕ")
    L.append(xinfo())

    sec("5. КЛАВИШИ ПАНИКИ (XGrabKey: занята = держит другая программа)")
    L.append(keys())

    sec("6. ЖИВОЙ СТАН ПРИЛОЖЕНИЯ")
    if live:
        L.append("  поток активен: %s · кадров %s · %.1f fps"
                 % (live.get("active"), live.get("frames"), live.get("fps") or 0))
        L.append("  grab %.2f мс + анализ %.2f мс"
                 % (live.get("grab_ms") or 0, live.get("analyze_ms") or 0))
        L.append("  сухих подсечек: %s · РЕАЛЬНЫХ: %s · фаза: %s"
                 % (live.get("dry_strikes"), live.get("real_strikes"), live.get("phase")))
        L.append("  стоимость проверки VERIFY: %s мс" % live.get("verify_ms"))
        if live.get("trigger"):
            L.append("  триггер: %s" % json.dumps(live["trigger"], ensure_ascii=False))
        if live.get("verify_live"):
            L.append("  VERIFY вживую (t_ms, тип, w, h): %s" % live["verify_live"])
    else:
        L.append("  (отчёт собран из CLI — живого состояния нет)")

    sec("7. ВОРОТА БЕЗОПАСНОСТИ — последний вердикт")
    if live.get("gates"):
        L.append("  ИТОГ: %s" % ("ОТКРЫТЫ" if live.get("gates_ok") else "ЗАКРЫТЫ"))
        for n, g, why in live["gates"]:
            L.append("  %s %-12s %s" % ("+" if g else "-", n, why))
    else:
        L.append("  (клёва ещё не было — вердикта нет)")
    L.append("")
    L.append("  правила ворот: permit(разрешено) · focus(окно игры в фокусе) ·")
    L.append("  resolution(экран не менялся) · mouse_idle(мышь не двигали) ·")
    L.append("  anchor(якорь свежий, не lost) · clip(ROI не обрезан) ·")
    L.append("  overlap(живые окна Оливера не на цели) · limit(лимит не исчерпан)")
    L.append("  порог покоя мыши %s мс, свежести якоря %s мс — пока [ГИП]"
             % (a.get("mouse_idle_ms"), a.get("anchor_max_age_ms")))

    sec("8. VERIFY — признак мини-игры (замер офлайн)")
    L.append(_read(os.path.join(ROOT, "logs", "verify_gate.json")))
    L.append("")
    L.append("  вывод замера: пропущенные кадры mini — БЕЗ зелёного вообще,")
    L.append("  т.е. детектор не промахивается; негативы (вода) зелёного не дают.")

    sec("9. РЕПЛЕЙ group1 (регрессия эталона)")
    L.append("(пропущено: --quick)" if quick else _run("tools/replay.py"))

    sec("10. ПОСЛЕДНЯЯ ЖИВАЯ СЕССИЯ (разбор дампа)")
    L.append("(пропущено: --quick)" if quick else _run("tools/session.py"))

    sec("11. ДАМПЫ СЕССИЙ")
    L.append(sessions())

    sec("12. КОНФИГ config.json")
    L.append(json.dumps(cfg, ensure_ascii=False, indent=2))

    sec("13. ХВОСТ ЖУРНАЛА logs/journal.log (200 строк)")
    L.append(_tail(os.path.join(ROOT, "logs", "journal.log"), 200))

    sec("14. ЖУРНАЛ В ПАМЯТИ (120 строк)")
    jt = live.get("journal_tail")
    L.append("\n".join("  " + s for s in jt) if jt else "  (пусто)")

    sec("15. ДЕРЕВО ФАЙЛОВ")
    L.append(tree())

    sec("16. PROVENANCE.txt (из чего собрана копия vision/)")
    L.append(_read(os.path.join(ROOT, "PROVENANCE.txt")))

    sec("17. ПРАВИЛА РАБОТЫ (соглашение с ассистентом)")
    L.append("  · мерить, не гадать: идеи помечать [ГИП], замеры [ЗАМЕР], слова [СЛОВ]")
    L.append("  · время в мс + monotonic, не в кадрах")
    L.append("  · ввод напрямую X11 (XTest), без pyautogui")
    L.append("  · один модуль на CLI и GUI")
    L.append("  · патчи идемпотентные, с маркером и assert, бекап до правок")
    L.append("  · Andy и Oliver одновременно не запускать")
    L.append("  · ничего не удаляем — паркуем")
    L.append("  · команды готовые, по шагам, до строки === ГОТОВО ===")
    L.append("  · локальные файлы — источник истины (репо может отставать)")
    L.append("  · пользователь новичок, общение по-русски, неформально")
    L.append("")
    L.append("  открытое (по факту):")
    L.append("  · конвейер AIM->CAST->HUNT->TRACK->клёв->КЛИК->MINI проходит с реальным кликом")
    L.append("  · фьюжн заброса с ЛКМ через XRecord работает (без граба)")
    L.append("  · живых подсечек мало: нужна серия из 3 с лимитом, сверить с глазами")
    L.append("  · контроллер мини-игры НЕ написан: замер маркера читает статичный белый,")
    L.append("    нужен скрин живой мини-игры, чтобы снять траекторию")
    L.append("  · паника shift+F4 захвачена самим Оливером (в скане видна как занятая)")
    return "\n".join(L) + "\n"


def save(text):
    d = os.path.join(ROOT, "logs", "report")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, time.strftime("report_%Y%m%d_%H%M%S.txt"))
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)
    with open(os.path.join(d, "last.txt"), "w", encoding="utf-8") as fh:
        fh.write(text)
    return p
