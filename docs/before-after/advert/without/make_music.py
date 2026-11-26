#!/usr/bin/env python3
"""Dramatic 30-second advert cue, synthesized from scratch (numpy/scipy only).

D minor, 96 BPM -> one bar = 2.5 s, 12 bars = exactly 30 s.
  bars 1-2   (0.0-5.0 s)   intro: low drone, piano motif, tremolo air
  bars 3-6   (5.0-15.0 s)  build: string ostinato, pulse drums, riser
  bars 7-10  (15.0-25.0 s) climax: taikos, brass theme, full strings
  bar  11    (25.0 s)      final hit, sustained D minor chord
  bar  12    (27.5-30 s)   reverb tail to silence

Run:  python3 make_music.py     -> music.wav, music.mp3 next to this file
"""
import os
import subprocess
import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import maximum_filter1d, minimum_filter1d, uniform_filter1d

SR = 48000
DUR = 30.0
N = int(SR * DUR)
BPM = 96.0
BEAT = 60.0 / BPM
BAR = 4 * BEAT
S16 = BEAT / 4
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(11)

NX = N + 5 * SR  # working length (tails get trimmed)
dry = np.zeros((NX, 2))
wet = np.zeros((NX, 2))
stems = {}


# ----------------------------------------------------------------- helpers
def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def ns(dur):
    return int(dur * SR)


def tb(bar, beat=0.0):
    return bar * BAR + beat * BEAT


# stem balance per section: (intro <5 s, build <15 s, climax and final hit)
SG = {
    "piano":   (0.40, 0.30, 0.40),
    "bass":    (0.50, 0.60, 0.75),
    "strings": (1.00, 0.90, 0.80),
    "brass":   (1.25, 1.25, 1.25),
    "ost":     (2.00, 2.00, 1.80),
    "perc":    (1.40, 1.40, 1.40),
    "drums":   (0.60, 0.70, 1.00),
    "fx":      (0.80, 0.80, 1.00),
}


def put(name, sig, t0, gain=1.0, pan=0.0, send=0.2):
    i = int(round(t0 * SR))
    if i >= NX or i < 0:
        return
    gain = gain * SG[name][0 if t0 < 4.9 else 1 if t0 < 14.9 else 2]
    sig = sig[: NX - i] * gain
    l = np.cos((pan + 1) * np.pi / 4)
    r = np.sin((pan + 1) * np.pi / 4)
    st = np.stack([sig * l, sig * r], 1)
    dry[i:i + len(sig)] += st
    wet[i:i + len(sig)] += st * send
    stems.setdefault(name, np.zeros(NX))[i:i + len(sig)] += sig


def _sos(kind, fc, order=2):
    return signal.butter(order, fc, kind, fs=SR, output="sos")


def lp(x, fc, order=2):
    return signal.sosfilt(_sos("low", fc, order), x, axis=0)


def hp(x, fc, order=2):
    return signal.sosfilt(_sos("high", fc, order), x, axis=0)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(_sos("band", [lo, hi], order), x, axis=0)


def noise(n, lo=None, hi=None):
    """Filtered white noise, normalized to unit RMS."""
    x = rng.standard_normal(n)
    if lo and hi:
        x = bp(x, lo, hi)
    elif lo:
        x = hp(x, lo)
    elif hi:
        x = lp(x, hi)
    return x / (np.std(x) + 1e-12)


def env_ar(n, a, r):
    """Smooth attack / release envelope (seconds)."""
    t = np.arange(n) / SR
    T = n / SR
    e = np.clip(np.minimum(t / a, (T - t) / r), 0, 1)
    return np.sin(e * np.pi / 2) ** 2


