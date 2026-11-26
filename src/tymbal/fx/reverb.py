"""Reverbs: a Dattorro plate and a 16-line feedback delay network (room, hall, cathedral)."""
import numpy as np
from numba import njit

from ..core import SR, TAU, butter, db, hp1, secs, to_stereo
from .dynamics import compress, duck, gate
from .saturation import saturate

# Dattorro, "Effect Design Part 1: Reverberator and Other Filters" (1997).
_PLATE_SR = 29761.0


@njit(cache=True)
def _plate(x, n_out, L, decay, damping, bandwidth, exc, pre):
    cap = 1
    while cap < np.max(L) + int(exc) + 8 + pre:
        cap *= 2
    mask = cap - 1
    B = np.zeros((13, cap))
    # buffers: 0 predelay, 1-4 input allpass, 5 mod-ap L, 6 delay 4453, 7 ap 1800,
    #          8 delay 3720, 9 mod-ap R, 10 delay 4217, 11 ap 2656, 12 delay 3163
    outl = np.zeros(n_out)
    outr = np.zeros(n_out)
    bw = 0.0
    dl = 0.0
    dr = 0.0
    nx = len(x)
    lfo_inc = TAU * 0.9 / SR
    for i in range(n_out):
        w = i & mask
        xin = x[i] if i < nx else 0.0
        B[0, w] = xin
        v = B[0, (i - pre) & mask]
        bw = v * bandwidth + bw * (1.0 - bandwidth)
        v = bw
        # input diffusion
        for a in range(4):
            g = 0.75 if a < 2 else 0.625
            d = B[1 + a, (i - L[a]) & mask]
            vin = v - g * d
            B[1 + a, w] = vin
            v = d + g * vin
        # cross feedback (read before write)
        fb_r = B[12, (i - L[11]) & mask]
        fb_l = B[8, (i - L[7]) & mask]
        # ---- left half
        a_in = v + decay * fb_r
        dm = L[4] + exc * np.sin(i * lfo_inc)
        di = int(dm)
        fr = dm - di
        d = B[5, (i - di) & mask] * (1.0 - fr) + B[5, (i - di - 1) & mask] * fr
        vin = a_in + 0.7 * d
        B[5, w] = vin
        y = d - 0.7 * vin
        B[6, w] = y
        y = B[6, (i - L[5]) & mask]
        dl = y * (1.0 - damping) + dl * damping
        y = dl * decay
        d = B[7, (i - L[6]) & mask]
        vin = y - 0.5 * d
        B[7, w] = vin
        y = d + 0.5 * vin
        B[8, w] = y
        # ---- right half
        a_in = v + decay * fb_l
        dm = L[8] + exc * np.sin(i * lfo_inc * 1.13 + 1.7)
        di = int(dm)
        fr = dm - di
        d = B[9, (i - di) & mask] * (1.0 - fr) + B[9, (i - di - 1) & mask] * fr
        vin = a_in + 0.7 * d
        B[9, w] = vin
        y = d - 0.7 * vin
        B[10, w] = y
        y = B[10, (i - L[9]) & mask]
        dr = y * (1.0 - damping) + dr * damping
        y = dr * decay
        d = B[11, (i - L[10]) & mask]
        vin = y - 0.5 * d
        B[11, w] = vin
        y = d + 0.5 * vin
        B[12, w] = y
        # ---- output taps
        outl[i] = 0.6 * (B[10, (i - L[12]) & mask] + B[10, (i - L[13]) & mask]
                         - B[11, (i - L[14]) & mask] + B[12, (i - L[15]) & mask]
                         - B[6, (i - L[16]) & mask] - B[7, (i - L[17]) & mask]
                         - B[8, (i - L[18]) & mask])
        outr[i] = 0.6 * (B[6, (i - L[19]) & mask] + B[6, (i - L[20]) & mask]
                         - B[7, (i - L[21]) & mask] + B[8, (i - L[22]) & mask]
                         - B[10, (i - L[23]) & mask] - B[11, (i - L[24]) & mask]
                         - B[12, (i - L[25]) & mask])
    return outl, outr


