#!/usr/bin/env python3
"""Boom-bap beat, fully synthesized (numpy/scipy). ~20 s, 90 BPM, A minor.

Layout: bar 0 = filtered intro (keys only + snare pickup), bars 1-6 = full beat
(2-bar loop Am9 | Fmaj9 E7#9, vibes melody enters at bar 3), bar 7 downbeat = final hit.

Run:  python3 make_beat.py   ->  beat.wav (48 kHz stereo) + beat.mp3 next to this file
"""
import os
import subprocess
import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
BPM = 90.0
BEAT = 60.0 / BPM
S16 = BEAT / 4
BAR = 4 * BEAT
SWING = 0.60          # MPC-style 16th swing (0.5 = straight)
NBARS = 7             # bars before the final hit
TAIL = 1.8            # ring-out after the final downbeat
N = int((NBARS * BAR + TAIL) * SR)
rng = np.random.default_rng(7)


# ---------------------------------------------------------------- helpers
def step_time(bar, step):
    pair, odd = divmod(step, 2)
    return bar * BAR + pair * 2 * S16 + odd * 2 * S16 * SWING


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def filt(x, kind, fc, order=2):
    sos = signal.butter(order, fc, kind, fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def fade_edges(x, a=0.002, r=0.01):
    na, nr = int(a * SR), int(r * SR)
    x = x.copy()
    if na:
        x[:na] *= np.linspace(0, 1, na)
    if nr:
        x[-nr:] *= np.linspace(1, 0, nr)
    return x


def place(buf, x, t, gain=1.0, pan=0.0):
    """Add mono/stereo x into stereo buf at time t (pan -1..1, mono only)."""
    i = int(round(t * SR))
    if i >= len(buf):
        return
    n = min(len(x), len(buf) - i)
    if x.ndim == 1:
        a = (pan + 1) * np.pi / 4
        buf[i:i + n, 0] += x[:n] * gain * np.cos(a) * np.sqrt(2)
        buf[i:i + n, 1] += x[:n] * gain * np.sin(a) * np.sqrt(2)
    else:
        buf[i:i + n] += x[:n] * gain


def reverb(x, t60, pre=0.012, lo=300, hi=5500, seed=1):
    """Cheap stereo reverb: convolve with decaying band-limited noise."""
    r = np.random.default_rng(seed)
    n = int(t60 * SR)
    t = np.arange(n) / SR
    ir = r.normal(size=(n, 2)) * np.exp(-6.9 * t / t60)[:, None]
    ir = filt(filt(ir, "highpass", lo), "lowpass", hi)
    ir /= np.sqrt((ir ** 2).sum(0))
    out = np.stack([signal.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)
    d = int(pre * SR)
    return np.vstack([np.zeros((d, 2)), out[:-d]])


# ---------------------------------------------------------------- drum voices
def kick(vel=1.0):
    t = np.arange(int(0.45 * SR)) / SR
    f = 54 + 95 * np.exp(-t / 0.030) + 260 * np.exp(-t / 0.004)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.135)
    click = filt(rng.normal(size=t.size), "lowpass", 3500) * np.exp(-t / 0.004) * 0.5
    x = np.tanh(2.4 * (body + click)) * (0.55 + 0.45 * vel)
    return fade_edges(x, 0.0005, 0.03)


def snare(vel=1.0):
    t = np.arange(int(0.38 * SR)) / SR
    f = 178 + 70 * np.exp(-t / 0.018)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.075) * 0.75
    tone += np.sin(2 * np.pi * 331 * t) * np.exp(-t / 0.04) * 0.25
    nz = rng.normal(size=t.size)
    wires = filt(filt(nz, "highpass", 1100), "lowpass", 7500) * np.exp(-t / 0.105) * 0.9
    crack = filt(nz, "highpass", 2500) * np.exp(-t / 0.012) * 0.8
    x = np.tanh(1.8 * (tone + wires * (0.5 + 0.5 * vel) + crack * vel)) * vel
    return fade_edges(x, 0.0005, 0.03)


