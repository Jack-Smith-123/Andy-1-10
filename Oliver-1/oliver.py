"""Oliver-1 — бот-наблюдатель за рыбалкой. Точка входа."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import config
from app.bus import Bus
from app.context import Context
from ui.main_window import App


def main():
    cfg = config.load()
    bus = Bus()
    bus.log("app", "Oliver-1 запущен: v0.2 подсечка · режим — кнопка или F2", "ok")
    d, t = cfg["detector"], cfg["trigger"]
    bus.log("app", "заморожено: mt=%s mb=%s K=%s D=%s min_n=%s"
            % (d["min_total"], d["min_blob"], t["need_run"], t["min_shift"], t["min_n"]), "dim")
    ctx = Context(cfg, bus)
    app = App(ctx)
    try:
        app.mainloop()
    finally:
        ctx.save()


if __name__ == "__main__":
    main()
