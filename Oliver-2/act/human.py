"""OLIVER-ACT-HUMAN v6 — генератор человеческих таймингов и смещений.
Чистый модуль: без Tk, без X11, без часов. Случайности через self.rng (seed можно).
Джиттер: заброс, подсечка, мини-игра; дрейф курсора на простое; БЛОК после
улова с WASD в двух вариантах (тап-пара и возврат долгом) против дрейфа персонажа.
"""
import math
import random


class Human:
    def __init__(self, p=None, seed=None):
        p = dict(p or {})
        self.rng = random.Random(seed)
        self.cast_hold_min = float(p.get("cast_hold_min_ms", 350.0))
        self.cast_hold_max = float(p.get("cast_hold_max_ms", 550.0))
        self.cast_jitter_px = float(p.get("cast_jitter_px", 8.0))
        self.strike_delay = tuple(p.get("strike_delay_ms", (260.0, 560.0)))
        self.strike_slow = tuple(p.get("strike_slow_ms", (650.0, 1100.0)))
        self.strike_slow_p = float(p.get("strike_slow_p", 0.15))
        self.strike_jitter_px = float(p.get("strike_jitter_px", 4.0))
        self.strike_tap = tuple(p.get("strike_tap_ms", (40.0, 90.0)))
        self.drift_radius = float(p.get("drift_radius_px", 10.0))
        self.still_s = tuple(p.get("still_s", (20.0, 90.0)))
        self.drift_ms = tuple(p.get("drift_ms", (250.0, 700.0)))
        # v5: мини-лаг 60-180мс (сим 200/200 уловов; гейт |off|<=0.6 и край=0 не тронуты)
        self.mini_lag = tuple(p.get("mini_lag_ms", (60.0, 180.0)))
        self.mini_safe_off = float(p.get("mini_safe_off", 0.6))
        self.joy_ms = tuple(p.get("joy_ms", (2600.0, 3600.0)))
        self.joy_tap = tuple(p.get("joy_tap_ms", (50.0, 80.0)))
        # BLOCK-JITTER v1: 0 = поведение как раньше
        self.block_tap_spread = float(p.get("block_tap_spread", 0.0))
        self.block_pause = tuple(p.get("block_pause_ms", (0.0, 0.0)))
        # BLOCK-ALWAYS v1: 0 = как раньше
        self.block_always_tap = float(p.get("block_always_tap", 0.0))
        # BLOCK-WAIT-SLEEP v6: 0 = как раньше
        self.block_wait_sleep = tuple(p.get("block_wait_sleep_ms", (0.0, 0.0)))
        # HOME-CURSOR v1: 0 = выкл
        self.home_cursor = tuple(p.get("home_cursor_px", (0.0, 0.0)))
        # HOME-CHAR v1: 0 = выкл, ось S/W
        self.home_char = tuple(p.get("home_char_ms", (0.0, 0.0)))
        self.char_w_factor = max(1.0, float(p.get("char_w_factor", 1.125)))
        self.char_pos = [0.0, 0.0]
        self.debt_ms = 0.0

    def cast_hold_ms(self):
        return self.rng.uniform(self.cast_hold_min, self.cast_hold_max)

    def jitter_point(self, base, radius):
        a = self.rng.uniform(0.0, 2.0 * math.pi)
        r = radius * math.sqrt(self.rng.random())
        return (base[0] + r * math.cos(a), base[1] + r * math.sin(a))

    def cast_point(self, home):
        return self.home_clamp(self.jitter_point(home, self.cast_jitter_px), home)

    def strike_delay_ms(self):
        if self.rng.random() < self.strike_slow_p:
            return self.rng.uniform(self.strike_slow[0], self.strike_slow[1])
        return self.rng.uniform(self.strike_delay[0], self.strike_delay[1])

    def strike_point(self, anchor):
        return self.jitter_point(anchor, self.strike_jitter_px)

    def strike_tap_ms(self):
        return self.rng.uniform(self.strike_tap[0], self.strike_tap[1])

    def next_drift(self):
        wait_s = self.rng.uniform(self.still_s[0], self.still_s[1])
        off = self.jitter_point((0.0, 0.0), self.drift_radius)
        dur = self.rng.uniform(self.drift_ms[0], self.drift_ms[1])
        return wait_s, off, dur

    def mini_delay_ms(self, off):
        if off is None or abs(off) > self.mini_safe_off:
            return 0.0
        return self.rng.uniform(self.mini_lag[0], self.mini_lag[1])

    def _tap_w(self, tap):
        if self.block_tap_spread <= 0:
            return tap
        d = self.rng.uniform(-self.block_tap_spread, self.block_tap_spread)
        return max(20.0, tap * (1.0 + d))

    def _pause(self):
        if self.block_pause[1] <= 0:
            return 0.0
        return self.rng.uniform(self.block_pause[0], self.block_pause[1])

    def joy_plan(self):
        d = self._joy_plan_raw()
        d["pause_ms"] = self._pause()
        d["actions"] = self.char_budget(d["actions"])
        return d

    def _joy_plan_raw(self):
        """wait = переждать БЛОК; tap_pair = S-сброс + сразу W-компенсация;
        debt_wait/debt_return = копим S-долг, гасим одним длинным W."""
        tap = self.rng.uniform(self.joy_tap[0], self.joy_tap[1])
        r = self.rng.random()
        if r < 0.34:
            if self.block_always_tap > 0:
                ws = self.block_wait_sleep if self.block_wait_sleep[1] > 0 else self.joy_ms
                return dict(mode="tap_wait",
                            actions=[("s", tap, 0.0),
                                     ("w", self._tap_w(tap), self.rng.uniform(400.0, 1200.0))],
                            sleep_ms=self.rng.uniform(ws[0], ws[1]))
            return dict(mode="wait", actions=[],
                        sleep_ms=self.rng.uniform(self.joy_ms[0], self.joy_ms[1]))
        if r < 0.67:
            # JOY-FIX v4: dolg ne stiraem, gasit tolko debt_return
            return dict(mode="tap_pair",
                        actions=[("s", tap, 0.0),
                                 ("w", self._tap_w(tap), self.rng.uniform(400.0, 1200.0))],
                        sleep_ms=self.rng.uniform(300.0, 700.0))
        self.debt_ms += tap
        if self.debt_ms >= 180.0:
            back = self.debt_ms * self.rng.uniform(1.05, 1.2)
            self.debt_ms = 0.0
            return dict(mode="debt_return",
                        actions=[("s", tap, 0.0),
                                 ("w", back, self.rng.uniform(800.0, 2500.0))],
                        sleep_ms=self.rng.uniform(400.0, 900.0))
        return dict(mode="debt_wait", actions=[("s", tap, 0.0)],
                    sleep_ms=self.rng.uniform(400.0, 900.0))

    def home_clamp(self, pt, home):
        hx, hy = self.home_cursor
        if hx <= 0 or hy <= 0:
            return pt
        dx = max(-hx, min(hx, pt[0] - home[0]))
        dy = max(-hy, min(hy, pt[1] - home[1]))
        return (home[0] + dx, home[1] + dy)

    def _char_room(self, key):
        hy = self.home_char[1]
        if key == "s":
            return max(0.0, hy - self.char_pos[1])
        return max(0.0, (hy + self.char_pos[1]) * self.char_w_factor)

    def char_budget(self, actions):
        if self.home_char[1] <= 0:
            return list(actions)
        out = []
        for (k, ms, wait_b) in actions:
            key = str(k).lower()
            if key not in ("s", "w"):
                out.append((k, ms, wait_b))
                continue
            room = self._char_room(key)
            if room < 20.0:
                key = "w" if key == "s" else "s"
                room = self._char_room(key)
            if room < 20.0:
                continue
            use = min(float(ms), room)
            if key == "s":
                self.char_pos[1] += use
            else:
                self.char_pos[1] -= use / self.char_w_factor
            out.append((key, use, wait_b))
        return out