def tone(f, dur, bright=4.0, voices=1, det=0.0, vib=0.0, vrate=5.3, maxh=36):
    """Band-limited additive 'saw-like' tone. Harmonic k has level
    exp(-(k-1)/bright)/k, so `bright` (scalar or per-sample array) is a
    filter-cutoff-like control. Several detuned voices make an ensemble."""
    n = ns(dur)
    t = np.arange(n) / SR
    bmax = float(np.max(bright))
    out = np.zeros(n)
    for v in range(voices):
        c = (det * (2 * v / (voices - 1) - 1) if voices > 1 else 0.0) + rng.uniform(-2, 2)
        fv = f * 2 ** (c / 1200.0)
        ph = 2 * np.pi * fv * t
        if vib:
            r = vrate * rng.uniform(0.93, 1.07)
            ph = ph - (vib * fv / r) * np.cos(2 * np.pi * r * t + rng.uniform(0, 6.28))
        K = int(max(1, min(maxh, 16000 / fv, 1 + 7 * bmax)))
        for k in range(1, K + 1):
            out += (np.exp(-(k - 1) / bright) / k) * np.sin(k * ph + rng.uniform(0, 2 * np.pi))
    return out / np.sqrt(voices)


# ------------------------------------------------------------- instruments
def pad_note(m, dur, bright=4.5, attack=0.3):
    n = ns(dur)
    return tone(mtof(m), dur, bright, voices=4, det=11, vib=0.003) * env_ar(n, attack, 0.35)


def trem_note(m, dur):
    n = ns(dur)
    t = np.arange(n) / SR
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 12.5 * t + rng.uniform(0, 6))
    return tone(mtof(m), dur, 3.0, voices=4, det=13) * lfo * env_ar(n, 0.5, 0.4)


def spicc(m, vel, dur=0.17):
    """Short bowed string note (spiccato ostinato)."""
    n = ns(dur)
    t = np.arange(n) / SR
    f = mtof(m)
    x = tone(f, dur, 3.0 + 7.0 * vel, voices=3, det=9, maxh=30)
    env = (1 - np.exp(-t / 0.004)) * np.exp(-t / (0.045 + 0.035 * vel))
    bow = noise(n, f * 2, min(f * 7, 9000)) * np.exp(-t / 0.012) * 0.18
    return (x + bow) * env * env_ar(n, 0.001, 0.02) * vel


def brass(m, dur, level=1.0, sfz=False):
    """Horn/trombone-like: brightness follows loudness."""
    n = ns(dur)
    t = np.arange(n) / SR
    T = n / SR
    if sfz:  # hard attack, drop, crescendo to the bar end
        e = np.minimum(1, t / 0.03) * (0.5 + 0.5 * np.exp(-t / 0.2)) * (1 + 0.6 * (t / T) ** 2)
        e /= e.max()
    else:
        e = np.minimum(1, t / 0.06) * (0.82 + 0.18 * np.exp(-t / 0.25))
    e = e * np.clip((T - t) / 0.09, 0, 1) * level
    x = tone(mtof(m), dur, 1.6 + 11.5 * e ** 1.3, voices=2, det=4, vib=0.0025, maxh=36)
    return x * e


def piano(m, vel, dur=3.5):
    n = ns(dur)
    t = np.arange(n) / SR
    f = mtof(m)
    out = np.zeros(n)
    K = int(min(22, 12000 / f))
    for det in (-0.6, 0.7):
        fs_ = f * 2 ** (det / 1200)
        for k in range(1, K + 1):
            fk = k * fs_ * np.sqrt(1 + 0.0004 * k * k)
            tau = (1.9 / (1 + 0.3 * (k - 1))) * (261.6 / f) ** 0.35
            a = k ** -1.1 * np.exp(-(k - 1) / (3 + 7 * vel))
            out += a * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    out *= 1 - np.exp(-t / 0.002)
    out += noise(n, None, 2500) * np.exp(-t / 0.008) * 0.25
    return out * env_ar(n, 0.0005, 0.08) * vel * 0.6


def taiko(f0=62.0, dur=1.1, vel=1.0):
    n = ns(dur)
    t = np.arange(n) / SR
    f = f0 * (1 + 1.4 * np.exp(-t / 0.028))
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / (0.26 * (62.0 / f0) ** 0.5))
    body += 0.35 * np.sin(1.59 * ph + 1.0) * np.exp(-t / 0.11)
    skin = noise(n, 90, 1700) * np.exp(-t / 0.045) * 0.55
    stick = noise(n, 1500, 7000) * np.exp(-t / 0.006) * 0.35
    return np.tanh(1.6 * (body + skin + stick) * vel) * env_ar(n, 0.0005, 0.05)