def hat(open_=False, vel=1.0):
    d = 0.55 if open_ else 0.11
    t = np.arange(int(d * SR)) / SR
    base = np.array([205.3, 304.4, 369.6, 522.7, 540.0, 800.0]) * 2.05
    metal = sum(np.sign(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28))) for f in base) / 6
    x = filt(metal * 0.7 + rng.normal(size=t.size) * 0.45, "highpass", 6500, 4)
    x = filt(x, "lowpass", 12500)
    env = np.exp(-t / (0.16 if open_ else 0.024 + 0.012 * vel))
    return fade_edges(x * env * vel, 0.0003, 0.01)


# ---------------------------------------------------------------- pitched voices
def bass_note(m, dur, vel=1.0):
    f = mtof(m)
    t = np.arange(int((dur + 0.06) * SR)) / SR
    ph = 2 * np.pi * f * t
    x = np.sin(ph) + 0.85 * np.sin(2 * ph) * np.exp(-t / 0.45) + 0.35 * np.sin(3 * ph) * np.exp(-t / 0.25)
    env = np.minimum(t / 0.006, 1) * np.exp(-t / 1.1)
    env *= np.clip((dur + 0.05 - t) / 0.05, 0, 1)
    x = np.tanh(1.9 * x * env) * vel
    return filt(x, "lowpass", 900)


def ep_note(m, dur, vel=1.0):
    """Rhodes-ish FM electric piano, two slightly detuned layers -> stereo."""
    t = np.arange(int((dur + 0.25) * SR)) / SR
    out = np.zeros((t.size, 2))
    for ch, cents in enumerate((-4, 4)):
        f = mtof(m) * 2 ** (cents / 1200)
        ph = 2 * np.pi * f * t
        idx = (0.35 + 1.5 * vel) * np.exp(-t / 0.30) + 0.25
        x = np.sin(ph + idx * np.sin(ph))
        x += 0.18 * vel * np.sin(4 * ph + 0.6 * np.sin(14 * ph)) * np.exp(-t / 0.06)   # tine
        out[:, ch] = x
    env = np.minimum(t / 0.004, 1) * np.exp(-t / 1.4)
    env *= np.clip((dur + 0.22 - t) / 0.22, 0, 1)
    return out * (env * vel)[:, None]


def vibe_note(m, dur, vel=1.0):
    f = mtof(m)
    t = np.arange(int((dur + 0.5) * SR)) / SR
    ph = 2 * np.pi * f * t
    x = np.sin(ph) + 0.30 * np.sin(4 * ph) * np.exp(-t / 0.12) + 0.10 * np.sin(10 * ph) * np.exp(-t / 0.03)
    env = np.minimum(t / 0.002, 1) * np.exp(-t / 0.55)
    env *= np.clip((dur + 0.45 - t) / 0.45, 0, 1)
    trem = 1 - 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * 5.3 * t))
    return x * env * trem * vel


# ---------------------------------------------------------------- score
A, B = "A", "B"
form = {1: A, 2: B, 3: A, 4: B, 5: A, 6: B}        # bar 0 = intro, bar 7 = final hit

KICK = {A: [(0, 1.0), (7, 0.75), (10, 0.95)],
        B: [(0, 1.0), (3, 0.7), (10, 0.95), (11, 0.6)]}
SNARE = {A: [(4, 1.0), (12, 1.0), (15, 0.22)],
         B: [(4, 1.0), (9, 0.2), (12, 1.0)]}
BASS = {A: [(0, 33, 5, 1.0), (7, 33, 2, 0.8), (10, 36, 3, 0.9), (14, 31, 1.8, 0.8)],
        B: [(0, 29, 2.8, 1.0), (3, 29, 4, 0.85), (8, 28, 1.8, 0.9), (10, 28, 1, 0.9),
            (11, 40, 2.5, 0.75), (14, 32, 1.8, 0.85)]}

AM9 = [45, 55, 59, 60, 64]
AM9_UP = [60, 64, 67, 71]
FMAJ9 = [53, 57, 60, 64, 67]
E7S9 = [52, 56, 62, 67]
KEYS = {A: [(0, AM9, 5.5, 0.9), (6, AM9, 3.5, 0.7), (11, AM9_UP, 2.0, 0.55)],
        B: [(0, FMAJ9, 5.5, 0.9), (6, FMAJ9, 1.8, 0.65), (8, E7S9, 5.0, 0.85), (14, E7S9, 1.5, 0.6)]}

