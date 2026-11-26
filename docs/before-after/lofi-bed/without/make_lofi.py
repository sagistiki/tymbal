#!/usr/bin/env python3
"""Calm lo-fi bed for a 25 s product demo with voice-over.

Everything is synthesized here (numpy/scipy); nothing is sampled or downloaded.
Output: lofi.wav (stereo, 48 kHz, 24-bit, exactly 25.000 s) and lofi.mp3.

Shape: 76.8 BPM, so one bar is 3.125 s and 8 bars are exactly 25 s.
  bar 1      keys + bass, light hats coming in
  bars 2-7   full groove (soft kick, brushed snare, swung hats)
  bar 8      last chord rings out and fades
Mixed to stay out of a voice's way: mellow keys, no busy lead, a gentle dip
around 2.5 kHz, highs rolled off.
"""
import os
import re
import subprocess

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
DUR = 25.0
N = int(SR * DUR)
BPM = 76.8
BEAT = 60.0 / BPM
BAR = 4 * BEAT
TARGET_LUFS = -18.0
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def bt(bar, beat):
    """Bar/beat (0-based) to seconds, with swing on the off-beats."""
    frac = beat % 1.0
    sw = 0.0
    if abs(frac - 0.5) < 1e-6:
        sw = 0.075 * BEAT
    elif abs(frac - 0.75) < 1e-6:
        sw = 0.04 * BEAT
    return bar * BAR + beat * BEAT + sw


def add(buf, x, t0, gain=1.0, pan=0.0):
    i = int(round(t0 * SR))
    if i >= N or i < 0:
        return
    x = x[: N - i]
    a = (pan + 1) * np.pi / 4
    buf[i:i + len(x), 0] += x * gain * np.cos(a)
    buf[i:i + len(x), 1] += x * gain * np.sin(a)


def bp(lo, hi, order=2):
    return signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")


def lp(fc, order=2):
    return signal.butter(order, fc, btype="low", fs=SR, output="sos")


def hp(fc, order=2):
    return signal.butter(order, fc, btype="high", fs=SR, output="sos")


def peaking(f0, gain_db, q):
    a = 10 ** (gain_db / 40)
    w = 2 * np.pi * f0 / SR
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * a, -2 * np.cos(w), 1 - al * a])
    d = np.array([1 + al / a, -2 * np.cos(w), 1 - al / a])
    return b / d[0], d / d[0]


# ---------------------------------------------------------------- voices
def ep(m, dur, vel=0.8):
    """Soft electric piano: 2-operator FM with a decaying index."""
    f = mtof(m)
    n = int((dur + 0.3) * SR)
    t = np.arange(n) / SR
    idx = (0.5 + 1.5 * vel) * np.exp(-t / 0.35) + 0.22
    y = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    y += 0.10 * vel * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.09)  # tine
    env = np.exp(-t / (2.4 * (220.0 / f) ** 0.35))
    env *= np.minimum(1.0, t / 0.005)
    rel = np.clip((t - dur) / 0.25, 0, 1)
    env *= 0.5 * (1 + np.cos(np.pi * rel))
    return y * env * vel * (220.0 / f) ** 0.25


def bass(m, dur, vel=0.8):
    f = mtof(m)
    n = int((dur + 0.1) * SR)
    t = np.arange(n) / SR
    y = np.sin(2 * np.pi * f * t)
    y += 0.7 * np.sin(2 * np.pi * 2 * f * t) * (0.5 + 0.5 * np.exp(-t / 0.35))
    y += 0.25 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.3)
    env = np.minimum(1.0, t / 0.012) * (0.7 + 0.3 * np.exp(-t / 0.25))
    rel = np.clip((t - dur) / 0.1, 0, 1)
    env *= 0.5 * (1 + np.cos(np.pi * rel))
    return np.tanh(1.4 * y * env) * vel


def kick(vel=1.0):
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    f = 47 + 75 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-t / 0.15)
    y += 0.15 * rng.standard_normal(n) * np.exp(-t / 0.004)
    y *= np.minimum(1.0, t / 0.001)
    return signal.sosfilt(lp(2500), y) * vel


def snare(vel=1.0):
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    nz = signal.sosfilt(bp(700, 3600), rng.standard_normal(n))
    y = nz * (0.7 * np.exp(-t / 0.075) + 0.3 * np.exp(-t / 0.02))
    y += 0.5 * np.sin(2 * np.pi * 186 * t) * np.exp(-t / 0.05)
    return y * np.minimum(1.0, t / 0.002) * vel


