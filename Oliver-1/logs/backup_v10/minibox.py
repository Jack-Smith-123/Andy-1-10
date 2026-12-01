"""OLIVER-MINIBOX v1: кроп вокруг полосы мини-игры из выхода mini.read.
Чистая функция: g + монитор -> region. Без Tk/X11/часов.
Доказано офлайн 4/4 на logs/probe: zw=154, prog совпадает, mk=True, 3-4 мс.
"""
def box(g, mon, pad_x=45, up=30, down=20):
    if not g or g.get("zone") is None:
        return None
    zx0, zx1 = g["zone"]
    mk, fs = g.get("marker"), g.get("fish")
    gy, bl = g.get("green"), g.get("blue")
    if mk:
        top = mk["y"] - mk["h"] / 2.0 - up
    elif gy:
        top = gy[0] - 45
    else:
        return None
    if fs:
        bot = fs["y"] + fs["h"] / 2.0 + down
    elif bl:
        bot = bl[1] + down
    else:
        return None
    mw, mh = int(mon[0]), int(mon[1])
    x0 = max(0, min(int(zx0 - pad_x), mw - 8))
    y0 = max(0, min(int(top), mh - 8))
    x1 = max(x0 + 8, min(int(zx1 + pad_x), mw))
    y1 = max(y0 + 8, min(int(bot), mh))
    return {"left": x0, "top": y0, "width": x1 - x0, "height": y1 - y0}
