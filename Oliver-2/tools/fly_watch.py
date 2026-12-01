"""OLIVER-FLY-WATCH v2: DRY-наблюдение поиска (без кликов) + рабочие PNG.
cap.grab отдаёт PIL Image — сохраняем через .save(). Пишем calm30 и смену кадра."""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image
from app import config, gamewin, ray, aim
from vision import scan, capture
from brain import hunt

def save_im(im, p):
                if hasattr(im, "save"):
                                im.save(p)
                else:
                                Image.fromarray(im).save(p)

def main():
                secs = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
                cfg = config.load()
                cap = capture.Capture(); mon = cap.open()
                wh = [int(mon["width"]), int(mon["height"])]
                gw = gamewin.GameWin(cfg); win = gw.get(force=True)
                reg = gw.region(wh) or dict(mon)
                os.makedirs("logs/probe", exist_ok=True)
                hs = {"out": None, "off": False, "outside": 0}
                t0 = time.monotonic(); nextp = 0.0; shots = 0; prev = None; changes = 0
                last30 = []
                print("смотрю %.0f с — забрось вручную МАКСИМУМ, курсор держи на воде" % secs)
                while True:
                                t = time.monotonic() - t0
                                if t > secs:
                                                break
                                im = cap.grab(reg)
                                try:
                                                hh = hash(im.tobytes())
                                except Exception:
                                                hh = 0
                                if prev is not None and hh != prev:
                                                changes += 1
                                prev = hh
                                cs = scan.candidates(im, cfg)
                                calm = [c for c in cs if not c.get("bite")]
                                c30 = [c for c in calm if (c.get("n") or 0) >= 30]
                                last30 = c30
                                g = ray.solve(cfg, wh, aim.pointer_xy(), win)
                                lock = hunt.pick(c30, g, reg, 0.0, hs, 1e9)
                                if t >= nextp:
                                                best = max((c.get("n") or 0) for c in calm) if calm else 0
                                                print("t %4.1f | канд %3d красн %3d calm %2d n>=30 %2d best_n %3d | лок %s" % (t, len(cs), len(cs) - len(calm), len(calm), len(c30), best, "ДА" if lock else "нет"))
                                                if shots < 5:
                                                                p = "logs/probe/flywatch_%d.png" % shots
                                                                try:
                                                                                save_im(im, p)
                                                                                print("   кадр:", p)
                                                                except Exception as e:
                                                                                print("   кадр не сохранён:", e)
                                                                shots += 1
                                                nextp = t + 2.0
                                time.sleep(0.05)
                cap.sct.close()
                print("смен кадра за прогон:", changes)
                print("курсор:", aim.pointer_xy())
                print("calm n>=30 (cx, by, n):", [(int(c.get("cx", 0)), int(c.get("by", 0)), c.get("n")) for c in last30])
                print("FLY-WATCH_V2_OK")

if __name__ == "__main__":
                main()
