import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import config
from app.bus import Bus
from app.context import Context
from vision import legacy
from ui.main_window import App


def main():
    config.DEFAULTS["detector"].update(legacy.PARAMS)
    cfg = config.load()
    bus = Bus()
    bus.log("app", "Andy-8 запущен", "ok")
    bus.log("app", "старые параметры детектора: %s" % legacy.PARAMS, "dim")
    ctx = Context(cfg, bus)
    app = App(ctx)
    try:
        app.mainloop()
    finally:
        ctx.save()


if __name__ == "__main__":
    main()
