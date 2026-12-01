"""OLIVER-WINPLACE v3: окна бота вне игры; превью = левый НИЖНИЙ угол.
Никогда не сжимаем окно ниже рабочего минимума и НЕ понижаем minsize."""
import re
from app import gamewin

FLOOR = {"main": (360, 520), "preview": (380, 260), "logs": (420, 300), "settings": (420, 400)}

def fit(mon, game, w, h, anchor="top", floor=(200, 160)):
                mw, mh = int(mon[0]), int(mon[1])
                fw, fh = int(floor[0]), int(floor[1])
                w, h = max(int(w), fw), max(int(h), fh)
                if not game:
                                return (0, 0, min(w, mw), min(h, mh))
                gl, gt = int(game["left"]), int(game["top"])
                gw, gh = int(game["width"]), int(game["height"])
                strips = [(0, 0, gl, mh), (gl + gw, 0, mw - gl - gw, mh),
                                                        (0, gt + gh, mw, mh - gt - gh), (0, 0, mw, gt)]
                sx, sy, sw, sh = max(strips, key=lambda s: max(0, s[2]) * max(0, s[3]))
                nw = min(min(w, max(fw, sw - 8)), mw)
                nh = min(min(h, max(fh, sh - 8)), mh)
                nx = max(0, min(sx + 4, mw - nw))
                ny = sy + sh - nh - 4 if anchor == "bottom" else sy + 4
                ny = max(0, min(ny, mh - nh))
                return (nx, ny, nw, nh)

def region(cfg):
                mon = (cfg.get("screen") or {}).get("mon") or [1440, 900]
                try:
                                g = gamewin.GameWin(cfg).region([int(mon[0]), int(mon[1])])
                except Exception:
                                g = None
                return mon, g

def _size(win, cfg, name, fw, fh):
                try:
                                geo = str(win.geometry())
                except Exception:
                                geo = ""
                m = re.match(r"(\d+)x(\d+)", geo)
                w, h = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
                if w < fw or h < fh:
                                saved = str((cfg.get("windows") or {}).get(name) or "")
                                m2 = re.match(r"(\d+)x(\d+)", saved)
                                if m2:
                                                w, h = max(w, int(m2.group(1))), max(h, int(m2.group(2)))
                return (max(w, fw), max(h, fh))

def place(win, cfg, name):
                mon, g = region(cfg)
                fw, fh = FLOOR.get(name, (200, 160))
                w, h = _size(win, cfg, name, fw, fh)
                x, y, nw, nh = fit(mon, g, w, h, "bottom" if name == "preview" else "top", (fw, fh))
                s = "%dx%d+%d+%d" % (nw, nh, x, y)
                try:
                                win.geometry(s)
                except Exception:
                                pass
                cfg.setdefault("windows", {})[name] = s
                return s