def plate(x, decay=0.6, damping=0.35, predelay=0.012, size=1.0, mix=0.25,
          lowcut=180.0, highcut=9000.0, tail=None, bandwidth=0.9):
    """Plate reverb. decay 0..0.95, damping 0..0.9, size scales all delay lengths."""
    x = to_stereo(x)
    s = SR / _PLATE_SR * size
    raw = [142, 107, 379, 277, 672, 4453, 1800, 3720, 908, 4217, 2656, 3163,
           266, 2974, 1913, 1996, 1990, 187, 1066, 353, 3627, 1228, 2673, 2111, 335, 121]
    L = np.array([max(1, int(round(v * s))) for v in raw], dtype=np.int64)
    if tail is None:
        tail = 1.0 + 6.0 * decay * size
    n_out = len(x) + secs(tail)
    wl, wr = _plate(x.mean(axis=1), n_out, L, decay, damping, bandwidth, 12.0 * s, secs(predelay))
    wet = np.stack([wl, wr], axis=1)
    wet = hp1(wet, lowcut)
    wet = butter(wet, highcut, "low", 2)
    out = np.zeros((n_out, 2))
    out[:len(x)] = x * (1.0 - mix)
    return out + wet * mix * 1.6


@njit(cache=True)
def _allpass(x, d, g):
    n = len(x)
    buf = np.zeros(d)
    out = np.empty(n)
    w = 0
    for i in range(n):
        z = buf[w]
        vin = x[i] - g * z
        buf[w] = vin
        out[i] = z + g * vin
        w += 1
        if w >= d:
            w = 0
    return out


@njit(cache=True)
def _fdn16(xl, xr, n_out, D, G, damp, mod_depth, mod_rate):
    N = 16
    cap = 1
    while cap < np.max(D) + int(mod_depth) + 8:
        cap *= 2
    mask = cap - 1
    buf = np.zeros((N, cap))
    lp = np.zeros(N)
    v = np.zeros(N)
    outl = np.zeros(n_out)
    outr = np.zeros(n_out)
    nx = len(xl)
    sc = 0.25  # 1/sqrt(16)
    for i in range(n_out):
        w = i & mask
        il = xl[i] if i < nx else 0.0
        ir = xr[i] if i < nx else 0.0
        for k in range(N):
            if k < 6 and mod_depth > 0.0:
                dm = D[k] + mod_depth * np.sin(TAU * mod_rate * (1.0 + 0.17 * k) * i / SR + k * 1.3)
                di = int(dm)
                fr = dm - di
                r = buf[k, (i - di) & mask] * (1.0 - fr) + buf[k, (i - di - 1) & mask] * fr
            else:
                r = buf[k, (i - D[k]) & mask]
            lp[k] = r * (1.0 - damp) + lp[k] * damp
            v[k] = lp[k] * G[k]
        sl = 0.0
        sr = 0.0
        for k in range(N):
            sgn = 1.0 if (k % 4) < 2 else -1.0
            if k % 2 == 0:
                sl += v[k] * sgn
            else:
                sr += v[k] * sgn
        outl[i] = sl
        outr[i] = sr
        # fast Walsh-Hadamard mixing
        h = 1
        while h < N:
            j = 0
            while j < N:
                for m in range(j, j + h):
                    a = v[m]
                    b = v[m + h]
                    v[m] = a + b
                    v[m + h] = a - b
                j += 2 * h
            h *= 2
        for k in range(N):
            inj = il if k % 2 == 0 else ir
            buf[k, w] = v[k] * sc + inj
    return outl, outr


_FDN_RATIOS = np.array([1.000, 1.093, 1.187, 1.279, 1.381, 1.493, 1.601, 1.723,
                        1.847, 1.973, 2.111, 2.251, 2.399, 2.557, 2.719, 2.887])


def _odd(n):
    n = int(round(n))
    return n if n % 2 == 1 else n + 1


