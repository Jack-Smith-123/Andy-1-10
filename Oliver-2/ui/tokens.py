"""OLIVER-TOKENS v1: P заполняется themes.apply() НА МЕСТЕ,
поэтому from ui.tokens import P остаётся валидным при смене темы.
Хексы живут ТОЛЬКО в themes.py."""

P = {}


def font(cfg, delta=0, mono=False):
    n = max(7, int(cfg["app"].get("font", 11)) + int(delta))
    return ("DejaVu Sans Mono", n) if mono else ("DejaVu Sans", n)
