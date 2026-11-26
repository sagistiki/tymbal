"""Saturation and bit reduction, 4x oversampled."""
import numpy as np
from scipy import signal

from ..core import SR, butter, db, hp1

def _shape(x, kind):
    if kind == "tanh":
        return np.tanh(x)
    if kind == "tube":  # asymmetric, even harmonics
        return np.where(x >= 0, np.tanh(x), np.tanh(x * 0.7) / 0.7 * 0.92)
    if kind == "tape":
        return x / (1.0 + np.abs(x) ** 1.6) ** (1 / 1.6)
    if kind == "clip":
        return np.clip(x, -1.0, 1.0)
    if kind == "fold":
        return np.sin(x * np.pi / 2)
    raise ValueError(kind)


def saturate(x, drive_db=6.0, kind="tanh", mix=1.0, comp=True):
    """4x oversampled waveshaper. drive in dB into the shaper."""
    g = db(drive_db)
    up = signal.resample_poly(x, 4, 1, axis=0)
    y = _shape(up * g, kind)
    y = signal.resample_poly(y, 1, 4, axis=0)[:len(x)]
    if kind == "tape":
        y = butter(y, 14000.0, "low", 1)
    if kind == "tube":
        y = hp1(y, 15.0)   # asymmetric shaping makes DC: AC-couple like a real stage
    if comp:
        y = y / max(1.0, g ** 0.55)
    return x * (1.0 - mix) + y * mix


def bitcrush(x, bits=12, rate=26040):
    step = max(1, int(round(SR / rate)))
    idx = (np.arange(len(x)) // step) * step
    y = x[idx]
    q = 2.0 ** (bits - 1)
    return np.round(y * q) / q


def sp1200(x, drive_db=6.0, bits=12, rate=26040, lowpass=11000.0, mix=0.4):
    """Tape drive with a parallel 12-bit, 26 kHz copy: the old sampler-drum-machine grit."""
    t = saturate(x, drive_db, "tape")
    return (1.0 - mix) * t + mix * butter(bitcrush(t, bits, rate), lowpass, "low", 2)
