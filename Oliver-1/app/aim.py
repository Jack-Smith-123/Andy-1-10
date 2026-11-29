"""OLIVER-AIM v1: позиция курсора напрямую через X11 query_pointer.
Без Tk, без кликов. Только читает.
"""


def pointer_xy():
    from Xlib import display
    d = display.Display()
    try:
        p = d.screen().root.query_pointer()
        return int(p.root_x), int(p.root_y)
    finally:
        d.close()