def hat(vel=1.0):
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    y = signal.sosfilt(hp(5200, 4), rng.standard_normal(n))
    return y * np.exp(-t / 0.018) * np.minimum(1.0, t / 0.001) * vel


# ---------------------------------------------------------------- score
# ii - V - I - vi in C major, rootless voicings (bass plays the root)
PROG = [
    (38, [53, 57, 60, 64]),  # Dm9
    (43, [53, 57, 59, 64]),  # G13
    (36, [52, 55, 59, 62]),  # Cmaj9
    (33, [55, 59, 60, 64]),  # Am9
    (38, [53, 57, 60, 64]),  # Dm9
    (43, [53, 57, 59, 64]),  # G13
    (36, [52, 55, 59, 62]),  # Cmaj9
]
FINAL = (36, [52, 55, 59, 62, 67])  # Cmaj9, rings out

keys = np.zeros((N, 2))
lead = np.zeros((N, 2))
bass_bus = np.zeros((N, 2))
drums = np.zeros((N, 2))
kick_times = []


def chord(notes, t0, dur, vel):
    for k, m in enumerate(notes):
        tt = t0 + 0.014 * k + rng.uniform(-0.004, 0.004)
        add(keys, ep(m, dur, vel * rng.uniform(0.88, 1.0)), max(tt, 0), 0.16,
            pan=-0.35 + 0.7 * k / max(1, len(notes) - 1))


for b, (root, notes) in enumerate(PROG):
    chord(notes, bt(b, 0), 1.9 * BEAT, 0.80)
    chord(notes, bt(b, 2.5), 1.35 * BEAT, 0.62)
    add(bass_bus, bass(root, 1.8 * BEAT, 0.85), bt(b, 0), 0.17)
    add(bass_bus, bass(root, 1.2 * BEAT, 0.70), bt(b, 2.5), 0.17)

chord(FINAL[1], bt(7, 0), 3.0, 0.78)
add(bass_bus, bass(FINAL[0], 2.4, 0.8), bt(7, 0), 0.17)

# A few quiet answering notes; sparse on purpose so the voice stays in front.
MELODY = [  # bar, beat, midi, beats long
    (1, 2.5, 69, 0.9), (1, 3.5, 71, 0.6),
    (2, 1.0, 74, 2.0),
    (3, 2.5, 72, 0.9), (3, 3.5, 69, 0.7),
    (5, 1.5, 76, 0.9), (5, 2.5, 74, 0.9), (5, 3.5, 71, 0.6),
    (6, 1.0, 72, 1.0), (6, 2.5, 67, 1.5),
]
for bar, beat, m, ln in MELODY:
    x = ep(m, ln * BEAT, 0.55)
    t0 = bt(bar, beat) + rng.uniform(0.0, 0.012)
    add(lead, x, t0, 0.13, pan=0.15)
    add(lead, x, t0 + 0.75 * BEAT, 0.045, pan=-0.45)   # dotted-eighth echo
    add(lead, x, t0 + 1.5 * BEAT, 0.018, pan=0.5)

# Drums: hats creep in during bar 1, full groove bars 2-7, one soft kick on the last chord.
for b in range(7):
    full = b >= 1
    if full:
        kpat = [0, 2.5] if b % 2 else [0, 1.75, 2.5]
        if b == 6:
            kpat = [0, 1.75]
        for kb in kpat:
            t0 = bt(b, kb)
            kick_times.append(t0)
            add(drums, kick(0.9 if kb == 0 else 0.72), t0, 0.36)
        for sb in (1, 3):
            add(drums, snare(rng.uniform(0.85, 1.0)), bt(b, sb) + 0.006, 0.26, pan=-0.1)
    for h in np.arange(0, 4, 0.5):
        if not full and h < 2:
            continue
        v = (0.6 if h % 1 == 0 else 0.36) * rng.uniform(0.8, 1.0)
        if not full:
            v *= 0.6
        add(drums, hat(v), bt(b, h) + rng.uniform(-0.004, 0.006), 0.22, pan=0.25)
kick_times.append(bt(7, 0))
add(drums, kick(0.7), bt(7, 0), 0.32)

drums = signal.sosfilt(lp(6500), np.tanh(1.3 * drums) / 1.3, axis=0)

# ---------------------------------------------------------------- keys bus
kb = keys + lead
t = np.arange(N) / SR