VIBES = {3: [(8, 76, 2, 0.8), (10, 79, 1, 0.7), (11, 76, 2, 0.75), (14, 74, 2, 0.7)],
         4: [(0, 72, 2, 0.8), (3, 69, 4, 0.7), (10, 71, 2, 0.7), (12, 68, 3, 0.75)],
         5: [(6, 81, 2, 0.7), (8, 79, 2, 0.75), (10, 76, 1, 0.7), (11, 74, 2, 0.7), (14, 72, 2, 0.7)],
         6: [(0, 69, 5, 0.8), (8, 71, 2, 0.7), (10, 74, 2, 0.7), (12, 76, 3, 0.8)]}

drums = np.zeros((N, 2))
snr = np.zeros((N, 2))
hats = np.zeros((N, 2))
bass = np.zeros((N, 2))
keys = np.zeros((N, 2))
vibes = np.zeros((N, 2))
kick_times = []


def add_kick(t, v):
    place(drums, kick(v), t, 1.0)
    kick_times.append(t)


def add_chord(t, notes, dur, vel):
    for i, m in enumerate(notes):
        place(keys, ep_note(m, dur, vel * rng.uniform(0.9, 1.0)), t + i * 0.007, 0.2)


LAY = 0.008   # snare sits a hair behind the grid

# intro bar: just the (filtered) keys, hats sneak in, snare pickup
for s, ch, ln, v in KEYS[B]:
    add_chord(step_time(0, s), ch, ln * S16, v)
for s, v in [(8, 0.5), (10, 0.4), (12, 0.6), (14, 0.5)]:
    place(hats, hat(False, v), step_time(0, s), 1.0, 0.25)
add_kick(step_time(0, 10), 0.8)
for s, v in [(13, 0.35), (14, 0.75), (15, 0.55)]:
    place(snr, snare(v), step_time(0, s) + LAY, 1.0)

for bar, p in form.items():
    last = bar == 6
    for s, v in KICK[p]:
        add_kick(step_time(bar, s), v)
    if last:
        add_kick(step_time(bar, 14), 0.85)
    for s, v in SNARE[p] + ([(15, 0.7)] if last else []):
        place(snr, snare(v * rng.uniform(0.94, 1.0)), step_time(bar, s) + LAY, 1.0)
    for s in range(0, 16, 2):
        op = (p == B and s == 14)
        v = (1.0 if s % 4 == 0 else 0.55) * rng.uniform(0.85, 1.0)
        place(hats, hat(op, 0.8 if op else v), step_time(bar, s) + rng.normal(0, 0.003), 1.0, 0.25)
    for s in (3, 7, 11, 15):                       # swung 16th ghost hats
        if rng.random() < 0.4:
            place(hats, hat(False, 0.3), step_time(bar, s) + rng.normal(0, 0.003), 1.0, 0.25)
    for s, m, ln, v in BASS[p]:
        place(bass, bass_note(m, ln * S16, v), step_time(bar, s), 1.0)
    for s, ch, ln, v in KEYS[p]:
        add_chord(step_time(bar, s), ch, ln * S16, v)
    for s, m, ln, v in VIBES.get(bar, []):
        place(vibes, vibe_note(m, ln * S16, v), step_time(bar, s), 1.0, -0.2)

# final hit
tf = NBARS * BAR
add_kick(tf, 1.0)
place(hats, hat(True, 0.7), tf, 1.0, 0.25)
place(bass, bass_note(33, 1.4, 1.0), tf, 1.0)
add_chord(tf, AM9 + [71], 1.6, 0.95)
place(vibes, vibe_note(69, 1.2, 0.8), tf, 1.0, -0.2)
place(vibes, vibe_note(76, 1.2, 0.6), tf + 0.02, 1.0, -0.2)

# ---------------------------------------------------------------- "sample" bus (keys + vibes) -> dusty record
tt = np.arange(N) / SR
vib = vibes + 0.35 * np.vstack([np.zeros((int(3 * S16 * SR), 2)), vibes[:-int(3 * S16 * SR)]])[:, ::-1]  # echo
sample = keys + 0.28 * vib
sample = sample + 0.22 * reverb(sample, 1.3, seed=3)

# wow & flutter
warp = tt + 0.0020 / (2 * np.pi * 0.55) * np.sin(2 * np.pi * 0.55 * tt) \
          + 0.0005 / (2 * np.pi * 6.3) * np.sin(2 * np.pi * 6.3 * tt)
