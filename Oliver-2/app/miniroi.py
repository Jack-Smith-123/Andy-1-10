"""OLIVER-MINI-ROI v1: рамка МИНИ из preview.mini_roi -> регион захвата."""
box = lambda r, reg: dict(
left=reg["left"] + int(r.get("x0", 0.0) * reg["width"]),
top=reg["top"] + int(r.get("y0", 0.0) * reg["height"]),
width=max(64, int((r.get("x1", 1.0) - r.get("x0", 0.0)) * reg["width"])),
height=max(64, int((r.get("y1", 1.0) - r.get("y0", 0.0)) * reg["height"])))
