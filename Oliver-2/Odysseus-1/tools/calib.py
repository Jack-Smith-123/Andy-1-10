# MARGARET-CALIB v3: Tk клик 4 угла TOP RIGHT BOTTOM LEFT -> config[key]. Цвета Tk строкой.
import os
import sys
import json
import numpy as np
from PIL import Image, ImageTk, ImageDraw
import tkinter as tk
img_path = sys.argv[1] if len(sys.argv) > 1 else "shots/live_mm.png"
key = sys.argv[2] if len(sys.argv) > 2 else "map_corners"
im = Image.open(img_path).convert("RGB")
W, H = im.size
scale = 2 if max(W, H) * 2 <= 1200 else 1
disp = im.resize((W * scale, H * scale), Image.NEAREST)
cfg = {}
if os.path.exists("config.json"):
    cfg = json.load(open("config.json"))
clicks = []
root = tk.Tk()
root.title("calib %s: TOP RIGHT BOTTOM LEFT" % key)
cv = tk.Canvas(root, width=W * scale, height=H * scale)
cv.pack()
tkimg = ImageTk.PhotoImage(disp)
cv.create_image(0, 0, anchor="nw", image=tkimg)
def on_click(e):
    clicks.append((e.x / scale, e.y / scale))
    cv.create_oval(e.x - 4, e.y - 4, e.x + 4, e.y + 4, outline="#ff00ff")
    cv.create_text(e.x + 8, e.y, text=str(len(clicks)), fill="#ffff00")
    if len(clicks) >= 4:
        root.after(300, root.destroy)
cv.bind("<Button-1>", on_click)
root.mainloop()
if len(clicks) < 4:
    print("need 4 clicks")
    sys.exit(1)
cs = [[round(float(a), 2) for a in c] for c in clicks]
cfg[key] = cs
if key == "map_corners":
    cfg["mm_roi"] = cfg.get("mm_roi", [0.770, 0.715, 1.0, 1.0])
json.dump(cfg, open("config.json", "w"), indent=1, ensure_ascii=False)
top, right, bot, left = [np.array(c, float) for c in cs]
para = float(np.hypot(*(bot - right - left + top)))
print("corners:", cfg[key], "para=%.1f" % para)
ov = im.copy()
dr = ImageDraw.Draw(ov)
for c in cs:
    dr.ellipse([c[0] - 3, c[1] - 3, c[0] + 3, c[1] + 3], outline=(255, 0, 255))
ov.save("shots/calib_%s.png" % key)
print("saved config.json + shots/calib_%s.png" % key)
