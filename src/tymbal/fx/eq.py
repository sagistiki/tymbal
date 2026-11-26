"""Equalisation as chain steps: bell, shelves, low-pass and high-pass."""
from ..core import biquad, butter, hp1, to_stereo


def peak(x, f0=1000.0, q=1.0, gain_db=0.0):
    return biquad(to_stereo(x), "peak", f0, q, gain_db)


def lowshelf(x, f0=120.0, q=0.7, gain_db=0.0):
    return biquad(to_stereo(x), "lowshelf", f0, q, gain_db)


def highshelf(x, f0=6500.0, q=0.7, gain_db=0.0):
    return biquad(to_stereo(x), "highshelf", f0, q, gain_db)


def lowpass(x, fc=8000.0, order=2):
    return butter(to_stereo(x), fc, "low", order)


def highpass(x, fc=80.0, order=1):
    x = to_stereo(x)
    return hp1(x, fc) if order == 1 else butter(x, fc, "high", order)
