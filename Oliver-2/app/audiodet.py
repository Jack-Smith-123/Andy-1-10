"""Детектор звука клёва v3: каноническая база (Q5 + GAP + biggap)"""
import numpy as np

SR = 48000
Q = 5
W = int(SR * Q / 1000)
THR = 1395.0
GAP = 800
SPAN_MAX = 400
BIGGAP_MAX = 150

def detect_bite(raw):
    """Ищет серию коротких всплесков выше порога.
    Returns: (is_bite: bool, details: dict)
    """
    n = len(raw) // W
    if n == 0:
        return False, {"n_bursts": 0, "span_ms": 0, "biggap_ms": 0, "peak_rms": 0.0}
    
    a = raw[:n * W].astype(np.float64).reshape(n, W)
    env = np.sqrt((a * a).mean(axis=1))
    
    loud = env > THR
    bursts = []
    i = 0
    while i < n:
        if loud[i]:
            j = i
            while j + 1 < n and loud[j + 1]:
                j += 1
            bursts.append((i * Q, (j + 1) * Q))
            i = j + 1
        else:
            i += 1
            
    if not bursts:
        return False, {"n_bursts": 0, "span_ms": 0, "biggap_ms": 0, "peak_rms": float(env.max())}
        
    # Группировка в серии (GAP <= 800 мс)
    groups = []
    cur = [bursts[0]]
    for b in bursts[1:]:
        if b[0] - cur[-1][1] <= GAP:
            cur.append(b)
        else:
            groups.append(cur)
            cur = [b]
    groups.append(cur)
    
    # Ищем лучшую серию (с максимальным пиком)
    best_group = None
    best_peak = 0.0
    for g in groups:
        start_idx = g[0][0] // Q
        end_idx = g[-1][1] // Q
        pk = float(env[start_idx:end_idx].max())
        if pk > best_peak:
            best_peak = pk
            best_group = g
            
    if best_group is None:
        return False, {"n_bursts": 0, "span_ms": 0, "biggap_ms": 0, "peak_rms": best_peak}
        
    span_ms = best_group[-1][1] - best_group[0][0]
    gaps = [best_group[k+1][0] - best_group[k][1] for k in range(len(best_group)-1)]
    biggap_ms = max(gaps) if gaps else 0
    
    is_bite = (span_ms < SPAN_MAX) and (biggap_ms <= BIGGAP_MAX) and (best_peak >= THR)
    
    return is_bite, {
        "n_bursts": len(best_group),
        "span_ms": span_ms,
        "biggap_ms": biggap_ms,
        "peak_rms": best_peak
    }
