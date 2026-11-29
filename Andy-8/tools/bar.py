"""CLI-замеры полос поверх analysis.bars."""
import os, re, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from analysis import bars
for folder in sys.argv[1:]:
    fs = sorted(f for f in os.listdir(folder) if f.lower().endswith(".png"))
    ims = [Image.open(os.path.join(folder, f)).convert("RGB") for f in fs]
    mp = os.path.join(folder, "meta.txt")
    mm = re.search(r"длительность=([\d.]+)", open(mp, encoding="utf-8").read()) if os.path.exists(mp) else None
    dt = float(mm.group(1)) / max(1, len(ims) - 1) if mm else None
    res = bars.scan(ims, config.load().get("bars", {}), dt=dt)
    print("=== %s  кадров %d  интервал %s ===" % (folder, len(ims), "%.1f мс" % (dt * 1000) if dt else "неизвестно"))
    print("\n".join(bars.stats(res, dt)["lines"]) if res else "ПОЛОСЫ НЕ НАЙДЕНЫ")
