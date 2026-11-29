"""OLIVER-CONTEXT v1: общее состояние приложения.
permit='wait' — v0.1 наблюдатель, модуля ввода не существует."""


class Context:
    def __init__(self, cfg, bus):
        self.cfg = cfg
        self.bus = bus
        self.running = False
        self.permit = "wait"

    def log(self, module, msg, level="info"):
        self.bus.log(module, msg, level)

    def save(self):
        from app import config
        try:
            config.save(self.cfg)
        except Exception as e:
            self.log("app", "конфиг не сохранён: %s" % e, "err")
