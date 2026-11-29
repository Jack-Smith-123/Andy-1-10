import numpy as np
from PIL import Image, ImageDraw

from vision.masks import mask_for


def picture(im, r, p, show, zoom):
    out = im.copy()
    if r is not None:
        x0, y0, x1, y1 = r["roi"]
        if show.get("white"):
            try:
                a = np.asarray(out).copy()
                wm = np.asarray(mask_for(np.asarray(im), [None], p, "white"), dtype=bool)
                sub = a[y0:y1, x0:x1]
                sub[wm[y0:y1, x0:x1]] = (224, 143, 184)
                out = Image.fromarray(a)
            except Exception:
                pass
        dr = ImageDraw.Draw(out)
        if show.get("roi"):
            dr.rectangle([x0, y0, x1 - 1, y1 - 1], outline=(217, 184, 119))
        if show.get("box"):
            dr.rectangle(list(r["box"]), outline=(143, 199, 176))
    z = max(0.25, min(float(zoom) / 100.0,
                      900.0 / max(1, im.width), 470.0 / max(1, im.height)))
    size = (max(1, int(im.width * z)), max(1, int(im.height * z)))
    return out.resize(size, Image.NEAREST if z >= 1 else Image.BOX)
