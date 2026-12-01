"""OLIVER-MINI-PHYS v4: калибровка В ЗАМКНУТОМ контуре + мёртвое время.
Параметры ищутся так, чтобы сим воспроизвёл замеренные тормоз/выбег/med/out.
Сетка печатается ТОЛЬКО если валидация сошлась."""
import glob
import json
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from brain.mini_ctrl import MiniCtrl

HUMAN = "20261202_031911.jsonl"

def q(a, p):
                s = sorted(a)
                return s[min(len(s) - 1, int(len(s) * p))] if s else 0.0

def mean(a):
                return sum(a) / len(a) if a else 0.0

def real(rows):
                d = dict(oL=[], oR=[], tL=[], tR=[], offs=[], ex=[], B={"inR": [], "inL": [], "outL": []})
                for i in range(1, len(rows)):
                                a, b = rows[i - 1], rows[i]
                                dt = b.get("dt")
                                if not dt:
                                                continue
                                if a.get("prog") is not None and b.get("prog") is not None and b.get("off") is not None:
                                                o = b["off"]
                                                k = "outL" if o < -1.0 else ("inL" if o < 0.0 else "inR")
                                                d["B"][k].append((b["prog"] - a["prog"]) / (dt / 1000.0))
                                c0, c1, o0 = a.get("cmd"), b.get("cmd"), b.get("off")
                                if c0 == c1 or o0 is None or c1 not in ("hold", "release"):
                                                continue
                                t0 = b.get("t") or 0.0
                                seq = [r["off"] for r in rows[i:] if r.get("off") is not None and (r.get("t") or 0.0) - t0 <= 1500]
                                if not seq:
                                                continue
                                if c1 == "hold":
                                                d["tL"].append(o0)
                                                d["oL"].append(o0 - min(seq))
                                else:
                                                d["tR"].append(o0)
                                                d["oR"].append(max(seq) - o0)
                d["offs"] = [r["off"] for r in rows if r.get("off") is not None]
                cur = None
                for r in rows:
                                o = r.get("off")
                                if o is not None and o < -1.0:
                                                cur = o if cur is None else min(cur, o)
                                elif cur is not None:
                                                d["ex"].append(-cur); cur = None
                if cur is not None:
                                d["ex"].append(-cur)
                return d

def merge(ds):
                D = dict(oL=[], oR=[], tL=[], tR=[], offs=[], ex=[], B={"inR": [], "inL": [], "outL": []})
                for d in ds:
                                for k in ("oL", "oR", "tL", "tR", "offs", "ex"):
                                                D[k] += d[k]
                                for k in D["B"]:
                                                D["B"][k] += d["B"][k]
                return D

def targets(D, neps):
                so = sorted(D["offs"]); n = len(so)
                return dict(med=q(so, 0.5), out=1.0 * sum(1 for x in so if abs(x) > 1) / n,
                                                                left=1.0 * sum(1 for x in so if x < 0) / n, br=q(D["oL"], 0.5), ov=q(D["oR"], 0.5),
                                                                tL=q(D["tL"], 0.5), tR=q(D["tR"], 0.5),
                                                                exn=len(D["ex"]) / max(1, neps), dep=q(D["ex"], 0.5) or 1.0)

def sim(P, seed, shift, la, dt_ms, dur, grow):
                ctrl = MiniCtrl(dict(band=0.35, lookahead_ms=la, hold_dir=1))
                dt = dt_ms / 1000.0
                lag = int(round(P.get("dead", 0.0) / dt))
                x = 0.0; v = 0.0; prog = 0.16; t = 0.0
                hist = []; prev = "release"; sw = []
                offs = []; n = out = left = 0
                while t < dur:
                                m = dict(zone=(-1.0, 1.0), zw=2.0, marker=dict(x=x, y=0.0, n=40, w=8),
                                                                    inside=(-1.0 <= x <= 1.0), off=x - shift, prog=prog)
                                ctrl.feed(t * 1000.0, m)
                                hist.append(ctrl.cmd)
                                c = hist[max(0, len(hist) - 1 - lag)]
                                if c != prev:
                                                sw.append((n, c, x)); prev = c
                                tgt = P["vH"] if c == "hold" else -P["vR"]
                                tau = P["tH"] if c == "hold" else P["tR"]
                                v += (tgt - v) * min(1.0, dt / tau)
                                x += v * dt
                                if grow:
                                                rate = P["rR"] if 0.0 <= x <= 1.0 else (P["rL"] if -1.0 <= x < 0.0 else P["rO"])
                                                prog = max(0.0, min(1.0, prog + rate * dt))
                                n += 1; out += (abs(x) > 1.0); left += (x < 0.0); offs.append(x)
                                if grow and prog >= 0.95:
                                                break
                                t += dt
                k = max(1, int(1.5 / dt)); oL = []; oR = []
                for i, c, x0 in sw:
                                post = offs[i:i + k]
                                if not post:
                                                continue
                                if c == "hold":
                                                oL.append(x0 - min(post))
                                else:
                                                oR.append(max(post) - x0)
                ex = []; cur = None
                for o in offs:
                                if o < -1.0:
                                                cur = o if cur is None else min(cur, o)
                                elif cur is not None:
                                                ex.append(-cur); cur = None
                if cur is not None:
                                ex.append(-cur)
                return dict(med=q(offs, 0.5), out=out / n, left=left / n, br=q(oL, 0.5), ov=q(oR, 0.5),
                                                                exn=len(ex), dep=q(ex, 0.5), win=1 if (grow and prog >= 0.95) else 0)

