# -*- coding: utf-8 -*-
"""Synthetisiert die komplette Geräuschspur des Films (keine fremden Samples, alles prozedural).

Aufruf mit Blenders Python (hat numpy):
  "C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" produktion/ton/sounddesign.py
Ergebnis: produktion/ton/geraeusche.wav (48 kHz, 16 bit, Stereo)
"""
import os, wave
import numpy as np

SR = 48000
FPS = 24
F_END = 1488
DUR = F_END / FPS + 0.5
N = int(DUR * SR)
rng = np.random.default_rng(2026)
mix = np.zeros((N, 2), dtype=np.float64)


def sec(frame):
    return (frame - 1) / FPS


def tt(d):
    return np.arange(int(d * SR)) / SR


def noise(d):
    return rng.standard_normal(int(d * SR))


def band(x, lo, hi, slope=None):
    """Bandpass per FFT (weiche Flanken)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    lo_resp = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) if lo > 0 else 1
    hi_resp = 1 / (1 + (f / hi) ** 4) if hi else 1
    resp = lo_resp * hi_resp
    if slope:
        resp = resp * (np.maximum(f, 20) / 1000.0) ** slope
    return np.fft.irfft(X * resp, len(x))


def norm(x, peak=1.0):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * peak


def env_exp(d, decay):
    t = tt(d)
    return np.exp(-t / decay)


def env_ar(d, a, r):
    t = tt(d)
    e = np.minimum(1, t / max(a, 1e-4))
    e *= np.where(t > d - r, np.clip((d - t) / r, 0, 1), 1)
    return e


def place(x, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR)
    if i0 >= N:
        return
    x = x[: N - i0]
    l = np.cos((pan + 1) * np.pi / 4)
    r = np.sin((pan + 1) * np.pi / 4)
    mix[i0:i0 + len(x), 0] += x * gain * l
    mix[i0:i0 + len(x), 1] += x * gain * r


# ------------------------------------------------------------------ Klangbausteine
def wind(d, bright=1.0):
    x = band(noise(d), 120, 1400 * bright, slope=-0.6)
    t = tt(d)
    mod = 0.55 + 0.25 * np.sin(2 * np.pi * 0.11 * t + 1) + 0.2 * np.sin(2 * np.pi * 0.23 * t + 2.3)
    whistle = band(noise(d), 650, 900) * (0.3 + 0.3 * np.sin(2 * np.pi * 0.07 * t))
    return norm(x * mod + 0.4 * whistle)


def bell(freq, decay=0.35):
    d = decay * 5
    t = tt(d)
    y = np.zeros_like(t)
    for ratio, amp in ((1.0, 1.0), (2.01, 0.55), (2.76, 0.4), (5.4, 0.22), (8.93, 0.1)):
        y += amp * np.sin(2 * np.pi * freq * ratio * t + rng.uniform(0, 6)) * np.exp(-t / (decay / ratio ** 0.3))
    click = band(noise(0.01), 3000, 9000) * env_exp(0.01, 0.002)
    y[: len(click)] += 0.6 * click
    return norm(y)


def jingle(d, rate=18, base=2200):
    out = np.zeros(int(d * SR) + SR)
    n = int(d * rate)
    for k in range(n):
        t0 = rng.uniform(0, d)
        b = bell(base * rng.uniform(0.8, 1.35), decay=rng.uniform(0.12, 0.28))
        i0 = int(t0 * SR)
        out[i0:i0 + len(b)] += b[: len(out) - i0] * rng.uniform(0.3, 1.0)
    return norm(out)


def pop():
    d = 0.35
    t = tt(d)
    f = 380 * np.exp(-t * 18) + 70
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * env_exp(d, 0.07)
    y += 0.6 * band(noise(d), 80, 900) * env_exp(d, 0.03)
    return norm(y)


def whistle(d):
    t = tt(d)
    f = 1900 - 900 * (t / d) + 25 * np.sin(2 * np.pi * 7 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    a = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7
    return norm(np.sin(ph) * a + 0.15 * band(noise(d), 1500, 4000) * a)


def puff(d=0.8, lo=60, hi=500):
    y = band(noise(d), lo, hi) * env_exp(d, d / 5)
    y += 0.5 * band(noise(d), 800, 3000) * env_exp(d, d / 8)
    return norm(y)


def thud(f0=95, d=0.45):
    t = tt(d)
    f = f0 * (0.45 + 0.55 * np.exp(-t * 10))
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * env_exp(d, d / 4)
    y += 0.4 * band(noise(d), 40, 400) * env_exp(d, d / 10)
    return norm(y)


def crack():
    d = 0.6
    y = np.zeros(int(d * SR))
    for k in range(9):
        i0 = int(rng.uniform(0, 0.18) * SR)
        c = band(noise(0.04), 1200, 6000) * env_exp(0.04, 0.006)
        y[i0:i0 + len(c)] += c * rng.uniform(0.4, 1.0)
    t = tt(d)
    f = 170 - 60 * t / d + 20 * rng.standard_normal(len(t)).cumsum() / SR
    creak = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * env_ar(d, 0.05, 0.3) * 0.25
    return norm(y + band(creak, 100, 2500))


def slide(d):
    t = tt(d)
    y = band(noise(d), 700, 5000, slope=-0.3) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.8
    return norm(y)


def rumble(d):
    t = tt(d)
    y = band(noise(d), 25, 180) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.2 * t) ** 2)
    for k in range(int(d * 6)):
        i0 = int(rng.uniform(0, d - 0.3) * SR)
        b = thud(rng.uniform(70, 120), 0.25)
        y[i0:i0 + len(b)] += 0.6 * b[: len(y) - i0]
        s = band(noise(0.15), 1500, 5000) * env_exp(0.15, 0.04)
        y[i0:i0 + len(s)] += 0.25 * s[: len(y) - i0]
    return norm(y)


def crackle(d, rate=14):
    y = 0.15 * band(noise(d), 80, 600)
    for k in range(int(d * rate)):
        i0 = int(rng.uniform(0, d - 0.05) * SR)
        c = band(noise(0.03), 900, 7000) * env_exp(0.03, rng.uniform(0.002, 0.008))
        y[i0:i0 + len(c)] += c * rng.uniform(0.2, 1.0)
    return norm(y)


def rustle(d):
    t = tt(d)
    am = np.abs(band(noise(d), 2, 18))
    return norm(band(noise(d), 2000, 9000) * norm(am))


def step():
    return norm(thud(130, 0.12) + 0.3 * band(noise(0.12), 500, 3000) * env_exp(0.12, 0.02))


def ratchet(d, interval=0.055):
    y = np.zeros(int(d * SR))
    t = 0.0
    while t < d - 0.02:
        c = np.sin(2 * np.pi * 3200 * tt(0.012)) * env_exp(0.012, 0.0025)
        i0 = int(t * SR)
        y[i0:i0 + len(c)] += c
        t += interval * rng.uniform(0.85, 1.15)
    return norm(y)


def heartbeat(d):
    y = np.zeros(int(d * SR))
    t = 0.0
    while t < d - 0.4:
        for off, g in ((0, 1.0), (0.16, 0.7)):
            b = thud(55, 0.2)
            i0 = int((t + off) * SR)
            y[i0:i0 + len(b)] += g * b[: len(y) - i0]
        t += 0.55
    return norm(y)


def engine(d):
    t = tt(d)
    f = 48 + 6 * np.sin(2 * np.pi * 0.5 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    saw = 2 * ((ph / (2 * np.pi)) % 1) - 1
    y = band(saw, 30, 600) * (0.8 + 0.2 * np.sin(2 * np.pi * 9 * t))
    y += 0.3 * band(noise(d), 300, 2500)
    return norm(y * env_ar(d, 0.6, 1.2))


def boing():
    d = 0.6
    t = tt(d)
    f = 260 + 220 * np.exp(-t * 6) * np.sin(2 * np.pi * 11 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return norm(np.sin(ph) * env_exp(d, 0.18))


def hammer():
    d = 0.35
    t = tt(d)
    y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / dc) for f, a, dc in ((1250, 1.0, 0.09), (2730, 0.6, 0.06), (4170, 0.35, 0.04)))
    y += 0.8 * thud(160, 0.12)[: len(t)] if len(thud(160, 0.12)) >= len(t) else 0
    y[: int(0.12 * SR)] += 0.8 * thud(160, 0.12)[: int(0.12 * SR)]
    return norm(y)


def tick():
    c = np.sin(2 * np.pi * 4200 * tt(0.008)) * env_exp(0.008, 0.0015)
    return norm(c + 0.3 * band(noise(0.008), 2000, 8000))


def whoosh(d, up=True):
    t = tt(d)
    lo = np.linspace(300, 1500, len(t)) if up else np.linspace(1500, 300, len(t))
    y = band(noise(d), 300, 3000) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
    return norm(y)


def roomtone(d):
    t = tt(d)
    return norm(band(noise(d), 30, 300, slope=-1.0) + 0.05 * np.sin(2 * np.pi * 50 * t))


# ------------------------------------------------------------------ Spuren nach Drehbuch
# Raumton und Uhr in der Vitrine
place(roomtone(5.2), 0.0, 0.05)
place(roomtone(5.0), sec(1369), 0.05)
for k in range(5):
    place(tick(), 0.4 + k * 1.0, 0.18, -0.3)
for k in range(5):
    place(tick(), sec(1369) + 0.6 + k * 1.0, 0.16, -0.3)
# Winterwind: draußen voll, in der Stube gedämpft
W1 = wind(58.0)
t_all = np.arange(len(W1)) / SR + 4.0
gain = np.ones_like(t_all) * 0.22
inside = (t_all >= sec(649)) & (t_all < sec(1033))
gain[inside] = 0.05
gain *= np.clip((t_all - 4.0) / 1.5, 0, 1)
gain *= np.clip((sec(1440) - t_all) / 2.5, 0, 1)
place(W1 * gain, 4.0, 1.0)
# Schlittenglöckchen
place(jingle(6.0, rate=22), sec(121), 0.25, -0.5)
place(jingle(4.0, rate=10), sec(265), 0.06, 0.3)
place(jingle(1.0, rate=40, base=2600), sec(470), 0.3, 0.0)
place(jingle(0.8, rate=35, base=2400), sec(600), 0.3, 0.2)
place(jingle(4.0, rate=26), sec(1225), 0.3, 0.4)
place(jingle(2.0, rate=8), sec(1321), 0.05, 0.6)
# Flak
place(ratchet(3.8), sec(265), 0.28, -0.2)
place(heartbeat(2.4), sec(361), 0.45, 0.0)
place(pop(), sec(430), 0.75, -0.1)
place(pop(), sec(430) + 0.09, 0.7, 0.1)
place(whistle(1.6), sec(431), 0.16, 0.2)
# Treffer
place(puff(1.2, 50, 600), sec(470), 0.85, 0.0)
place(whoosh(1.6), sec(472), 0.25, -0.2)
# Absturz
place(whoosh(1.2, up=False), sec(560), 0.3, 0.3)
place(thud(70, 0.8), sec(600), 0.95, 0.0)
place(crack(), sec(600), 0.55, 0.1)
place(slide(1.8), sec(603), 0.3, 0.4)
place(whoosh(0.8, up=False), sec(614), 0.25, -0.2)
place(puff(0.6, 100, 900), sec(626), 0.35, 0.0)
# Kaminschacht und Stube
place(rumble(2.0), sec(655), 0.6, 0.0)
place(thud(85, 0.5), sec(706), 0.9, 0.0)
place(puff(0.9, 60, 700), sec(704), 0.35, 0.0)
place(crackle(14.0), sec(700), 0.18, 0.15)
for f in list(range(781, 815, 6)) + list(range(901, 936, 6)):
    place(step(), sec(f), 0.25, 0.0)
place(rustle(1.0), sec(845), 0.3, -0.2)
place(rustle(0.9), sec(872), 0.28, -0.2)
place(rumble(3.0) * 0.6, sec(960), 0.4, 0.0)
place(ratchet(2.5, interval=0.18), sec(965), 0.1, 0.0)
# Pannenhilfe, Elfen, Reparatur
place(engine(3.4), sec(1036), 0.4, 0.5)
place(slide(2.2) * 0.5, sec(1040), 0.2, 0.5)
for k in range(2):
    place(boing(), sec(1096 + 6 * k), 0.45, 0.3)
    place(boing(), sec(1196 + 4 * k), 0.4, 0.3)
for k, f in enumerate(range(1126, 1190, 5)):
    place(hammer(), sec(f) + rng.uniform(0, 0.03), 0.3 if k % 2 else 0.22, -0.1 + 0.2 * (k % 2))
place(ratchet(1.2), sec(1160), 0.15, 0.3)
place(pop(), sec(1168), 0.4, 0.0)
place(puff(0.6, 100, 900), sec(1150), 0.25, 0.0)
# Abflug und Karma
place(whoosh(2.0), sec(1228), 0.35, 0.3)
place(puff(1.0, 40, 400), sec(1338), 0.9, 0.0)
place(thud(60, 0.6), sec(1338), 0.7, 0.0)

# ------------------------------------------------------------------ Master
out = np.tanh(mix * 1.2)
out = out / (np.max(np.abs(out)) + 1e-9) * 0.89
fade = int(0.3 * SR)
out[:fade] *= np.linspace(0, 1, fade)[:, None]
out[-fade:] *= np.linspace(1, 0, fade)[:, None]
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "geraeusche.wav")
with wave.open(path, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((out * 32767).astype(np.int16).tobytes())
print("Geräuschspur:", path, f"{len(out) / SR:.1f}s")
