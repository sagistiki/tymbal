"""Stereo, ping-pong and tape-style delay."""
import numpy as np
from numba import njit

from ..core import SR, TAU, secs, to_stereo

@njit(cache=True)
def _delay(xl, xr, n_out, dl, dr, fb, lpc, hpc, pingpong, drive, mod_depth, mod_rate):
    cap = 1
    while cap < int(max(dl, dr) + mod_depth) + 8:
        cap *= 2
    mask = cap - 1
    bl = np.zeros(cap)
    br = np.zeros(cap)
    outl = np.zeros(n_out)
    outr = np.zeros(n_out)
    lpl = 0.0
    lpr = 0.0
    hpl = 0.0
    hpr = 0.0
    nx = len(xl)
    for i in range(n_out):
        w = i & mask
        il = xl[i] if i < nx else 0.0
        ir = xr[i] if i < nx else 0.0
        m = mod_depth * np.sin(TAU * mod_rate * i / SR) if mod_depth > 0.0 else 0.0
        d = dl + m
        di = int(d)
        fr = d - di
        rl = bl[(i - di) & mask] * (1.0 - fr) + bl[(i - di - 1) & mask] * fr
        d = dr + m * 0.8
        di = int(d)
        fr = d - di
        rr = br[(i - di) & mask] * (1.0 - fr) + br[(i - di - 1) & mask] * fr
        # filters inside the loop
        lpl = rl * (1.0 - lpc) + lpl * lpc
        lpr = rr * (1.0 - lpc) + lpr * lpc
        hpl = lpl * (1.0 - hpc) + hpl * hpc
        hpr = lpr * (1.0 - hpc) + hpr * hpc
        fl = lpl - hpl
        fr2 = lpr - hpr
        if drive > 0.0:
            fl = np.tanh(fl * (1.0 + drive * 2.0)) / (1.0 + drive * 0.6)
            fr2 = np.tanh(fr2 * (1.0 + drive * 2.0)) / (1.0 + drive * 0.6)
        outl[i] = fl
        outr[i] = fr2
        if pingpong:
            bl[w] = (il + ir) * 0.5 + fr2 * fb
            br[w] = fl * fb
        else:
            bl[w] = il + fl * fb
            br[w] = ir + fr2 * fb
    return outl, outr


def delay(x, time_l=0.375, time_r=None, feedback=0.4, lowpass=5000.0, highpass=200.0,
          pingpong=False, drive=0.0, wow=0.0, wow_rate=0.7, mix=0.3, tail=None):
    """Stereo / ping-pong / tape-style delay. Times in seconds."""
    x = to_stereo(x)
    if time_r is None:
        time_r = time_l
    if tail is None:
        tail = min(8.0, max(time_l, time_r) * (2 + 12 * feedback))
    n_out = len(x) + secs(tail)
    lpc = float(np.exp(-TAU * lowpass / SR))
    hpc = float(np.exp(-TAU * highpass / SR))
    wl, wr = _delay(x[:, 0].copy(), x[:, 1].copy(), n_out, time_l * SR, time_r * SR, feedback,
                    lpc, hpc, pingpong, drive, wow * 0.001 * SR, wow_rate)
    out = np.zeros((n_out, 2))
    out[:len(x)] = x
    return out + np.stack([wl, wr], axis=1) * mix
