"""Subtractive (virtual analog) engine: two oscillators, sub, noise, ladder or state-variable filter."""
import numpy as np
from numba import njit
from scipy import signal

from ..core import (SR, TAU, biquad, butter, drift, env_adsr, env_gate, hp1, ladder, lp1, mtof, noise, osc_pulse,
                    osc_saw, osc_sine, osc_sync, osc_tri, place, secs, smooth, svf, to_stereo)
from .play import line_arrays


SUB_DEFAULT = dict(
    osc1="saw", osc1_lv=1.0, osc2="saw", osc2_lv=0.0, osc2_semi=0.0, osc2_cents=7.0,
    sub_lv=0.0, sub_wave="sine", noise_lv=0.0, pw=0.5, pwm=0.0, pwm_rate=0.5,
    unison=1, detune=0.0, spread=0.8,
    filt="ladder", cutoff=2000.0, res=0.2, drive=0.2, env_amt=2.0, keytrack=0.5, vel_env=0.5,
    fa=0.003, fd=0.3, fs=0.3, fr=0.3, aa=0.003, ad=0.3, as_=0.8, ar=0.25,
    lfo_rate=0.0, lfo_cut=0.0, vib=0.0, vib_rate=5.5, vib_delay=0.25, drift=3.0, vel_amp=0.6, gain=1.0,
    sync=0.0,        # > 0: oscillator 1 is a saw hard-synced to the note, its own pitch this many semitones above
    sync_env=0.0,    # extra semitones on the synced oscillator at note start, falling over sync_decay seconds
    sync_decay=0.4,
    hpf=0.0,         # static high-pass in Hz after the filter (0 = off): thins the low end like a Juno's HPF
    fold=0.0,        # > 0: the oscillators are driven this hard into a wavefolder before the filter (0 = off)
    fold_bias=0.0,   # offset into the folder: asymmetric folds, even harmonics
)


def _wave(kind, f, rng, t, p):
    if kind == "saw":
        return osc_saw(f, rng.random())
    if kind == "pulse":
        pw = np.clip(p["pw"] + p["pwm"] * np.sin(TAU * p["pwm_rate"] * t + rng.random() * TAU), 0.05, 0.95)
        return osc_pulse(f, pw, rng.random())
    if kind == "tri":
        return osc_tri(f, rng.random())
    return osc_sine(f, rng.random())


def _fold(x, amount, bias):
    """Sine wavefolder, 4x oversampled so the new harmonics do not alias."""
    up = signal.resample_poly(x, 4, 1)
    y = signal.resample_poly(np.sin((up * amount + bias) * np.pi / 2.0), 1, 4)[:len(x)]
    y = y - y.mean()
    return y * np.sqrt(np.mean(x ** 2) / (np.mean(y ** 2) + 1e-30))      # same level: the fold changes timbre


def sub_voice(freq, gate, p, vel=1.0, seed=0):
    """freq, gate: per-sample arrays. vel: scalar or array. Returns (n,2)."""
    p = {**SUB_DEFAULT, **p}
    n = len(freq)
    rng = np.random.default_rng(seed + 11)
    t = np.arange(n) / SR
    semis = drift(n, rng, p["drift"])
    if p["vib"] > 0:
        semis = semis + p["vib"] * np.sin(TAU * p["vib_rate"] * t) * np.clip((t - p["vib_delay"]) / 0.4, 0, 1)
    f = freq * 2.0 ** (semis / 12.0)
    U = int(p["unison"])
    L = np.zeros(n)
    R = np.zeros(n)
    for u in range(U):
        pos = (2.0 * u / (U - 1) - 1.0) if U > 1 else 0.0
        fu = f * 2.0 ** (pos * p["detune"] / 1200.0)
        if p["sync"] > 0:
            semis_up = p["sync"] + (p["sync_env"] * env_gate(gate, 0.003, p["sync_decay"], 0.0, 0.2) if p["sync_env"] else 0.0)
            v = osc_sync(fu, fu * 2.0 ** (semis_up / 12.0), rng.random()) * p["osc1_lv"]
        else:
            v = _wave(p["osc1"], fu, rng, t, p) * p["osc1_lv"]
        if p["osc2_lv"] > 0:
            f2 = fu * 2.0 ** ((p["osc2_semi"] + p["osc2_cents"] / 100.0) / 12.0)
            v = v + _wave(p["osc2"], f2, rng, t, p) * p["osc2_lv"]
        pn = pos * p["spread"] * (1.0 if u % 2 == 0 else -1.0)
        a = (pn + 1.0) * np.pi / 4.0
        L += v * np.cos(a)
        R += v * np.sin(a)
    norm = 1.0 / np.sqrt(U) * (1.0 if U > 1 else 0.7071)
    L *= norm
    R *= norm
    c = np.zeros(n)
    if p["sub_lv"] > 0:
        fs_ = f * 0.5
        c += (osc_sine(fs_) if p["sub_wave"] == "sine" else osc_pulse(fs_, np.full(n, 0.5), 0.0)) * p["sub_lv"] * 0.7
    if p["noise_lv"] > 0:
        c += noise(n, rng) * p["noise_lv"] * 0.4
    L += c
    R += c
    if p["fold"] > 0:
        L, R = (_fold(ch, p["fold"], p["fold_bias"]) for ch in (L, R))
    fenv = env_gate(gate, p["fa"], p["fd"], p["fs"], p["fr"])
    amt = p["env_amt"] * (1.0 - p["vel_env"] * (1.0 - vel))
    octs = amt * fenv + p["keytrack"] * np.log2(np.maximum(f, 1.0) / 261.63)
    if p["lfo_rate"] > 0:
        octs = octs + p["lfo_cut"] * np.sin(TAU * p["lfo_rate"] * t + rng.random() * TAU)
    cut = np.clip(p["cutoff"] * 2.0 ** octs, 25.0, 19000.0)
    mono_patch = U == 1
    chans = [L] if mono_patch else [L, R]
    outs = []
    for ch in chans:
        if p["filt"] == "ladder":
            outs.append(ladder(ch, cut, p["res"], p["drive"]))
        elif p["filt"] == "svf":
            outs.append(svf(ch, cut, p["res"], 0))
        elif p["filt"] == "bp":
            outs.append(svf(ch, cut, p["res"], 1))
        else:
            outs.append(ch)
    if p["hpf"] > 0:
        outs = [butter(o, p["hpf"], "high", 2) for o in outs]
    if mono_patch:
        outs.append(outs[0])
    aenv = env_gate(gate, p["aa"], p["ad"], p["as_"], p["ar"])
    amp = aenv * np.power(vel, p["vel_amp"]) * p["gain"]
    # the nonlinear ladder leaves a little DC, exactly like the hardware: AC-couple the output
    return hp1(np.stack([outs[0] * amp, outs[1] * amp], axis=1), 12.0)


def sub_note(p):
    q = {**SUB_DEFAULT, **p}

    def voice(f, dur, vel, seed):
        n = secs(dur + q["ar"] * 1.3 + 0.05)
        gate = np.zeros(n)
        gate[:secs(dur)] = 1.0
        return sub_voice(np.full(n, f), gate, q, vel, seed)
    return voice


def sub_line(p, notes, total, glide=0.0):
    f, gate, vel = line_arrays(notes, total, glide)
    return sub_voice(f, gate, p, vel, 0)
