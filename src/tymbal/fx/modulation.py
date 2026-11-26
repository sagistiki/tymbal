"""Modulation effects: chorus, ensemble, phaser, stereo width, growl."""
import numpy as np
from numba import njit

from ..core import SR, TAU, butter, to_stereo
from .saturation import saturate

def _frac_read(x, d):
    idx = np.arange(len(x)) - d
    return np.interp(idx, np.arange(len(x)), x, left=0.0)


def chorus(x, rate=0.6, depth_ms=3.0, base_ms=14.0, voices=3, mix=0.5, seed=1):
    x = to_stereo(x)
    n = len(x)
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    wet = np.zeros_like(x)
    for c in range(2):
        for v in range(voices):
            ph = rng.random() * TAU
            r = rate * (1.0 + 0.23 * v)
            d = (base_ms + v * 3.1 + depth_ms * np.sin(TAU * r * t + ph + c * 1.9)) * 0.001 * SR
            wet[:, c] += _frac_read(x[:, c], d)
    wet /= np.sqrt(voices)
    return x * (1.0 - mix * 0.5) + wet * mix


def ensemble(x, mix=0.55):
    """String-machine style triple chorus (two LFO rates, 120 degree phases)."""
    x = to_stereo(x)
    n = len(x)
    t = np.arange(n) / SR
    wet = np.zeros_like(x)
    for k in range(3):
        ph = k * TAU / 3
        d = (11.0 + 1.6 * np.sin(TAU * 0.63 * t + ph) + 0.35 * np.sin(TAU * 6.1 * t + ph * 1.3)) * 0.001 * SR
        m = _frac_read(x.mean(axis=1), d)
        p = (k - 1) * 0.8
        wet[:, 0] += m * (1 - p) * 0.5
        wet[:, 1] += m * (1 + p) * 0.5
    return x * (1.0 - mix) + wet * mix * 1.1


@njit(cache=True)
def _phaser(x, lfo, stages, fb):
    n = len(x)
    out = np.empty(n)
    z = np.zeros(stages)
    last = 0.0
    for i in range(n):
        a = lfo[i]
        v = x[i] + last * fb
        for s in range(stages):
            y = -a * v + z[s]
            z[s] = v + a * y
            v = y
        last = v
        out[i] = v
    return out


def phaser(x, rate=0.3, fmin=300.0, fmax=2400.0, stages=6, feedback=0.5, mix=0.5):
    x = to_stereo(x)
    n = len(x)
    t = np.arange(n) / SR
    out = np.zeros_like(x)
    for c in range(2):
        f = np.exp(np.log(fmin) + (np.log(fmax) - np.log(fmin)) * (0.5 + 0.5 * np.sin(TAU * rate * t + c * 1.2)))
        tn = np.tan(np.pi * f / SR)
        a = (1.0 - tn) / (1.0 + tn)
        out[:, c] = _phaser(x[:, c].copy(), a, stages, feedback)
    return x * (1.0 - mix * 0.5) + out * mix


def widen(x, amount=0.3):
    x = to_stereo(x)
    m = x.mean(axis=1)
    s = (x[:, 0] - x[:, 1]) * 0.5 * (1.0 + amount)
    return np.stack([m + s, m - s], axis=1)


def growl(x, rate=27.0, depth=0.28, decay=1.2):
    """Fast amplitude flutter that dies away: the rasp at the start of a braam."""
    x = to_stereo(x)
    t = np.arange(len(x)) / SR
    return x * (1.0 - depth * np.exp(-t / decay) * (0.5 + 0.5 * np.sin(TAU * rate * t)))[:, None]


def tape(x, wow=0.25, flutter=0.1, drive_db=4.0, lowpass=9000.0, wow_rate=0.6, flutter_rate=7.3):
    """Tape machine: slow wow and fast flutter (peak speed error in percent), tape saturation, rolled-off top."""
    x = to_stereo(x)
    t = np.arange(len(x)) / SR
    # a speed error s(t) is a delay that changes at rate s: integrate the two sinusoids
    d = (wow / 100.0) / (TAU * wow_rate) * (1.0 - np.cos(TAU * wow_rate * t))
    d = d + (flutter / 100.0) / (TAU * flutter_rate) * (1.0 - np.cos(TAU * flutter_rate * t + 1.3))
    d = (d - d.min()) * SR
    y = np.stack([_frac_read(x[:, c], d) for c in range(2)], axis=1)
    if drive_db > 0:
        y = saturate(y, drive_db, "tape")
    return butter(y, lowpass, "low", 2)


def tremolo(x, rate=5.0, depth=0.5, pan=0.0):
    """Volume tremolo; pan > 0 swings the sound between left and right instead (auto-pan)."""
    x = to_stereo(x)
    lfo = np.sin(TAU * rate * np.arange(len(x)) / SR)
    y = x * (1.0 - depth * (0.5 + 0.5 * lfo))[:, None]
    if pan:
        y = y * np.stack([1.0 - pan * 0.5 * (1.0 + lfo), 1.0 - pan * 0.5 * (1.0 - lfo)], axis=1)
    return y
