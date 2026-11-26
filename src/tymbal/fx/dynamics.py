"""Dynamics: compressor, sidechain ducking, limiter, master chain."""
import numpy as np
from numba import njit
from scipy import ndimage

from ..core import SR, db, hp1, secs, to_stereo
from ..measure import lufs

@njit(cache=True)
def _comp_gain(det, thr, ratio, knee, att, rel):
    n = len(det)
    out = np.empty(n)
    ca = np.exp(-1.0 / (att * SR))
    cr = np.exp(-1.0 / (rel * SR))
    env = 0.0
    for i in range(n):
        lvl = 20.0 * np.log10(det[i] + 1e-9)
        over = lvl - thr
        if over <= -knee * 0.5:
            gr = 0.0
        elif over >= knee * 0.5:
            gr = over * (1.0 - 1.0 / ratio)
        else:
            t = over + knee * 0.5
            gr = (1.0 - 1.0 / ratio) * t * t / (2.0 * knee)
        if gr > env:
            env = gr + (env - gr) * ca
        else:
            env = gr + (env - gr) * cr
        out[i] = env
    return out


def compress(x, threshold=-18.0, ratio=4.0, attack=0.01, release=0.12, knee=6.0,
             makeup=0.0, sidechain=None, mix=1.0):
    """Feed-forward compressor. Returns processed audio. sidechain: optional key signal."""
    x = to_stereo(x)
    key = to_stereo(sidechain) if sidechain is not None else x
    det = np.max(np.abs(key), axis=1)
    if len(det) < len(x):
        det = np.pad(det, (0, len(x) - len(det)))
    gr = _comp_gain(det[:len(x)], threshold, ratio, knee, attack, release)
    y = x * (10.0 ** ((makeup - gr) / 20.0))[:, None]
    return x * (1.0 - mix) + y * mix


def duck(x, key, depth_db=9.0, attack=0.004, release=0.18):
    """Sidechain pump: lower x while key is loud."""
    return _duck(x, key, depth_db, attack, release)


def _duck(x, key, depth_db, attack, release):
    x = to_stereo(x)
    k = np.max(np.abs(to_stereo(key)), axis=1)
    if len(k) < len(x):
        k = np.pad(k, (0, len(x) - len(k)))
    k = k[:len(x)]
    k = k / (np.max(k) + 1e-9)
    env = _follow(k, attack, release)
    env = np.clip(env * 1.4, 0.0, 1.0)
    g = db(-depth_db * env)
    return x * g[:, None]


@njit(cache=True)
def _follow(x, att, rel):
    n = len(x)
    out = np.empty(n)
    ca = np.exp(-1.0 / (att * SR))
    cr = np.exp(-1.0 / (rel * SR))
    e = 0.0
    for i in range(n):
        v = x[i]
        if v > e:
            e = v + (e - v) * ca
        else:
            e = v + (e - v) * cr
        out[i] = e
    return out


@njit(cache=True)
def _gate(det, thr, hold_n, rel):
    n = len(det)
    out = np.empty(n)
    c = np.exp(-1.0 / (rel * SR))
    g = 0.0
    left = 0
    for i in range(n):
        if det[i] > thr:
            left = hold_n
        if left > 0:
            left -= 1
            g = 1.0
        else:
            g *= c
        out[i] = g
    return out


def gate(x, key=None, threshold_db=-30.0, hold=0.2, release=0.03):
    """Noise gate. Opens while the key (default: the signal) is above threshold relative to its peak, then holds."""
    x = to_stereo(x)
    k = np.max(np.abs(to_stereo(x if key is None else key)), axis=1)
    k = np.pad(k, (0, max(0, len(x) - len(k))))[:len(x)]
    g = _gate(k, db(threshold_db) * (k.max() + 1e-12), secs(hold), release)
    return x * g[:, None]


def limit(x, ceiling_db=-1.0, lookahead=0.005, release=0.08, true_peak=False):
    """Transparent look-ahead limiter (offline, zero latency). true_peak limits the peaks between the samples
    too (measured 4x oversampled), which is what a dBTP ceiling means."""
    x = to_stereo(x)
    c = db(ceiling_db)
    if true_peak:
        from scipy import signal
        up = np.abs(signal.resample_poly(x, 4, 1, axis=0))
        up = np.pad(up, ((0, len(x) * 4 - len(up) if len(up) < len(x) * 4 else 0), (0, 0)))[:len(x) * 4]
        peak = up.reshape(len(x), 4, 2).max(axis=(1, 2))
    else:
        peak = np.max(np.abs(x), axis=1)
    g = np.minimum(1.0, c / (peak + 1e-12))
    L = secs(lookahead) | 1
    g = ndimage.minimum_filter1d(g, size=2 * L + 1, mode="nearest")
    g = _release(g, release)
    g = ndimage.uniform_filter1d(g, size=L, mode="nearest")
    return x * g[:, None]


@njit(cache=True)
def _release(g, rel):
    n = len(g)
    out = np.empty(n)
    c = np.exp(-1.0 / (rel * SR))
    v = 1.0
    for i in range(n):
        v = 1.0 + (v - 1.0) * c
        if g[i] < v:
            v = g[i]
        out[i] = v
    return out


def master(x, target_lufs=-14.0, ceiling_db=-1.0, glue=True):
    """Light bus glue -> loudness target -> limiter."""
    x = to_stereo(x)
    x = hp1(x, 22.0)
    if glue:
        x = compress(x, threshold=-16.0, ratio=2.0, attack=0.03, release=0.2, knee=8.0, makeup=1.5)
    x = x * db(target_lufs - lufs(x))
    x = limit(x, ceiling_db - 0.3)
    return x
