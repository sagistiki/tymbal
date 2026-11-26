"""Physical modelling: Karplus-Strong plucked string and modal (struck bar, bell, membrane) synthesis."""
import numpy as np
from numba import njit

from ..core import (SR, TAU, biquad, drift, env_adsr, env_gate, hp1, ladder, lp1, mtof, noise, osc_pulse,
                    osc_saw, osc_sine, osc_tri, place, secs, smooth, svf, to_stereo)


@njit(cache=True)
def _ks(exc, n, delay, b, rho):
    lp_delay = b / (1.0 - b)
    d = delay - lp_delay
    N = int(d - 0.5)
    if N < 2:
        N = 2
    frac = d - N
    C = (1.0 - frac) / (1.0 + frac)
    buf = np.zeros(N)
    out = np.empty(n)
    w = 0
    s = 0.0
    x1 = 0.0
    y1 = 0.0
    ne = len(exc)
    for i in range(n):
        z = buf[w]
        s = (1.0 - b) * z + b * s
        y = C * s + x1 - C * y1
        x1 = s
        y1 = y
        v = rho * y
        if i < ne:
            v += exc[i]
        buf[w] = v
        out[i] = v
        w += 1
        if w >= N:
            w = 0
    return out


KS_DEFAULT = dict(t60=3.0, bright=0.35, pick=0.18, hard=0.6, ring=2.0, release=0.25, damp_on_release=False,
                  body=((110, 2.5, 3.0), (220, 2.0, 2.0)), gain=0.6, decay_track=0.5,
                  exc="noise",      # "noise": filtered burst. "pluck": the string pulled into a triangle and let go
                  pair_cents=0.0,   # a second string this many cents sharp, for the slow beating of a real course
                  sub_lv=0.0,       # a sine at the fundamental under the string, for bass weight
                  pluck_noise=0.08) # how much finger/nail noise rides on the "pluck" shape (scaled by hard)


def ks_voice(f, dur, p, vel=1.0, seed=0):
    p = {**KS_DEFAULT, **p}
    rng = np.random.default_rng(seed + 7)
    t60 = p["t60"] * (130.0 / f) ** p["decay_track"]
    ring = dur + (p["release"] * 3 if p["damp_on_release"] else min(p["ring"], t60))
    n = secs(ring)
    b = float(np.clip(1.0 - p["bright"] - 0.25 * vel * p["bright"], 0.02, 0.95))
    cutoff = 600.0 + 9000.0 * p["hard"] * vel ** 1.5

    def string(fs):
        period = SR / fs
        ne = int(period) + 1
        if p["exc"] == "pluck":
            k = np.arange(ne) / ne
            apex = float(np.clip(p["pick"], 0.05, 0.95))
            e = np.where(k < apex, k / apex, (1.0 - k) / (1.0 - apex))
            e = e - e.mean() + rng.uniform(-1, 1, ne) * p["pluck_noise"] * p["hard"]
            exc = lp1(e, cutoff)
        else:
            e = rng.uniform(-1, 1, ne)
            e = lp1(lp1(e, cutoff), cutoff)
            exc = np.zeros(ne * 2)
            exc[:ne] = e
            k = max(1, int(p["pick"] * period))
            exc[k:k + ne] -= e * 0.9
        exc = exc / (np.max(np.abs(exc)) + 1e-9)
        return _ks(exc, n, period, b, 10.0 ** (-3.0 / (t60 * fs)))

    x = string(f)
    if p["pair_cents"]:
        x = 0.5 * (x + string(f * 2.0 ** (p["pair_cents"] / 1200.0)))
    if p["sub_lv"]:
        tt = np.arange(n) / SR
        x = x + p["sub_lv"] * np.sin(TAU * f * tt) * np.exp(-tt / (t60 / 6.9)) * np.clip(tt / 0.003, 0, 1)
    for fc, q, g in p["body"]:
        x = biquad(x, "peak", fc, q, g)
    x = hp1(x, 40.0)
    if p["damp_on_release"]:
        i0 = secs(dur)
        tail = np.arange(n - i0) / SR
        x[i0:] *= np.exp(-tail / (p["release"] / 4.6))
    x[-secs(0.02):] *= np.linspace(1, 0, secs(0.02))
    return to_stereo(x * p["gain"] * vel ** 0.7)


def ks_note(p):
    return lambda f, dur, vel, seed: ks_voice(f, dur, p, vel, seed)


MODAL_DEFAULT = dict(ref=261.63, decay_track=0.6, hard=0.35, thump=0.15, thump_fc=1800.0, ring=None,
                     damp_on_release=False, release=0.2, trem=0.0, trem_rate=5.0, gain=0.5, pitch_drop=0.0,
                     attack=0.0012,   # seconds for the partials to swell in: longer reads as cast metal, not a hit
                     beat_hz=0.0,     # each partial gets a twin this many Hz away: the slow beating of a real bell
                     fade=0.03)       # seconds of fade at the very end; long for sounds still ringing when cut


def modal_voice(f, dur, p, vel=1.0, seed=0):
    """Sum of decaying partials. p['modes']: (ratio, amp, t60 seconds at ref pitch)."""
    p = {**MODAL_DEFAULT, **p}
    rng = np.random.default_rng(seed + 9)
    scale = (p["ref"] / f) ** p["decay_track"]
    longest = max(m[2] for m in p["modes"]) * scale
    ring = p["ring"] if p["ring"] else longest
    total = dur + p["release"] * 3 if p["damp_on_release"] else max(dur, min(ring, 9.0))
    n = secs(total)
    t = np.arange(n) / SR
    x = np.zeros(n)
    bend = 1.0 + p["pitch_drop"] * np.exp(-t / 0.035) if p["pitch_drop"] else None
    for ratio, amp, t60 in p["modes"]:
        fk = f * ratio
        if fk > 0.45 * SR:
            continue
        tau = t60 * scale / 6.9
        a = amp * vel ** (p["hard"] * np.log2(max(ratio, 1.0)) * 1.5)
        if bend is not None:
            ph = TAU * np.cumsum(fk * bend) / SR
        else:
            ph = TAU * fk * t
        x += a * np.exp(-t / tau) * np.sin(ph + rng.random() * 0.3)
        if p["beat_hz"]:
            x += 0.5 * a * np.exp(-t / tau) * np.sin(ph + TAU * p["beat_hz"] * (1.0 + 0.37 * ratio) * t + rng.random() * 6.0)
    na = min(n, max(2, secs(p["attack"])))
    x[:na] *= np.linspace(0, 1, na)
    if p["thump"] > 0:
        nz = lp1(rng.standard_normal(n), p["thump_fc"]) * np.exp(-t / 0.005)
        x += nz * p["thump"] * vel * 3.0
    if p["trem"] > 0:
        x *= 1.0 - p["trem"] * (0.5 + 0.5 * np.sin(TAU * p["trem_rate"] * t))
    if p["damp_on_release"]:
        i0 = min(n - 1, secs(dur))
        x[i0:] *= np.exp(-np.arange(n - i0) / SR / (p["release"] / 4.6))
    nf = min(n, secs(p["fade"]))
    if nf > 0:
        x[-nf:] *= np.linspace(1, 0, nf)
    return to_stereo(x * p["gain"] * vel ** 0.8)


def modal_note(p):
    return lambda f, dur, vel, seed: modal_voice(f, dur, p, vel, seed)
