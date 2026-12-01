"""OLIVER-MINIBOX v1.1: кроп вокруг полосы мини-игры из выхода mini.read.
g приходит в координатах КАДРА; origin=(left,top) кад на экране переводит
кроп в ЭКРАННЫЕ координаты для cap.grab. Без origin=(0,0) кроп уезжает
на величину окна игры (баг v8: зум смотрел на 258px левее полосы).
"""
def box(g, mon, pad_x=45, up=30, down=20, origin=(0, 0)):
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
    ox, oy = int(origin[0]), int(origin[1])
    mw, mh = int(mon[0]), int(mon[1])
    x0 = max(0, min(int(zx0 - pad_x) + ox, mw - 8))
    y0 = max(0, min(int(top) + oy, mh - 8))
    x1 = max(x0 + 8, min(int(zx1 + pad_x) + ox, mw))
    y1 = max(y0 + 8, min(int(bot) + oy, mh))
    return {"left": x0, "top": y0, "width": x1 - x0, "height": y1 - y0}
