"""OLIVER-HUNT v1: выбор поплавка из кандидатов (копия loop.py 407-433).
Чистая функция: время t_ms и состояние st приходят снаружи.
cands отсортированы scan (calm первыми). geom — замороженный луч или None.
st на один заброс: out=None, off=False, outside=0.
"""
from app import ray


def pick(cands, geom, reg, t_ms, st, give_ms=1200.0):
    r = None
    if cands:
        if geom and not st["off"]:
            g = geom
            ins = [c for c in cands
                   if ray.inside(reg["left"] + int(c["cx"]),
                                 reg["top"] + int(c["by"]),
                                 g["cx"], g["cy"], g["ux"], g["uy"],
                                 g["d0"], g["d1"], g["width"])]
            if ins:
                r = ins[0]
                st["out"] = None
            else:
                if st["out"] is None:
                    st["out"] = t_ms
                st["outside"] = st.get("outside", 0) + 1
                if t_ms - st["out"] >= give_ms:
                    st["off"] = True
                    r = cands[0]
        else:
            r = cands[0]
    return r
