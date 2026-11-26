"""Hard edges: wavefolder, multiband drive, clipper, OTT-style multiband compression."""
import numpy as np
from scipy import signal

from ..core import butter, db, hp1, to_stereo
from ..measure import true_peak_db
from .dynamics import _follow
from .saturation import _shape


def _oversampled(x, fn, factor=4):
    up = signal.resample_poly(x, factor, 1, axis=0)
    return signal.resample_poly(fn(up), 1, factor, axis=0)[:len(x)]


def _bands(x, low_hz, high_hz):
    """Low, mid and high bands that sum back to x exactly (Linkwitz-Riley 4th order at the two edges)."""
    low = butter(butter(x, low_hz, "low", 2), low_hz, "low", 2)
    high = butter(butter(x, high_hz, "high", 2), high_hz, "high", 2)
    return low, x - low - high, high


def fold(x, drive_db=6.0, bias=0.0, mix=1.0):
    """Wavefolder: past full scale the wave folds back on itself instead of flattening. Adds bright, glassy
    upper harmonics that move with level. bias makes it asymmetric (even harmonics). 4x oversampled."""
    x = to_stereo(x)
    peak = np.abs(x).max()
    if peak < 1e-12:
        return x.copy()
    g = db(drive_db)
    y = _oversampled(x / peak, lambda u: np.sin((u * g + bias) * np.pi / 2.0))
    y = hp1(y, 15.0)                                   # bias and asymmetric folding make DC
    y = y * (peak / max(np.abs(y).max(), 1e-12))
    return x * (1.0 - mix) + y * mix


def multiband_drive(x, low_hz=150.0, high_hz=2500.0, low_db=0.0, mid_db=9.0, high_db=4.0, kind="tanh", mix=1.0):
    """Saturate three bands separately: dirt in the mids without smearing the sub. Each driven band keeps its
    level (RMS); a band at 0 dB is untouched."""
    x = to_stereo(x)
    out = np.zeros_like(x)
    for band, drive in zip(_bands(x, low_hz, high_hz), (low_db, mid_db, high_db)):
        if drive <= 0:
            out += band
            continue
        g = db(drive)
        level = max(np.abs(band).max(), 1e-12)
        y = hp1(_oversampled(band / level, lambda u: _shape(u * g, kind)), 15.0)   # a lopsided wave makes DC
        out += y * np.sqrt(np.mean(band ** 2) / (np.mean(y ** 2) + 1e-30))    # same level: the drive changes timbre
    return x * (1.0 - mix) + out * mix


def clipper(x, drive_db=6.0, ceiling_db=-1.0, soft=0.0):
    """Drive into a hard ceiling. soft (0 to 1) rounds the corner. The true peak stays under the ceiling."""
    x = to_stereo(x)
    c = db(ceiling_db)
    g = db(drive_db)
    soft = float(np.clip(soft, 0.0, 1.0))
    y = _oversampled(x, lambda u: c * ((1.0 - soft) * np.clip(u * g / c, -1.0, 1.0) + soft * np.tanh(u * g / c)))
    over = true_peak_db(y) - ceiling_db
    return y * db(-over - 0.05) if over > 0 else y


def ott(x, amount=0.5, low_hz=88.0, high_hz=2500.0, up_db=12.0, down_ratio=4.0, mix=1.0):
    """Three-band upward and downward compression toward the middle: quiet detail comes up, loud parts come
    down. The squashed, forward sound of modern bass music. amount 0 to 1."""
    x = to_stereo(x)
    out = np.zeros_like(x)
    amount = float(np.clip(amount, 0.0, 1.0))
    slope = 1.0 - 1.0 / max(down_ratio, 1.0)
    for band in _bands(x, low_hz, high_hz):
        lvl = 20.0 * np.log10(_follow(np.abs(band).max(axis=1), 0.01, 0.1) + 1e-9)
        down = np.where(lvl > -20.0, -(lvl + 20.0) * slope, 0.0)
        fade_in = np.clip((lvl + 85.0) / 20.0, 0.0, 1.0)      # no lift for silence, eased in from -85 to -65 dBFS
        up = np.where(lvl < -40.0, np.minimum(up_db, (-40.0 - lvl) * slope), 0.0) * fade_in
        out += band * db((down + up) * amount)[:, None]
    return x * (1.0 - mix) + out * mix
