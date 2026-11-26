"""Movement and time: formant filter, flanger, comb, ring modulation, frequency shift, pump, stutter, tape stop.

Every period or length argument is named time...: inside a session it may be a note value ("1/8d").
"""
import numpy as np
from numba import njit
from scipy import signal

from ..core import SR, TAU, db, secs, svf, to_stereo

# First three formants (Hz) of sung vowels, the usual textbook averages for an adult voice
VOWELS = {"a": (800.0, 1150.0, 2900.0), "e": (400.0, 1600.0, 2700.0), "i": (270.0, 2300.0, 3000.0),
          "o": (450.0, 800.0, 2830.0), "u": (325.0, 700.0, 2530.0)}
_FORMANT_GAINS = (1.0, 0.6, 0.35)


def formant(x, vowels="aoia", time=0.5, q=8.0, mix=1.0):
    """A talking filter: three band-passes at vowel formants, gliding through `vowels` once every `time`
    seconds and back to the first. The vowel part of a growl or a wah."""
    x = to_stereo(x)
    vs = [VOWELS[v] for v in vowels.lower() if v in VOWELS]
    if not vs:
        raise ValueError(f"formant needs vowels from 'aeiou', not '{vowels}'")
    n = len(x)
    pos = (np.arange(n) / SR / max(float(time), 1e-3)) % 1.0 * len(vs)
    i0 = np.floor(pos).astype(int) % len(vs)
    i1 = (i0 + 1) % len(vs)
    frac = pos - np.floor(pos)
    res = float(np.clip(1.0 - 1.0 / max(q, 1.0), 0.0, 0.94))
    wet = np.zeros_like(x)
    table = np.array(vs)
    for k, gain in enumerate(_FORMANT_GAINS):
        fc = table[i0, k] * (table[i1, k] / table[i0, k]) ** frac
        for c in range(2):
            wet[:, c] += gain * svf(np.ascontiguousarray(x[:, c]), fc, res, 1)
    wet *= np.sqrt(np.mean(x ** 2) / (np.mean(wet ** 2) + 1e-20))
    return x * (1.0 - mix) + wet * mix


@njit(cache=True)
def _flange(x, d, fb):
    n = len(x)
    y = np.zeros(n)
    for i in range(n):
        p = i - d[i]
        j = int(np.floor(p))
        f = p - j
        back = 0.0
        if j >= 0:
            back = y[j] * (1.0 - f)
            if j + 1 < i:
                back += y[j + 1] * f
        y[i] = x[i] + fb * back
    return y


def flanger(x, time=4.0, depth_ms=2.0, base_ms=1.0, feedback=0.6, mix=0.5):
    """A short swept delay with feedback: the jet-plane comb that rises and falls once every `time` seconds."""
    x = to_stereo(x)
    t = np.arange(len(x)) / SR
    out = np.empty_like(x)
    fb = float(np.clip(feedback, -0.95, 0.95))
    for c in range(2):
        d = (base_ms + depth_ms * (0.5 + 0.5 * np.sin(TAU * t / max(float(time), 1e-3) + c * 0.6))) * 0.001 * SR
        out[:, c] = _flange(np.ascontiguousarray(x[:, c]), d, fb) * (1.0 - abs(fb) * 0.5)
    return x * (1.0 - mix) + out * mix


@njit(cache=True)
def _comb(x, delay, fb, damp):
    n = len(x)
    y = np.zeros(n)
    lp = 0.0
    for i in range(n):
        back = y[i - delay] if i >= delay else 0.0
        lp = back * (1.0 - damp) + lp * damp
        y[i] = x[i] + fb * lp
    return y


def comb(x, freq=220.0, feedback=0.8, damp=0.3, mix=0.5):
    """A feedback comb tuned to `freq`: metal, pipes and buzz out of noise or drums."""
    x = to_stereo(x)
    delay = max(1, int(round(SR / max(float(freq), 20.0))))
    fb = float(np.clip(feedback, -0.98, 0.98))
    wet = np.stack([_comb(np.ascontiguousarray(x[:, c]), delay, fb, float(np.clip(damp, 0.0, 0.99)))
                    for c in range(2)], axis=1)
    wet *= np.sqrt(np.mean(x ** 2) / (np.mean(wet ** 2) + 1e-20))
    return x * (1.0 - mix) + wet * mix


