"""OLIVER-CLIP v1: копирование в X11, которое реально работает.
1) выделяем ВЕСЬ текст в виджете (это же и PRIMARY — средняя кнопка мыши),
2) забираем CLIPBOARD у Tk и проталкиваем update(), иначе владение не уходит,
3) если есть xclip/xsel — отдаём им: буфер переживёт закрытие окна.
"""
import shutil
import subprocess


def select_all(t):
    try:
        t.tag_remove("sel", "1.0", "end")
        t.tag_add("sel", "1.0", "end-1c")
        t.mark_set("insert", "1.0")
        t.see("1.0")
        t.focus_set()
        return bool(t.tag_ranges("sel"))
    except Exception:
        return False


def copy_text(widget, text_widget, text):
    """Выделяет всё в text_widget и кладёт text в буфер. (ok, внешний_владелец)."""
    select_all(text_widget)
    ok = False
    try:
        widget.clipboard_clear()
        widget.clipboard_append(text)
        widget.update_idletasks()
        widget.update()
        ok = True
    except Exception:
        ok = False
    ext = None
    for cmd in (["xclip", "-selection", "clipboard"],
                ["xsel", "--clipboard", "--input"]):
        if not shutil.which(cmd[0]):
            continue
        try:
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            p.communicate(text.encode("utf-8"), timeout=5)
            ext = cmd[0]
            break
        except Exception:
            continue
    return ok, ext