def fdn_reverb(x, rt60=1.6, size_ms=22.0, damping=0.3, predelay=0.01, mix=0.25,
               mod=4.0, mod_rate=0.35, lowcut=150.0, highcut=10000.0, diffusion=0.65, tail=None):
    """16-line feedback delay network: room / hall / long cinematic spaces."""
    x = to_stereo(x)
    D = np.array([_odd(size_ms * 0.001 * SR * r) for r in _FDN_RATIOS], dtype=np.int64)
    G = 10.0 ** (-3.0 * D / (SR * rt60))
    if tail is None:
        tail = rt60 * 1.3 + predelay + 0.3
    n_out = len(x) + secs(tail)
    pre = secs(predelay)
    src = np.zeros((len(x) + pre, 2))
    src[pre:] = x
    ch = []
    for c, offs in ((0, 0), (1, 23)):
        s = src[:, c]
        for d_ms, g in ((4.77, diffusion), (3.59, diffusion), (12.73, diffusion * 0.9), (9.31, diffusion * 0.9)):
            s = _allpass(s, int(d_ms * 0.001 * SR) + offs, g)
        ch.append(s)
    wl, wr = _fdn16(ch[0], ch[1], n_out, D, G, damping, float(mod), mod_rate)
    wet = np.stack([wl, wr], axis=1) * 0.22
    wet = hp1(wet, lowcut)
    wet = butter(wet, highcut, "low", 2)
    out = np.zeros((n_out, 2))
    out[:len(x)] = x * (1.0 - mix)
    return out + wet * mix


# convenience spaces --------------------------------------------------------
def room(x, mix=0.18):
    return fdn_reverb(x, rt60=0.55, size_ms=9.0, damping=0.35, predelay=0.004, mix=mix, mod=2.0, highcut=9000)


def hall(x, mix=0.28):
    return fdn_reverb(x, rt60=2.6, size_ms=31.0, damping=0.38, predelay=0.022, mix=mix, mod=5.0, highcut=8500)


def cathedral(x, mix=0.35):
    return fdn_reverb(x, rt60=6.5, size_ms=47.0, damping=0.5, predelay=0.04, mix=mix, mod=7.0, highcut=6000, lowcut=200)


def rumble(x, rt60=1.1, drive_db=12.0, lowpass=180.0, level_db=-9.0, squash=8.0, duck_db=10.0):
    """The techno-kick rumble: the dry hit stays clean, and under it sits its own reverb, squashed by a
    compressor, distorted and low-passed. Distortion touches the reverb only."""
    x = to_stereo(x)
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    wet = fdn_reverb(x, rt60=rt60, size_ms=33.0, damping=0.6, predelay=0.02, mix=1.0, lowcut=20.0, highcut=600.0)
    if peak == 0.0:
        return np.zeros_like(wet)
    # the squash and the distortion work on a normalised copy; the result is put back at the input's level,
    # so level_db is the rumble's level relative to the peak of what was fed in
    wet = wet / (np.max(np.abs(wet)) + 1e-9)
    wet = compress(wet, threshold=-30.0, ratio=squash, attack=0.002, release=0.15, knee=4.0, makeup=18.0)
    wet = butter(saturate(wet, drive_db, "tanh"), lowpass, "low", 2)
    wet = to_stereo(wet.mean(axis=1))
    if duck_db:
        wet = duck(wet, x, duck_db, 0.002, 0.11)
    out = np.zeros_like(wet)
    out[:len(x)] = x
    return out + wet * db(level_db) * peak


def gated_reverb(x, decay=0.75, hold=0.25, mix=0.5, threshold_db=-18.0, release=0.03, size=1.2):
    """The 80s drum sound: a big plate that is cut off by a gate keyed from the dry hit."""
    x = to_stereo(x)
    n = len(x) + secs(hold + 0.15)
    dry = np.zeros((n, 2))
    dry[:len(x)] = x
    wet = plate(dry, decay=decay, mix=1.0, size=size, tail=0.0)[:n]
    return dry * (1.0 - mix * 0.5) + gate(wet, key=dry, threshold_db=threshold_db, hold=hold, release=release) * mix