sample = np.stack([np.interp(warp * SR, np.arange(N), sample[:, c]) for c in (0, 1)], 1)

# SP-1200-ish: 24 kHz sample-hold, 12-bit, then band-limit
sample = np.repeat(sample[::2], 2, axis=0)[:N]
sample = np.round(sample * 2048) / 2048
sample = filt(filt(sample, "highpass", 140), "lowpass", 5000, 4)
sample = np.tanh(1.6 * sample) / 1.6

# intro: muffled, opens up into bar 1
muffled = filt(sample, "lowpass", 650, 4) * 1.5
m = np.clip((tt - (BAR - BEAT)) / (BEAT * 0.9), 0, 1)[:, None] ** 2
sample = muffled * (1 - m) + sample * m

# ---------------------------------------------------------------- drum bus
snr = snr + 0.16 * reverb(snr, 0.45, pre=0.004, lo=400, hi=6000, seed=5)
hats = filt(hats, "lowpass", 11000)
drum_bus = drums * 0.72 + snr * 0.80 + hats * 0.42
drum_bus = np.tanh(1.15 * drum_bus) / np.tanh(1.15)
drum_bus = np.round(drum_bus * 2048) / 2048          # 12-bit grit

# kick-triggered ducking for bass and sample
duck = np.zeros(N)
for tk in kick_times:
    i = int(tk * SR)
    n = min(int(0.4 * SR), N - i)
    duck[i:i + n] = np.maximum(duck[i:i + n], np.exp(-np.arange(n) / (0.09 * SR)))
duck = uniform_filter1d(duck, int(0.004 * SR))[:, None]
bass *= 1 - 0.45 * duck
sample *= 1 - 0.30 * duck

# vinyl noise
hiss = filt(filt(rng.normal(size=(N, 2)), "highpass", 1500), "lowpass", 9000) * 0.004
pops = np.zeros((N, 2))
for c in (0, 1):
    k = rng.poisson(14 * N / SR)
    pops[rng.integers(0, N, k), c] = rng.standard_cauchy(k).clip(-12, 12) * 0.02
pops = filt(filt(pops, "highpass", 900), "lowpass", 6500)
rumble = filt(rng.normal(size=(N, 2)), "lowpass", 45) * 0.01
vinyl = hiss + pops + rumble

# ---------------------------------------------------------------- mix & master
mix = drum_bus + bass * 0.30 + sample * 1.30 + vinyl * 1.5
mix = filt(mix, "highpass", 33)
mix = filt(mix, "lowpass", 13000, 4)      # dusty top end, also tames inter-sample peaks

# gentle bus glue: soft clip, then look-ahead limiter to -1 dBFS
mix /= np.abs(mix).max()
mix = np.tanh(1.1 * mix) / np.tanh(1.1)


def limit(x, ceil=10 ** (-1.0 / 20), look=int(0.005 * SR), drive=1.0):
    x = x * drive
    g = np.minimum(1.0, ceil / np.maximum(np.abs(x).max(1), 1e-9))
    g = minimum_filter1d(g, 2 * look + 1)
    g = uniform_filter1d(g, look)
    return x * g[:, None]


mix = limit(mix, drive=10 ** (1.5 / 20))
# keep inter-sample (true) peaks under -1.2 dBTP so the MP3 does not clip
tp = np.abs(signal.resample_poly(mix, 4, 1, axis=0)).max()
mix *= min(1.0, 10 ** (-1.2 / 20) / tp)

# fades
fo = int(1.1 * SR)
mix[-fo:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo)))[:, None] ** 1.5
fi = int(0.02 * SR)
mix[:fi] *= np.linspace(0, 1, fi)[:, None]

# 16-bit with TPDF dither
dither = (rng.random(mix.shape) - rng.random(mix.shape)) / 32768
wav = os.path.join(HERE, "beat.wav")
mp3 = os.path.join(HERE, "beat.mp3")
sf.write(wav, np.clip(mix + dither, -1, 1), SR, subtype="PCM_16")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav,
                "-codec:a", "libmp3lame", "-b:a", "320k", mp3], check=True)

print(f"wrote {wav}\nwrote {mp3}")
print(f"duration {N / SR:.2f}s  peak {20 * np.log10(np.abs(mix).max()):.2f} dBFS  "
      f"rms {20 * np.log10(np.sqrt((mix ** 2).mean())):.1f} dBFS")
