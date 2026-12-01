"""OLIVER-WINPLACE v2: окна бота НЕ поверх игры; превью = левый НИЖНИЙ угол.
fit() чистая: свободная полоса + якорь top/bottom. place() применяет к Tk."""
import re
from app import gamewin

def fit(mon, game, w, h, anchor="top"):
                mw, mh = int(mon[0]), int(mon[1])
                w, h = int(w), int(h)
                if not game:
                                return (0, 0, min(w, mw), min(h, mh))
                gl, gt = int(game["left"]), int(game["top"])
                gw, gh = int(game["width"]), int(game["height"])
                strips = [(0, 0, gl, mh), (gl + gw, 0, mw - gl - gw, mh),
                                                        (0, gt + gh, mw, mh - gt - gh), (0, 0, mw, gt)]
                sx, sy, sw, sh = max(strips, key=lambda s: max(0, s[2]) * max(0, s[3]))
                if sw < 120 or sh < 120:
                                return (0, 0, min(w, mw), min(h, mh))
                nw = max(200, min(w, sw - 8))
                nh = max(160, min(h, sh - 8))
                ny = sy + sh - nh - 4 if anchor == "bottom" else sy + 4
                return (sx + 4, ny, nw, nh)

def region(cfg):
                mon = (cfg.get("screen") or {}).get("mon") or [1440, 900]
                try:
                                g = gamewin.GameWin(cfg).region([int(mon[0]), int(mon[1])])
                except Exception:
                                g = None
                return mon, g

def place(win, cfg, name):
                mon, g = region(cfg)
                try:
                                geo = win.geometry()
                except Exception:
                                geo = "420x580+0+0"
                m = re.match(r"(\d+)x(\d+)", geo)
                w, h = (int(m.group(1)), int(m.group(2))) if m else (420, 580)
                x, y, nw, nh = fit(mon, g, w, h, "bottom" if name == "preview" else "top")
                s = "%dx%d+%d+%d" % (nw, nh, x, y)
                try:
                                win.minsize(min(nw, w), min(nh, h))
                                win.geometry(s)
                except Exception:
                                pass
                cfg.setdefault("windows", {})[name] = s
                return s