def ringmod(x, freq=300.0, mix=1.0):
    """Multiply by a sine: the tone splits into sum and difference frequencies. Clangy, robotic."""
    x = to_stereo(x)
    t = np.arange(len(x)) / SR
    return x * (1.0 - mix) + x * np.sin(TAU * freq * t)[:, None] * mix


def freqshift(x, shift=50.0, mix=1.0):
    """Move every frequency by the same number of Hz (not a pitch shift): harmonics stop lining up."""
    x = to_stereo(x)
    t = np.arange(len(x)) / SR
    rot = np.exp(1j * TAU * shift * t)[:, None]
    wet = np.real(signal.hilbert(x, axis=0) * rot)
    return x * (1.0 - mix) + wet * mix


def pump(x, time=0.5, depth_db=12.0, release=0.35, offset=0.0):
    """Volume that ducks at the start of every period and comes back over `release` of it: the sidechain
    pump without a key track."""
    x = to_stereo(x)
    period = max(float(time), 1e-3)
    phase = ((np.arange(len(x)) / SR - offset) % period) / period
    rel = max(float(release), 1e-3)
    g_db = -depth_db * np.clip(1.0 - phase / rel, 0.0, 1.0) ** 2
    c = np.exp(-1.0 / (0.0015 * SR))                     # 1.5 ms smoothing: the dip starts without a click
    g = signal.lfilter([1.0 - c], [1.0, -c], db(g_db), zi=[db(g_db[0]) * c])[0]
    return x * g[:, None]


def _seam(seg, ms=1.5):
    k = min(len(seg) // 2, secs(ms / 1000.0))
    if k > 0:
        r = np.linspace(0.0, 1.0, k)[:, None]
        seg = seg.copy()
        seg[:k] *= r
        seg[-k:] *= r[::-1]
    return seg


def stutter(x, at=0.0, time=0.125, repeats=4):
    """From `at` seconds, play the next `time` seconds `repeats` times, then carry on. The piece gets longer
    by (repeats - 1) x time."""
    x = to_stereo(x)
    a, n = secs(at), secs(time)
    seg = _seam(x[a:a + n])
    return np.vstack([x[:a], *([seg] * max(int(repeats), 1)), x[a + n:]])


def tapestop(x, at=0.0, time=0.5):
    """From `at` seconds the tape slows to a stop over `time` seconds: pitch and speed fall together,
    then silence. Same length as the input."""
    x = to_stereo(x)
    a, n = secs(at), max(1, secs(time))
    y = np.zeros_like(x)
    y[:a] = x[:a]
    tau = np.arange(min(n, len(x) - a)) / SR
    T = n / SR
    pos = a + (tau - tau ** 2 / (2.0 * T)) * SR
    amp = np.sqrt(np.clip(1.0 - tau / T, 0.0, 1.0))
    for c in range(2):
        y[a:a + len(tau), c] = np.interp(pos, np.arange(len(x)), x[:, c]) * amp
    return y


def filter_sweep(x, start=0.0, time=4.0, f_from=200.0, f_to=12000.0, res=0.3):
    """A low-pass that moves from f_from to f_to (on a log scale) over `time` seconds from `start`, then
    stays: the build that opens a pad or a whole bus."""
    x = to_stereo(x)
    t = np.arange(len(x)) / SR
    k = np.clip((t - float(start)) / max(float(time), 1e-3), 0.0, 1.0)
    fc = float(f_from) * (float(f_to) / float(f_from)) ** k
    r = float(np.clip(res, 0.0, 0.94))
    return np.stack([svf(np.ascontiguousarray(x[:, c]), fc, r, 0) for c in range(2)], axis=1)
