"""Wavetable engine: band-limited tables built per note, scanned by envelope and LFO."""
import numpy as np
from numba import njit

from ..core import (SR, TAU, biquad, drift, env_adsr, env_gate, hp1, ladder, lp1, mtof, noise, osc_pulse,
                    osc_saw, osc_sine, osc_tri, place, secs, smooth, svf, to_stereo)
from .play import line_arrays


_VOWELS = {  # formant frequencies (Hz) and gains
    "a": ((800, 1150, 2900), (1.0, 0.5, 0.25)),
    "e": ((400, 1700, 2600), (1.0, 0.35, 0.25)),
    "i": ((300, 2200, 3000), (1.0, 0.25, 0.3)),
    "o": ((450, 800, 2830), (1.0, 0.45, 0.12)),
    "u": ((325, 700, 2700), (1.0, 0.3, 0.08)),
}


def make_tables(kind, f0, n_frames=24, size=2048):
    """Band-limited wavetable frames for a given pitch (additive -> inverse FFT)."""
    H = int(max(1, min(size // 2 - 1, 0.42 * SR / f0)))
    h = np.arange(1, H + 1)
    fr = h * f0
    A = np.zeros((n_frames, H))
    for k in range(n_frames):
        x = k / (n_frames - 1)
        saw = 1.0 / h
        if kind == "formant":
            fc = 220.0 * (3400.0 / 220.0) ** x
            A[k] = saw * (0.18 + np.exp(-0.5 * (np.log2(fr / fc) / 0.42) ** 2) * 2.2)
        elif kind == "vowel":
            seq = "uoaei"
            pos = x * (len(seq) - 1)
            i0 = min(int(pos), len(seq) - 2)
            w = pos - i0
            (fa, ga), (fb, gb) = _VOWELS[seq[i0]], _VOWELS[seq[i0 + 1]]
            env = np.full(H, 0.05)
            for j in range(3):
                fj = fa[j] * (fb[j] / fa[j]) ** w
                gj = ga[j] * (1 - w) + gb[j] * w
                env += gj * np.exp(-0.5 * (np.log2(fr / fj) / 0.22) ** 2)
            A[k] = saw ** 0.8 * env
        elif kind == "morph":  # sine-ish -> hollow square -> full saw
            slope = 2.6 - 1.7 * x
            even = np.where(h % 2 == 0, np.clip(x * 2.0 - 0.6, 0, 1), 1.0)
            A[k] = (1.0 / h ** slope) * even
        elif kind == "digital":  # moving spectral comb: glassy / PPG flavour
            comb = 0.5 + 0.5 * np.cos(np.pi * h * (0.06 + 0.42 * x))
            A[k] = saw ** 0.9 * (0.08 + comb ** 3)
        else:
            raise ValueError(kind)
    spec = np.zeros((n_frames, size // 2 + 1), dtype=complex)
    spec[:, 1:H + 1] = -0.5j * A * size
    tables = np.fft.irfft(spec, n=size, axis=1)
    tables /= np.sqrt(np.mean(tables ** 2, axis=1, keepdims=True)) + 1e-12
    return tables * 0.5


@njit(cache=True)
def _wt_read(tables, freq, pos, ph):
    F, N = tables.shape
    n = len(freq)
    out = np.empty(n)
    for i in range(n):
        p = pos[i] * (F - 1)
        if p < 0.0:
            p = 0.0
        f0 = int(p)
        if f0 > F - 2:
            f0 = F - 2
        fr = p - f0
        x = ph * N
        i0 = int(x)
        fx = x - i0
        if i0 >= N:
            i0 = N - 1
        i1 = i0 + 1
        if i1 >= N:
            i1 = 0
        a = tables[f0, i0] * (1.0 - fx) + tables[f0, i1] * fx
        b = tables[f0 + 1, i0] * (1.0 - fx) + tables[f0 + 1, i1] * fx
        out[i] = a * (1.0 - fr) + b * fr
        ph += freq[i] / SR
        if ph >= 1.0:
            ph -= 1.0
    return out


WT_DEFAULT = dict(
    table="formant", unison=2, detune=10.0, spread=0.9, pos=0.2, pos_env=0.0, pos_lfo=0.0, pos_rate=0.2,
    pa=0.005, pd=0.5, ps=0.0, pr=0.3, cutoff=12000.0, res=0.1, env_amt=0.0, keytrack=0.3,
    fa=0.003, fd=0.3, fs=0.3, fr=0.3, aa=0.005, ad=0.3, as_=0.8, ar=0.3,
    vib=0.0, vib_rate=5.5, vib_delay=0.25, drift=2.5, vel_amp=0.6, vel_pos=0.3, gain=1.0, sub_lv=0.0,
    sub_oct=-1,      # octave of the sine layer: -1 an octave under the note, 0 on the note itself
)


def wt_voice(freq, gate, p, vel=1.0, seed=0):
    p = {**WT_DEFAULT, **p}
    n = len(freq)
    rng = np.random.default_rng(seed + 3)
    t = np.arange(n) / SR
    tables = make_tables(p["table"], float(np.max(freq)) * 1.03)
    semis = drift(n, rng, p["drift"])
    if p["vib"] > 0:
        semis = semis + p["vib"] * np.sin(TAU * p["vib_rate"] * t) * np.clip((t - p["vib_delay"]) / 0.4, 0, 1)
    f = freq * 2.0 ** (semis / 12.0)
    penv = env_gate(gate, p["pa"], p["pd"], p["ps"], p["pr"])
    vscale = 1.0 - p["vel_pos"] * (1.0 - vel)
    pos = p["pos"] + p["pos_env"] * penv * vscale + p["pos_lfo"] * np.sin(TAU * p["pos_rate"] * t + rng.random() * TAU)
    pos = np.clip(pos, 0.0, 1.0)
    U = int(p["unison"])
    L = np.zeros(n)
    R = np.zeros(n)
    for u in range(U):
        d = (2.0 * u / (U - 1) - 1.0) if U > 1 else 0.0
        v = _wt_read(tables, f * 2.0 ** (d * p["detune"] / 1200.0), pos, rng.random())
        pn = d * p["spread"] * (1.0 if u % 2 == 0 else -1.0)
        a = (pn + 1.0) * np.pi / 4.0
        L += v * np.cos(a)
        R += v * np.sin(a)
    L /= np.sqrt(U)
    R /= np.sqrt(U)
    if p["sub_lv"] > 0:
        s = osc_sine(f * 2.0 ** p["sub_oct"]) * p["sub_lv"] * 0.6
        L += s
        R += s
    fenv = env_gate(gate, p["fa"], p["fd"], p["fs"], p["fr"])
    cut = np.clip(p["cutoff"] * 2.0 ** (p["env_amt"] * fenv + p["keytrack"] * np.log2(np.maximum(f, 1.0) / 261.63)),
                  30.0, 19000.0)
    L = svf(L, cut, p["res"], 0)
    R = svf(R, cut, p["res"], 0)
    amp = env_gate(gate, p["aa"], p["ad"], p["as_"], p["ar"]) * np.power(vel, p["vel_amp"]) * p["gain"]
    return np.stack([L * amp, R * amp], axis=1)


def wt_note(p):
    q = {**WT_DEFAULT, **p}

    def voice(f, dur, vel, seed):
        n = secs(dur + q["ar"] * 1.3 + 0.05)
        gate = np.zeros(n)
        gate[:secs(dur)] = 1.0
        return wt_voice(np.full(n, f), gate, q, vel, seed)
    return voice


def wt_line(p, notes, total, glide=0.0):
    f, gate, vel = line_arrays(notes, total, glide)
    return wt_voice(f, gate, p, vel, 0)