def snare(vel=1.0, dur=0.3):
    n = ns(dur)
    t = np.arange(n) / SR
    x = noise(n, 180, 6500) * np.exp(-t / 0.06) + 0.6 * np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.05)
    return x * vel * env_ar(n, 0.0005, 0.03)


def shaker(vel=1.0, dur=0.09):
    n = ns(dur)
    t = np.arange(n) / SR
    return noise(n, 6000) * (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.022) * vel


def impact(dur=4.5, size=1.0):
    """Trailer 'boom': sub drop + thud + crack."""
    n = ns(dur)
    t = np.arange(n) / SR
    f = 36 + 75 * np.exp(-t / 0.085)
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-t / (0.85 * size))
    thud = noise(n, None, 230) * np.exp(-t / 0.4) * 0.8
    crack = noise(n, 250, 4500) * np.exp(-t / 0.07) * 0.7
    return np.tanh(1.4 * (sub + thud + crack)) * env_ar(n, 0.0005, 0.3)


def crash(dur=3.2):
    n = ns(dur)
    t = np.arange(n) / SR
    x = noise(n, 2800) * np.exp(-t / 0.75) + 0.5 * noise(n, 5000, 11000) * np.exp(-t / 1.2)
    return x * (1 - np.exp(-t / 0.003)) * env_ar(n, 0.0005, 0.3)


def rev_cym(dur=1.6):
    n = ns(dur)
    t = np.arange(n) / SR
    return noise(n, 2500) * np.exp((t - dur) / 0.42) * env_ar(n, 0.05, 0.004)


