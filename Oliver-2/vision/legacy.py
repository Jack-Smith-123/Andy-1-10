"""Обёртка над старым детектором из Andy-7 (vision/core_legacy.py)."""
from . import core_legacy as core

PARAMS = dict(core.P)
_ORIG_ANCHOR = core.anchor


def use_fast(on=True):
    """True = быстрый якорь на scipy, False = оригинальный питоновский обход."""
    if on:
        from vision.fast import anchor_fast
        core.anchor = anchor_fast
    else:
        core.anchor = _ORIG_ANCHOR


use_fast(True)


def params(p):
    q = dict(core.P)
    for k in core.P:
        if k in p:
            q[k] = int(p[k])
    return q


def analyze(im, p):
    return core.analyze(im, params(p))


def white_mask(arr, p):
    q = params(p)
    return core.white(arr, q["bright"], q["neutral"])
