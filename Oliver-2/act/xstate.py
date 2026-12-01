"""OLIVER-XSTATE v1: чтение состояния X11 — курсор, активное окно, экран.
Только чтение, ни одного события ввода. Один модуль для CLI и GUI.
"""
class XRead:
    def __init__(self):
        from Xlib import display
        self._d = display.Display()
        self._root = self._d.screen().root
        self._aw = self._d.intern_atom("_NET_ACTIVE_WINDOW")
        self._wn = self._d.intern_atom("_NET_WM_NAME")

    def pointer(self):
        try:
            p = self._root.query_pointer()
            return int(p.root_x), int(p.root_y)
        except Exception:
            return None

    def size(self):
        g = self._root.get_geometry()
        return int(g.width), int(g.height)

    def active(self):
        try:
            p = self._root.get_full_property(self._aw, 0)
            if not p or not p.value:
                return ""
            w = self._d.create_resource_object("window", int(p.value[0]))
            parts = []
            cls = w.get_wm_class()
            if cls:
                parts.extend(cls)
            t = w.get_full_property(self._wn, 0)
            if t and t.value:
                v = t.value
                parts.append(v.decode("utf-8", "replace") if isinstance(v, bytes) else str(v))
            return " ".join(parts).lower()
        except Exception:
            return ""

    def close(self):
        try:
            self._d.close()
        except Exception:
            pass

def _main():
    xr = XRead()
    try:
        print("курсор:", xr.pointer())
        print("экран:", xr.size())
        print("активное окно:", xr.active() or "(не определено)")
        print("подсказка: с игрой в фокусе эта строка даст точное имя для act.focus_match")
    finally:
        xr.close()

if __name__ == "__main__":
    _main()