def riser(dur):
    """Noise sweep rising in pitch and level."""
    n = ns(dur)
    u = np.linspace(0, 1, n)
    x = rng.standard_normal(n)
    cfs = np.geomspace(250, 6500, 8)
    out = np.zeros(n)
    for j, cf in enumerate(cfs):
        w = np.exp(-0.5 * ((u * (len(cfs) - 1) - j) / 0.9) ** 2)
        out += bp(x, cf / 1.3, cf * 1.3) * w * (cf / 250) ** 0.25
    out /= np.std(out[-n // 4:]) + 1e-12
    return out * u ** 2.6 * env_ar(n, 0.1, 0.004)


# -------------------------------------------------------------- harmony
#        bass   pad voicing (smooth voice leading)
CH = {
    "Dm": (38, [57, 62, 65, 69]),
    "Bb": (34, [58, 62, 65, 70]),
    "F":  (41, [57, 60, 65, 69]),
    "C":  (36, [55, 60, 64, 67]),
    "Gm": (31, [55, 58, 62, 67]),
    "A":  (33, [57, 61, 64, 69]),
}
PROG = ["Dm", "Dm", "Dm", "Bb", "F", "C", "Dm", "Bb", "Gm", "A", "Dm", "Dm"]
OST = [0, 0, 1, 0, 2, 0, 1, 0, 0, 0, 1, 0, 3, 0, 2, 1]  # index into pad voicing
ACC = [1.0, .5, .7, .5, .9, .5, .7, .55, 1.0, .5, .7, .5, .9, .55, .75, .6]

# ================================================================ INTRO
put("fx", impact(4.5, 0.8), 0.0, 0.42, 0.0, 0.6)
d = 2 * BAR + 0.5
n = ns(d)
put("bass", tone(mtof(38), d, np.linspace(1.3, 3.4, n), 4, 10) * env_ar(n, 1.6, 0.5), 0, 0.24, 0.15, 0.25)
put("bass", tone(mtof(26), d, 1.6, 2, 5) * env_ar(n, 0.8, 0.5), 0, 0.26, 0.0, 0.05)
d2 = BAR + 0.5
put("bass", tone(mtof(45), d2, 2.5, 4, 10) * env_ar(ns(d2), 1.2, 0.5), tb(1), 0.13, -0.15, 0.3)

for bar, beat, m, vel in [
    (0, 0, 38, .75), (0, 0, 26, .6), (0, 1, 62, .55), (0, 2, 65, .6), (0, 3, 64, .55),
    (1, 0, 62, .65), (1, 0, 38, .55), (1, 2, 69, .65), (1, 3, 70, .6), (1, 3.5, 69, .55),
]:
    put("piano", piano(m, vel), tb(bar, beat), 0.5, 0.1, 0.45)
for bar, beat, v in [(0, 2, .35), (1, 0, .4), (1, 2, .4), (1, 3, .3), (1, 3.5, .42)]:
    put("drums", taiko(50, 1.2, v), tb(bar, beat), 0.8, 0.0, 0.35)

# tremolo "air" (bars 1-10), growing
TREM = [.05, .075, .10, .13, .17, .24, .17, .17, .19, .22]
for b in range(10):
    _, pv = CH[PROG[b]]
    for m, pan in ((pv[3] + 12, -0.5), (pv[1] + 12, -0.2)):
        put("strings", trem_note(m, BAR + 0.4), tb(b) - 0.1 if b else 0, TREM[b], pan, 0.5)

# ================================================================ BUILD + CLIMAX
PADG = {2: .085, 3: .10, 4: .12, 5: .15, 6: .17, 7: .17, 8: .18, 9: .20}
PADB = {2: 3.2, 3: 3.6, 4: 4.2, 5: 5.0, 6: 7.0, 7: 7.0, 8: 7.5, 9: 8.0}
OSTG = {2: .16, 3: .19, 4: .22, 5: .27, 6: .30, 7: .30, 8: .32, 9: .34}
PANS = [0.35, 0.1, -0.2, -0.45]
for b in range(2, 10):
    bass, pv = CH[PROG[b]]
    cut = S16 if b == 9 else 0.0  # leave a breath before the final hit
    # --- sustained strings
    for i, m in enumerate(pv):
        put("strings", pad_note(m, BAR + 0.3 - cut, PADB[b]), tb(b) - 0.05, PADG[b], PANS[i], 0.45)
    if b >= 6:  # high octave doubling in the climax
        put("strings", pad_note(pv[3] + 12, BAR + 0.3 - cut, 5.0), tb(b) - 0.05, 0.11, -0.5, 0.5)
    # --- bass
    d = BAR + 0.15 - cut
    n = ns(d)
    t = np.arange(n) / SR
    pump = 0.55 + 0.45 * np.exp(-np.mod(t - 0.15 * 0, BEAT / 2) / 0.13) if b >= 6 else 1.0
    bb = 3.0 if b < 6 else 5.0
    put("bass", tone(mtof(bass), d, bb, 3, 8) * env_ar(n, 0.04, 0.12) * pump, tb(b), 0.20 if b < 6 else 0.30, 0.1, 0.12)
    put("bass", tone(mtof(bass + 12), d, bb, 3, 8) * env_ar(n, 0.04, 0.12) * pump, tb(b), 0.12 if b < 6 else 0.22, 0.25, 0.2)
    put("bass", np.sin(2 * np.pi * mtof(bass) * t) * env_ar(n, 0.03, 0.12), tb(b), 0.14 if b < 6 else 0.22, 0.0, 0.0)
    # --- string ostinato: 8ths first, then 16ths, two octaves in the climax
    step = 2 if b < 4 else 1
    for s in range(0, 16, step):
        if b == 9 and s == 15:
            continue
        t0 = tb(b) + s * S16 + rng.uniform(-0.003, 0.003)
        v = ACC[s] * rng.uniform(0.92, 1.0)
        m = pv[OST[s]] - 12
        put("ost", spicc(m, v), t0, OSTG[b], 0.3, 0.3)
        if b >= 4:
            put("ost", spicc(m + 12, v), t0, OSTG[b] * (0.6 if b < 6 else 0.85), -0.35, 0.3)

# piano counter-motif through the build (octaves, quarter notes)
MOT = {2: [69, 74, 77, 76], 3: [70, 74, 77, 74], 4: [69, 72, 77, 76], 5: [67, 72, 76, 79]}
for b, notes in MOT.items():
    for q, m in enumerate(notes):
        vel = 0.5 + 0.09 * (b - 2) + (0.08 if q == 0 else 0)
        put("piano", piano(m, vel), tb(b, q), 0.42, 0.15, 0.45)
        put("piano", piano(m + 12, vel * 0.8), tb(b, q), 0.30, 0.2, 0.45)
    put("piano", piano(CH[PROG[b]][0], 0.8), tb(b), 0.5, 0.0, 0.35)
for b in range(6, 10):  # low piano octaves reinforce climax downbeats
    for m in (CH[PROG[b]][0], CH[PROG[b]][0] + 12):
        put("piano", piano(m, 1.0), tb(b), 0.5, 0.0, 0.3)

# --- drums: build
put("fx", impact(3.5, 0.6), tb(2), 0.5, 0.0, 0.55)
for b in (2, 3):
    for beat, v in ((0, .8), (2.5, .6)):
        put("drums", taiko(55, 1.2, v), tb(b, beat), 0.8, 0.0, 0.35)
for b in (4, 5):
    for beat, v in ((0, .9), (1.5, .6), (2, .8), (3.5, .65)):
        put("drums", taiko(58, 1.2, v), tb(b, beat), 0.85, 0.0, 0.35)
    for beat, v in ((1, .5), (3, .55)):
        put("drums", taiko(95, 0.7, v), tb(b, beat), 0.5, 0.4, 0.4)
    for s in range(16):
        g = (0.045 if b == 4 else 0.065) * (1.0 if s % 4 == 0 else 0.55 if s % 2 else 0.75)
        put("perc", shaker(), tb(b) + s * S16, g, 0.5, 0.15)
# snare roll crescendo into the climax (last two beats of bar 6)
t0 = tb(5, 2)
hits = list(np.arange(0, BEAT, S16)) + list(BEAT + np.arange(0, BEAT, S16 / 2))
for i, h in enumerate(hits):
    put("perc", snare(), t0 + h, 0.08 + 0.26 * (i / (len(hits) - 1)) ** 1.5, -0.2, 0.35)
put("fx", riser(5.0), tb(4), 0.16, -0.6, 0.4)
put("fx", riser(5.0), tb(4), 0.16, 0.6, 0.4)
for pan in (-0.6, 0.6):
    put("fx", rev_cym(1.6), tb(6) - 1.6, 0.22, pan, 0.4)
    put("fx", rev_cym(1.4), tb(10) - 1.4, 0.24, pan, 0.4)

# --- drums: climax
put("fx", impact(4.5, 1.0), tb(6), 0.95, 0.0, 0.5)
for pan in (-0.5, 0.5):
    put("fx", crash(), tb(6), 0.17, pan, 0.5)
BIG = {0: 1.0, 6: .85, 8: .95, 14: .8}
MID = {3: .7, 11: .7, 12: .5, 15: .6}
for b in range(6, 10):
    for s, v in BIG.items():
        put("drums", taiko(60, 1.2, v), tb(b) + s * S16, 0.95, 0.0, 0.35)
        put("drums", taiko(84, 0.9, v * 0.8), tb(b) + s * S16 + 0.004, 0.4, -0.35, 0.35)
    for s, v in MID.items():
        if b == 9 and s >= 12:
            continue
        put("drums", taiko(100, 0.7, v), tb(b) + s * S16, 0.6, 0.4, 0.4)
    for s in range(16):
        if b == 9 and s == 15:
            continue
        g = 0.075 * (1.0 if s % 4 == 0 else 0.55 if s % 2 else 0.75)
        put("perc", shaker(), tb(b) + s * S16, g, 0.5, 0.15)
        if s % 4 == 2:
            put("perc", snare(0.9), tb(b) + s * S16, 0.11, -0.25, 0.3)
# fill in the last bar of the climax (16ths, crescendo, last 16th silent)
for i, s in enumerate(range(8, 15)):
    v = 0.55 + 0.45 * i / 6
    put("drums", taiko(70 + 6 * (i % 3), 0.8, v), tb(9) + s * S16, 0.75, (-0.4, 0.0, 0.4)[i % 3], 0.4)
    put("perc", snare(v), tb(9) + s * S16, 0.2, -0.2, 0.35)

# --- brass: low sforzando chords + horn theme
for b in range(6, 10):
    bass, pv = CH[PROG[b]]
    cut = S16 if b == 9 else 0.0
    for m, g, pan in ((bass + 12, .17, .3), (bass + 19, .14, .2), (pv[0], .12, .1), (pv[1], .10, 0.0)):
        put("brass", brass(m, BAR - 0.04 - cut, 1.0, sfz=True), tb(b), g, pan, 0.4)
THEME = [  # (bar, beat, length in beats, midi)
    (6, 0, 2, 62), (6, 2, 1, 65), (6, 3, 1, 69),
    (7, 0, 3, 70), (7, 3, 1, 69),
    (8, 0, 2, 67), (8, 2, 1, 70), (8, 3, 1, 74),
    (9, 0, 2, 76), (9, 2, 1.75, 73),
]
for bar, beat, ln, m in THEME:
    d = ln * BEAT - 0.03
    lvl = 0.85 if bar < 8 else 1.0
    put("brass", brass(m, d, lvl), tb(bar, beat), 0.30, -0.2, 0.45)
    put("brass", brass(m - 12, d, lvl), tb(bar, beat), 0.20, 0.15, 0.4)
    if bar >= 8:  # violins take the theme up an octave for the last phrase
        put("strings", pad_note(m + 12, d + 0.1, 6.0, attack=0.06), tb(bar, beat), 0.15, -0.45, 0.5)

# ================================================================ FINAL HIT
T = tb(10)
put("fx", impact(4.5, 1.2), T, 1.15, 0.0, 0.55)
for pan in (-0.5, 0.5):
    put("fx", crash(), T, 0.16, pan, 0.55)
put("drums", taiko(55, 1.4, 1.0), T, 1.0, 0.0, 0.4)
put("drums", taiko(84, 1.0, 0.9), T + 0.004, 0.5, -0.3, 0.4)
HOLD = 2.1


def final_env(n):
    t = np.arange(n) / SR
    return np.minimum(1, t / 0.02) * (0.62 + 0.38 * np.exp(-t / 0.5)) * np.clip((n / SR - t) / 0.7, 0, 1) ** 1.5


for m, g, pan in ((57, .24, .35), (62, .26, .1), (65, .24, -.2), (69, .24, -.45), (74, .20, -.5), (81, .12, -.4)):
    x = tone(mtof(m), HOLD, 6.0, 4, 11, vib=0.003)
    put("strings", x * final_env(len(x)), T, g, pan, 0.5)
for m, g, pan in ((38, .20, .25), (45, .16, .3), (50, .18, .1), (53, .13, 0), (57, .14, -.1), (62, .17, -.2)):
    x = tone(mtof(m), HOLD, 1.8 + 10.5 * final_env(ns(HOLD)), 2, 4, vib=0.002, maxh=36)
    put("brass", x * final_env(len(x)), T, g, pan, 0.45)
n = ns(HOLD)
t = np.arange(n) / SR
put("bass", tone(mtof(26), HOLD, 4.0, 3, 8) * final_env(n), T, 0.30, 0.05, 0.1)
put("bass", np.sin(2 * np.pi * mtof(26) * t) * final_env(n), T, 0.22, 0.0, 0.0)
for m in (26, 38, 50):
    put("piano", piano(m, 1.0, 4.0), T, 0.55, 0.0, 0.4)


# ================================================================ REVERB + MASTER
def make_ir(seed, rt=2.4, length=3.2, predelay=0.018):
    r = np.random.default_rng(seed)
    n = ns(length)
    t = np.arange(n) / SR
    x = r.standard_normal(n)
    body = signal.sosfilt(_sos("low", 5500), x) * np.exp(-6.91 * t / rt)
    air = signal.sosfilt(_sos("high", 3500), x) * np.exp(-6.91 * t / (rt * 0.45)) * 0.7
    ir = (body + air) * np.minimum(1, t / 0.012)
    ir = signal.sosfilt(_sos("high", 180), ir)
    ir = np.concatenate([np.zeros(ns(predelay)), ir])
    return ir / np.sqrt(np.sum(ir ** 2))


rev = np.stack([signal.fftconvolve(wet[:, c], make_ir(100 + c))[:NX] for c in range(2)], 1)
# a little cross-feed keeps the reverb wide but mono-compatible
rev = rev + 0.25 * rev[:, ::-1]
mix = dry + 0.85 * rev


def shelf(x, f0, gain_db, high):
    """RBJ shelving EQ."""
    A = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f0 / SR
    al = np.sin(w0) / 2 * np.sqrt(2)
    c = np.cos(w0)
    sg = -1 if high else 1
    q = 2 * np.sqrt(A) * al
    b = [A * ((A + 1) - sg * (A - 1) * c + q), sg * 2 * A * ((A - 1) - sg * (A + 1) * c), A * ((A + 1) - sg * (A - 1) * c - q)]
    a = [(A + 1) + sg * (A - 1) * c + q, -sg * 2 * ((A - 1) + sg * (A + 1) * c), (A + 1) + sg * (A - 1) * c - q]
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0)


# master EQ: tighten the sub, add presence so it survives phone/laptop speakers
mix = hp(mix, 30, 4)
mix = shelf(mix, 85, -2.5, high=False)
mix = shelf(mix, 2800, 3.5, high=True)
mix = mix[:N]

# clean tail: fade the last 300 ms to digital silence
fade = ns(0.3)
mix[-fade:] *= (np.cos(np.linspace(0, np.pi, fade)) * 0.5 + 0.5)[:, None]


def limit(x, thr, hold=0.05, smooth=0.03):
    """Look-ahead peak limiter (stereo-linked, zero overshoot). The gain is
    held over 50 ms and smoothed over 30 ms so it does not ride the bass."""
    pk = np.max(np.abs(x), axis=1)
    g = np.minimum(1.0, thr / np.maximum(pk, 1e-9))
    g = uniform_filter1d(minimum_filter1d(g, ns(hold) | 1), ns(smooth) | 1)
    return x * g[:, None], g


# gain staging: put the climax at a fixed RMS, let the limiter catch drum peaks
CLIMAX_RMS_DB = float(os.environ.get("CLIMAX_RMS_DB", "-14.0"))
PRE_GAIN = 10 ** (CLIMAX_RMS_DB / 20) / np.sqrt(np.mean(mix[15 * SR:25 * SR] ** 2))
CEIL = 10 ** (-2.0 / 20)  # -2 dBFS sample peak, keeps true peak under -1 dBTP
pre = mix * PRE_GAIN
mix, gr = limit(pre, CEIL)

# ---------------------------------------------------------------- report
def db(x):
    return 20 * np.log10(max(float(x), 1e-9))


secs = [(0, 5), (5, 10), (10, 15), (15, 25), (25, 30)]
print("stem RMS dB (dry, pre-master)   " + "  ".join(f"{a:>2}-{b:<2}s" for a, b in secs))
for k, v in sorted(stems.items()):
    print(f"  {k:8s}                    " + "  ".join(f"{db(np.sqrt(np.mean(v[a*SR:b*SR]**2))):6.1f}" for a, b in secs))
print("  pre-limit peak              " + "  ".join(f"{db(np.max(np.abs(pre[a*SR:b*SR]))):6.1f}" for a, b in secs))
print("  MASTER                      " + "  ".join(f"{db(np.sqrt(np.mean(mix[a*SR:b*SR]**2))):6.1f}" for a, b in secs))
print(f"peak {db(np.max(np.abs(mix))):.2f} dBFS   max limiter GR {db(gr.min()):.1f} dB   "
      f"limiting active {100*np.mean(gr < 0.999):.1f}% of the time")
L, R = mix[:, 0], mix[:, 1]
print(f"L/R correlation {np.corrcoef(L, R)[0,1]:.2f}   DC {np.mean(mix):.5f}   last sample {np.abs(mix[-1]).max():.6f}")

assert mix.shape == (N, 2) and np.all(np.isfinite(mix))
wav = os.path.join(HERE, "music.wav")
mp3 = os.path.join(HERE, "music.mp3")
sf.write(wav, mix, SR, subtype="PCM_24")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-codec:a", "libmp3lame",
                "-b:a", "320k", "-ar", str(SR), mp3], check=True)
print("wrote", wav, "and", mp3)
