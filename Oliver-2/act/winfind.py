"""OLIVER-WINFIND v1: поиск окна игры по подстроке названия/класса.
X11, только чтение — ни одного события ввода. Один модуль для CLI и GUI.
"""
def _title(d, w):
    for name in ("_NET_WM_NAME", "WM_NAME"):
        try:
            a = d.intern_atom(name)
            p = w.get_full_property(a, 0)
            if p and p.value:
                v = p.value
                return v.decode("utf-8", "replace") if isinstance(v, bytes) else str(v)
        except Exception:
            pass
    try:
        return w.get_wm_name() or ""
    except Exception:
        return ""

def _windows(d):
    from Xlib import X
    root = d.screen().root
    p = root.get_full_property(d.intern_atom("_NET_CLIENT_LIST"), X.AnyPropertyType)
    ids = list(p.value) if p else []
    out = []
    for wid in ids:
        try:
            w = d.create_resource_object("window", int(wid))
            g = w.get_geometry()
            try:
                t = w.translate_coords(root, 0, 0)
                x, y = -int(t.x), -int(t.y)
            except Exception:
                x, y = int(g.x), int(g.y)
            out.append(dict(id=int(wid), title=_title(d, w),
                            cls=" ".join(w.get_wm_class() or ()),
                            x=x, y=y, w=int(g.width), h=int(g.height)))
        except Exception:
            continue
    return out

def find(match=""):
    from Xlib import display
    d = display.Display()
    try:
        ws = _windows(d)
    finally:
        d.close()
    m = (match or "").lower()
    if not m:
        return ws
    return [w for w in ws if m in w["title"].lower() or m in w["cls"].lower()]

def _main():
    import sys
    match = sys.argv[1] if len(sys.argv) > 1 else ""
    ws = find(match)
    if not ws:
        print("окон по запросу %r не найдено" % match)
        print("подсказка: запусти без аргумента — покажу все окна")
        return
    for w in ws:
        print("  id=%-9s %dx%d+%d+%d  class=%r  title=%r"
              % (w["id"], w["w"], w["h"], w["x"], w["y"], w["cls"], w["title"]))

if __name__ == "__main__":
    _main()
