"""OLIVER-IMG v1: PIL-кадр -> tk-изображение. ImageTk, иначе PPM через base64."""
import base64
import io
import tkinter as tk

try:
    from PIL import ImageTk
except Exception:
    ImageTk = None


def to_tk(im):
    if ImageTk is not None:
        return ImageTk.PhotoImage(im)
    buf = io.BytesIO()
    im.save(buf, format="PPM")
    return tk.PhotoImage(data=base64.b64encode(buf.getvalue()))