def measure(P, shift, la, dt, n, dur, grow, base=0):
                rs = [sim(P, base + i, shift, la, dt, dur, grow) for i in range(n)]
                return {k: mean([r[k] for r in rs]) for k in rs[0]}

def score(m, R):
                return (abs(m["br"] - R["br"]) / max(0.1, R["br"]) + abs(m["ov"] - R["ov"]) / max(0.1, R["ov"])
                                                + abs(m["med"] - R["med"]) / 0.5 + abs(m["out"] - R["out"]) / 0.10
                                                + abs(m["dep"] - R["dep"]) / 0.5)

def main():
                G = {"caught": [], "lost": []}
                GP = {"caught": [], "lost": []}
                dts = []
                for f in sorted(glob.glob("logs/mini/*.jsonl")):
                                rows = [json.loads(l) for l in open(f) if l.strip()]
                                pr = [r["prog"] for r in rows if r.get("prog") is not None]
                                if len(rows) < 50 or not pr:
                                                continue
                                g = "caught" if max(pr) >= 0.90 else "lost"
                                d = real(rows)
                                G[g].append(d)
                                if os.path.basename(f) != HUMAN:
                                                GP[g].append(d)
                                dts += [r["dt"] for r in rows if r.get("dt")]
                dt = q(dts, 0.5) or 35.0
                print("dt %.0f ms | caught %d | lost %d | физика без human: %d/%d" % (dt, len(G["caught"]), len(G["lost"]), len(GP["caught"]), len(GP["lost"])))
                Ps = {}
                for name in ("caught", "lost"):
                                Dg = merge(G[name]); Dp = merge(GP[name])
                                R = targets(Dp, len(GP[name]))
                                print("=== %s: калибровка в замкнутом контуре (цель med %+.2f out %.0f%% тормоз %.2f выбег %.2f) ===" % (name, R["med"], 100 * R["out"], R["br"], R["ov"]))
                                best = None
                                for vH in (0.8, 1.4, 2.2):
                                                for vR in (1.0, 1.8, 2.8):
                                                                for tH in (0.35, 0.8, 1.5):
                                                                                for tR in (0.25, 0.6, 1.1):
                                                                                                for dead in (0.0, 0.20):
                                                                                                                P = dict(vH=vH, vR=vR, tH=tH, tR=tR, dead=dead, rR=0.0, rL=0.0, rO=0.0)
                                                                                                                m = measure(P, 0.0, 120, dt, 5, 20.0, False)
                                                                                                                s = score(m, R)
                                                                                                                if best is None or s < best[0]:
                                                                                                                                best = (s, P, m)
                                s, P, m = best
                                P["rR"] = mean(Dg["B"]["inR"]); P["rL"] = mean(Dg["B"]["inL"]); P["rO"] = mean(Dg["B"]["outL"])
                                Ps[name] = (P, R)
                                print("  ЛУЧШЕЕ: vH %.2f vR %.2f tauH %.2f tauR %.2f dead %.0f мс | ошибка %.2f" % (P["vH"], P["vR"], P["tH"], P["tR"], 1000 * P["dead"], s))
                                print("  ТАБЛИЦА из замеров (сдвиг -> min/max off):")
                                for S in (0.0, 0.15, 0.30, 0.45):
                                                mn = R["tL"] + S - R["br"]; mx = R["tR"] + S + R["ov"]
                                                print("    %+.2f -> min %+.2f max %+.2f %s" % (S, mn, mx, "ВНЕ ЗОНЫ" if (mn < -1 or mx > 1) else "в зоне"))
                print("=== ВАЛИДАЦИЯ baseline (shift 0, la 120) ===")
                ok = True
                for name in ("caught", "lost"):
                                P, R = Ps[name]
                                m = measure(P, 0.0, 120, dt, 30, 45.0, True, base=500)
                                print("%s РЕАЛ: med %+.2f out %.0f%% тормоз %.2f выбег %.2f выл/эп %.1f глуб %.2f" % (name, R["med"], 100 * R["out"], R["br"], R["ov"], R["exn"], R["dep"]))
                                print("%s СИМ : med %+.2f out %.0f%% тормоз %.2f выбег %.2f выл/эп %.1f глуб %.2f | win %.0f%%" % (name, m["med"], 100 * m["out"], m["br"], m["ov"], m["exn"], m["dep"], 100 * m["win"]))
                                good = abs(m["out"] - R["out"]) <= 0.08 and abs(m["med"] - R["med"]) <= 0.20 and abs(m["br"] - R["br"]) <= 0.20
                                print("   вердикт: %s" % ("СОШЛОСЬ" if good else "НЕ СОШЛОСЬ"))
                                ok = ok and good
                if not ok:
                                print("ВАЛИДАЦИЯ НЕ ПРОШЛА — сетку не печатаю")
                                print("MINI-PHYS_V4_HOLD")
                                return
                print("=== СЕТКА win% / out% (N=20) ===")
                for name in ("caught", "lost"):
                                P = Ps[name][0]
                                print("--- %s ---" % name)
                                print("shift|la " + " ".join("%8d" % la for la in (120, 300, 450, 600, 800)))
                                for shift in (0.0, 0.15, 0.30, 0.45, 0.60):
                                                cells = []
                                                for la in (120, 300, 450, 600, 800):
                                                                m = measure(P, shift, la, dt, 20, 45.0, True, base=1000)
                                                                cells.append("%3.0f/%3.0f" % (100 * m["win"], 100 * m["out"]))
                                                print("  %+.2f   " % shift + " ".join("%8s" % c for c in cells))
                print("MINI-PHYS_V4_OK")

if __name__ == "__main__":
                main()