# stereo tremolo (suitcase-style), then tape wow and flutter
trem = 0.16 * np.sin(2 * np.pi * (4 / BEAT) * t)   # 16th-note rate, 5.12 Hz
kb[:, 0] *= 1 + trem
kb[:, 1] *= 1 - trem
wow = 0.00060 * np.sin(2 * np.pi * 0.47 * t) + 0.000012 * np.sin(2 * np.pi * 6.3 * t + 1.0)
src = np.clip(t - 0.0007 - wow, 0, DUR) * SR
for c in range(2):
    kb[:, c] = np.interp(src, np.arange(N), kb[:, c])

# small dark room
irn = int(1.4 * SR)
it = np.arange(irn) / SR
ir = rng.standard_normal((irn, 2)) * np.exp(-it / 0.32)[:, None]
ir = signal.sosfilt(bp(300, 4200), ir, axis=0)
ir /= np.sqrt((ir ** 2).sum(axis=0))
pre = int(0.022 * SR)
send = kb + 0.5 * drums * np.array([1.0, 1.0])
wet = np.zeros((N, 2))
for c in range(2):
    w = signal.fftconvolve(send[:, c], ir[:, c])[: N - pre]
    wet[pre:, c] = w
kb = signal.sosfilt(lp(5500), kb, axis=0)

# gentle pumping from the kick
duck = np.ones(N)
for kt in kick_times:
    i = int(kt * SR)
    seg = np.arange(N - i) / SR
    duck[i:] *= 1 - 0.22 * np.exp(-seg / 0.14)
duck = np.clip(duck, 0.6, 1.0)[:, None]

# ---------------------------------------------------------------- vinyl
noise = np.zeros((N, 2))
for c in range(2):
    k = rng.poisson(4.5 * DUR)
    pos = rng.integers(0, N, k)
    imp = np.zeros(N)
    imp[pos] = rng.exponential(1.0, k) ** 1.4 * rng.choice([-1, 1], k)
    crk = signal.sosfilt(bp(1200, 6500), imp)
    hiss = signal.sosfilt(bp(350, 5000, 1), rng.standard_normal(N))
    noise[:, c] = 0.11 * crk + 0.006 * hiss

# ---------------------------------------------------------------- mix + master
mix = (kb * 1.0 + wet * 0.20) * duck + bass_bus * duck + drums + noise

mix = signal.sosfilt(hp(38, 4), mix, axis=0)
b_, a_ = peaking(2500, -3.0, 0.9)          # pocket for the voice
mix = signal.lfilter(b_, a_, mix, axis=0)
mix = signal.sosfilt(lp(8500), mix, axis=0)
mix /= np.max(np.abs(mix))
mix = np.tanh(1.5 * mix * 0.8) / np.tanh(1.5 * 0.8)  # soft tape-ish saturation

fade_in = int(0.03 * SR)
mix[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
f0 = int(22.7 * SR)
ramp = np.linspace(0, 1, N - f0)
mix[f0:] *= (0.5 * (1 + np.cos(np.pi * ramp)))[:, None]
mix[-1] = 0.0
assert mix.shape == (N, 2) and np.all(np.isfinite(mix))


def measure(path):
    out = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path,
         "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    summ = out[out.rfind("Summary:"):]
    lufs = float(re.search(r"I:\s*(-?[\d.]+) LUFS", summ).group(1))
    peak = float(re.search(r"Peak:\s*(-?[\d.]+) dBFS", summ).group(1))
    return lufs, peak


wav = os.path.join(HERE, "lofi.wav")
mp3 = os.path.join(HERE, "lofi.mp3")

mix *= 0.5 / np.max(np.abs(mix))
sf.write(wav, mix, SR, subtype="PCM_24")
lufs, peak = measure(wav)
gain_db = min(TARGET_LUFS - lufs, -2.0 - peak)   # never above -2 dBTP
mix *= 10 ** (gain_db / 20)
sf.write(wav, mix, SR, subtype="PCM_24")
lufs, peak = measure(wav)

subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", wav,
                "-codec:a", "libmp3lame", "-b:a", "192k", mp3], check=True)

info = sf.info(wav)
print(f"{wav}: {info.frames / info.samplerate:.3f} s, {info.channels} ch, "
      f"{info.samplerate} Hz, {info.subtype}")
print(f"integrated loudness {lufs:.1f} LUFS, true peak {peak:.1f} dBFS")
for name, bus in (("keys", kb), ("reverb", wet * 0.2), ("bass", bass_bus),
                  ("drums", drums), ("vinyl", noise)):
    print(f"  stem {name:6s} rms {20 * np.log10(np.sqrt(np.mean(bus ** 2)) + 1e-12):6.1f} dB")
