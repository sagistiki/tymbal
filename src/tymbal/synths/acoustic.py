"""Acoustic instruments as sums of partials, each placed and shaped by the physics of its family.

Four models share one voice:
  struck   a piano string: stretched partials (inharmonicity), a hammer that brightens with velocity,
           several detuned strings per note, a fast and a slow decay, a damper on release.
  plucked  a guitar or bass string: the pluck position combs the spectrum, two polarisations give the
           double decay, a wooden body adds its resonances.
  bowed    a violin-family string: the Helmholtz sawtooth spectrum, bow position, body formants,
           a vibrato that comes in late, bow noise; several players make a section.
  blown    flute (near-sine with breath) to clarinet (odd harmonics), with a chiff on the attack.

Values come from written acoustics (Fletcher & Rossing, The Physics of Musical Instruments): piano
inharmonicity B around 1e-4 to 1e-3, guitar body resonances near 100, 200 and 400 Hz, violin-family body
formants near 280, 450, 2500 Hz. Nothing is sampled.
"""
import numpy as np
from numba import njit, prange
from scipy.ndimage import uniform_filter1d

from ..core import SR, TAU, biquad, hp1, lp1, secs, svf, to_stereo

ACOUSTIC_DEFAULT = dict(
    model="struck",
    partials=40, inharm=0.0, bright=0.5, vel_bright=0.6, position=0.12,
    t60=3.0, t60_track=0.6, hf_damp=1.0, detune_cents=0.0, strings=1,
    body=[], noise_lv=0.0, noise_fc=2000.0, release=0.15, width=0.3, humanize=0.25, gain=0.5,
    prompt=0.35, thump=0.0,                                   # struck
    polar=0.4, pick_noise=0.0,                                # plucked
    attack=0.1, vib=0.0, vib_rate=5.2, vib_delay=0.3, players=1, bow_noise=0.0,   # bowed and blown
    odd=0.0, breath=0.0, chiff=0.0,                           # blown
    vib_timbre=1.0,   # how much the vibrato also swings the upper partials (they pass through the body's resonances)
    jitter=0.0,       # a player is never machine-steady: slow random wander of pitch (cents) and level (dB), per player
    air=0.0,          # blown and bowed: noise that hugs the low harmonics, the breath or rosin inside the tone
    pan_pitch=0.0,    # struck and plucked: low notes lean left, high notes right, as a player hears a piano
)


def _wander(n, rng, rate=3.0):
    """Slow random motion with unit standard deviation: points every 1/rate/4 s, smoothly joined."""
    step = max(1, int(SR / (rate * 4.0)))
    pts = rng.standard_normal(n // step + 3)
    x = np.interp(np.arange(n) / step, np.arange(len(pts)), pts)
    k = max(1, step)
    x = uniform_filter1d(x, k, mode="constant")             # a running mean: the same smoothing, in linear time
    return x / (np.std(x) + 1e-9)
_SUSTAINED = ("bowed", "blown")
_REF = 261.63


def _amplitudes(p, n, fn, f, bright):
    """Relative partial amplitudes for each model, before decay."""
    comb = np.abs(np.sin(np.pi * n * float(np.clip(p["position"], 0.01, 0.5))))
    model = p["model"]
    if model == "struck":
        fc = f * (2.0 + 22.0 * bright)                         # a harder, faster hammer reaches higher partials
        return comb / n * np.exp(-(fn / fc) ** 2)
    if model == "plucked":
        fc = f * (0.5 + 30.0 * bright ** 2)                     # a soft thumb rounds the string, a pick does not
        return (0.35 + 0.65 * comb) / n ** 1.3 * np.exp(-fn / fc)
    if model == "bowed":
        fc = f * (4.0 + 30.0 * bright)
        return (0.3 + 0.7 * comb) / n * np.exp(-fn / fc)
    fc = f * (1.5 + 14.0 * bright)                             # blown
    a = np.exp(-fn / fc) / n ** max(0.6, 1.7 - 0.9 * bright)   # a harder blow also flattens the spectrum
    a = np.where(n % 2 == 0, a * (1.0 - float(np.clip(p["odd"], 0.0, 1.0))), a)
    return a


def _envelope(p, t, stop, tau, n_idx):
    """Per-partial amplitude envelope: rows are partials, columns samples (tau per partial)."""
    model = p["model"]
    if model in _SUSTAINED:
        att = max(float(p["attack"]), 0.003)
        rise = np.clip(t / att, 0.0, 1.0) ** 1.5
        rise = rise[None, :] ** (1.0 + 0.15 * (n_idx[:, None] - 1) ** 0.5)   # upper partials arrive a little later
        rel = np.where(t > stop, np.exp(-(t - stop) / (max(p["release"], 0.01) / 4.6)), 1.0)
        return rise * rel[None, :]
    tt = t[None, :]
    if model == "struck":
        pr = float(np.clip(p["prompt"], 0.0, 1.0))
        env = pr * np.exp(-tt / (tau[:, None] / 4.0)) + (1.0 - pr) * np.exp(-tt / tau[:, None])
    else:
        env = np.exp(-tt / tau[:, None])
    att = np.clip(t / 0.0015, 0.0, 1.0)[None, :]
    rel = np.where(t > stop, np.exp(-(t - stop) / (max(p["release"], 0.01) / 4.6)), 1.0)[None, :]
    return env * att * rel


@njit(cache=True, parallel=True)
def _held_partials(clock, fks, phase0, shifts, gl, gr, expo, rise, rel, depth, swing, Lp, Rp):
    """One player of a held note: every partial's sine, its own onset curve and timbre swing, into both ears.
    Each sample is independent, so the samples are shared out across the cores."""
    n = len(clock)
    m = len(fks)
    w = TAU * fks
    for i in prange(n):
        r = rise[i]
        g = rel[i]
        if g == 0.0 or r == 0.0:
            continue
        c = clock[i]
        sw = swing[i]
        accl = 0.0
        accr = 0.0
        for j in range(m):
            e = (r ** expo[j] if r < 1.0 else 1.0) * (1.0 + depth[j] * sw)
            ph = w[j] * c + phase0[j]
            accl += np.sin(ph) * e * gl[j]
            accr += np.sin(ph + shifts[j]) * e * gr[j]
        Lp[i] += accl * g
        Rp[i] += accr * g


def players_hint(p):
    return max(1, int(p["players"])) if p["model"] in _SUSTAINED else max(1, int(p["strings"]))


def acoustic_voice(f, dur, p, vel=1.0, seed=0):
    p = {**ACOUSTIC_DEFAULT, **p}
    if vel <= 0:
        return np.zeros((secs(0.01), 2))
    rng = np.random.default_rng(seed + 17)
    h = float(p["humanize"])
    level = 10 ** (rng.normal(0.0, 1.5 * h) / 20.0)
    f = f * 2.0 ** (rng.normal(0.0, 3.0 * h) / 1200.0)
    vb = float(p["vel_bright"])          # velocity opens the spectrum: a harder hit, pluck, bow or breath is brighter
    bright = float(np.clip(p["bright"] * (1.0 - vb + vb * 2.2 * vel ** 1.3) * (1.0 + rng.normal(0.0, 0.1 * h)), 0.0, 2.0))
    sustained = p["model"] in _SUSTAINED

    t60_1 = float(p["t60"]) * (_REF / f) ** float(p["t60_track"])
    slowest = t60_1 * (3.0 if p["model"] == "plucked" and p["polar"] > 0 else 1.0)
    # a held note ends when the player lets go, or when the string has rung out (then it is damped gently)
    stop = dur if sustained else min(dur, min(slowest, 14.0))
    total = stop + max(p["release"], 0.01) * 2.5 + 0.05
    n = secs(total)
    t = np.arange(n) / SR

    k = np.arange(1, int(p["partials"]) + 1, dtype=float)
    fk = k * f * np.sqrt(1.0 + float(p["inharm"]) * k ** 2)
    keep = fk < min(0.45 * SR, 18000.0)
    k, fk = k[keep], fk[keep]
    if len(k) == 0:
        return np.zeros((n, 2))
    amp = _amplitudes(p, k, fk, f, bright) * k ** (-0.6 * vb * (1.0 - min(vel, 1.0)))
    amp = amp / (amp.sum() + 1e-12)
    t60_k = t60_1 / (1.0 + float(p["hf_damp"]) * (k - 1.0) / 6.0)
    tau = np.maximum(t60_k / 6.9, 0.005)
    # the whole partials x samples matrix only while it is small; long notes build each row when it is needed
    env = None if sustained or len(k) * n * players_hint(p) > 4_000_000 else _envelope(p, t, stop, tau, k)

    # pitch: vibrato (sustained models) as a shared multiplier on every partial's frequency
    if sustained and p["vib"] > 0:
        ramp = np.clip((t - p["vib_delay"]) / 0.5, 0.0, 1.0)
        rate = p["vib_rate"] * (1.0 + 0.06 * np.sin(TAU * 0.3 * t + rng.random() * 6))
        bend = 2.0 ** (p["vib"] * ramp * np.sin(TAU * np.cumsum(rate) / SR + rng.random() * 6) / 12.0)
    else:
        bend = None

    players = max(1, int(p["players"])) if sustained else 1
    strings = max(1, int(p["strings"])) if not sustained else 1
    L = np.zeros(n)
    R = np.zeros(n)
    for pl in range(players):
        prng = np.random.default_rng(seed * 101 + pl + 3)
        detune = 2.0 ** (prng.normal(0.0, 6.0) / 1200.0) if players > 1 else 1.0
        delay = secs(prng.uniform(0.0, 0.03)) if players > 1 else 0
        pan_player = prng.uniform(-1.0, 1.0) * p["width"] if players > 1 else 0.0
        pb = bend
        if p["jitter"] > 0:                       # this player's own slow wander in pitch and level
            cents = float(p["jitter"]) * 4.0 * _wander(n, prng, 2.5)
            wobble = 2.0 ** (cents / 1200.0)
            level_w = 10.0 ** (float(p["jitter"]) * 1.5 * _wander(n, prng, 4.0) / 20.0)
        else:
            wobble, level_w = None, None
        if players > 1 and bend is not None:
            ramp = np.clip((t - p["vib_delay"] * prng.uniform(0.7, 1.3)) / 0.5, 0.0, 1.0)
            r2 = p["vib_rate"] * prng.uniform(0.88, 1.12)
            pb = 2.0 ** (p["vib"] * ramp * np.sin(TAU * r2 * t + prng.random() * 6) / 12.0)
        vib_only = pb
        if wobble is not None:
            pb = wobble if pb is None else pb * wobble
        Lp = np.zeros(n)
        Rp = np.zeros(n)
        run = None if pb is None else np.cumsum(pb) / SR          # the phase clock, once per player
        swing = None
        if vib_only is not None and p["vib"] > 0:          # -1..1 with the vibrato: upper partials rise and fall with it
            swing = np.log2(vib_only) * 12.0 / p["vib"]
        if sustained:                                # held notes: one compiled pass per player
            m = len(k)
            live = amp >= amp.max() * 3e-5                # below -90 dB of the strongest partial: inaudible
            ph0, gl, gr, sh = np.empty(m), np.empty(m), np.empty(m), np.empty(m)
            for j in range(m):                       # the same draws, in the same order, as the plucked path
                ph0[j] = prng.random() * TAU
                pan = float(np.clip(pan_player + prng.uniform(-1.0, 1.0) * p["width"] * 0.5, -1.0, 1.0))
                ang = (pan + 1.0) * np.pi / 4.0
                sh[j] = prng.uniform(-1.0, 1.0) * np.pi * float(np.clip(p["width"], 0.0, 1.0))
                gl[j], gr[j] = amp[j] * np.cos(ang), amp[j] * np.sin(ang)
            depth = np.zeros(m) if swing is None else np.minimum(
                float(p["vib_timbre"]) * min(float(p["vib"]), 1.0) * 2.0 * (k - 1.0) ** 0.5, 0.95)
            rise = np.clip(t / max(float(p["attack"]), 0.003), 0.0, 1.0) ** 1.5
            rel = np.where(t > stop, np.exp(-(t - stop) / (max(p["release"], 0.01) / 4.6)), 1.0)
            ex = 1.0 + 0.15 * (k - 1.0) ** 0.5
            _held_partials(t if run is None else run, (fk * detune)[live], ph0[live], sh[live], gl[live], gr[live],
                           ex[live], rise, rel, depth[live], np.zeros(n) if swing is None else swing, Lp, Rp)
        for s in range(strings if not sustained else 0):
            cents = (s - (strings - 1) / 2.0) * float(p["detune_cents"]) if strings > 1 else 0.0
            mult = detune * 2.0 ** (cents / 1200.0)
            for j in range(len(k)):
                phase0 = prng.random() * TAU
                ph = TAU * fk[j] * mult * (t if run is None else run) + phase0
                ej = _envelope(p, t, stop, tau[j:j + 1], k[j:j + 1])[0] if env is None else env[j]
                mod = 1.0
                if swing is not None:
                    depth = min(float(p["vib_timbre"]) * min(float(p["vib"]), 1.0) * 2.0 * (k[j] - 1.0) ** 0.5, 0.95)
                    mod = 1.0 + depth * swing
                wave = np.sin(ph) * ej * mod
                slow = None
                if p["model"] == "plucked" and p["polar"] > 0:     # the second polarisation: slower, a hair sharp
                    slow = np.exp(-t / (tau[j] * 3.0)) * np.clip(t / 0.0015, 0, 1)
                    slow = slow * np.where(t > stop, np.exp(-(t - stop) / (max(p["release"], 0.01) / 4.6)), 1.0)
                    wave = (1.0 - p["polar"]) * wave + p["polar"] * np.sin(ph * 1.0003 + 1.3) * slow
                a = amp[j] / strings
                pan = float(np.clip(pan_player + prng.uniform(-1.0, 1.0) * p["width"] * 0.5, -1.0, 1.0))
                ang = (pan + 1.0) * np.pi / 4.0
                # a pair of microphones hears each partial at a slightly different phase: that is the width
                shift = prng.uniform(-1.0, 1.0) * np.pi * float(np.clip(p["width"], 0.0, 1.0))
                if shift == 0.0:
                    right = wave
                elif slow is None:
                    right = np.sin(ph + shift) * ej * mod
                else:
                    right = (1.0 - p["polar"]) * np.sin(ph + shift) * ej + p["polar"] * np.sin(ph * 1.0003 + 1.3 + shift) * slow
                Lp += wave * (a * np.cos(ang))
                Rp += right * (a * np.sin(ang))
        if delay:                                  # this player comes in a little late: shift their whole sum once
            Lp = np.concatenate([np.zeros(delay), Lp[:-delay]])
            Rp = np.concatenate([np.zeros(delay), Rp[:-delay]])
        if level_w is not None:
            Lp, Rp = Lp * level_w, Rp * level_w
        L += Lp
        R += Rp
    norm = np.sqrt(2.0) / np.sqrt(players)
    x = np.stack([L, R], axis=1) * norm

    # noise layers: hammer thump, pick, bow and breath
    nz = rng.standard_normal(n)
    if p["model"] == "struck" and p["thump"] > 0:
        x += to_stereo(lp1(nz, 900.0 + 1500.0 * vel) * np.exp(-t / 0.006) * p["thump"] * 0.3)
    if p["model"] == "plucked" and p["pick_noise"] > 0:
        x += to_stereo(hp1(nz, 1500.0) * np.exp(-t / 0.003) * p["pick_noise"] * 0.2)
    if sustained:
        held = np.clip(t / max(p["attack"], 0.003), 0, 1) * np.where(t > stop, np.exp(-(t - stop) / (max(p["release"], 0.01) / 4.6)), 1.0)
        if p["bow_noise"] > 0:
            x += to_stereo(svf(nz, np.full(n, 2500.0), 0.3, 1) * held * p["bow_noise"] * 0.05)
        if p["breath"] > 0:
            x += to_stereo(svf(nz, np.full(n, min(f * 3.0, 9000.0)), 0.4, 1) * held * p["breath"] * 0.06)
        if p["air"] > 0:                          # noise riding on the lowest harmonics: air inside the tone
            for kk in range(1, 5):
                band = lp1(rng.standard_normal(n), max(30.0, f * 0.06)) * np.sqrt(f)
                side = lp1(rng.standard_normal(n), max(30.0, f * 0.06)) * np.sqrt(f)
                car = np.cos(TAU * kk * f * t)
                x += np.stack([band * car, side * car], axis=1) * held[:, None] * p["air"] * 0.02 / kk
            # and the turbulence between them: a wide breathy band that drifts, different in each ear
            gust = 1.0 + 0.35 * _wander(n, rng, 1.5)
            for ch in range(2):
                hiss = svf(rng.standard_normal(n), np.full(n, min(f * 2.5, 8000.0)), 0.25, 1)
                x[:, ch] += hiss * gust * held * p["air"] * 0.3
        if p["chiff"] > 0:
            x += to_stereo(lp1(nz, min(f * 6.0, 12000.0)) * np.exp(-t / 0.025) * p["chiff"] * 0.08 * vel)
    if p["noise_lv"] > 0:
        x += to_stereo(lp1(nz, p["noise_fc"]) * np.exp(-t / 0.05) * p["noise_lv"] * 0.1)

    if p["pan_pitch"] and not sustained:      # a piano heard from the bench: low notes left, high notes right
        pos = float(np.clip(np.log2(f / _REF) / 2.5, -1.0, 1.0)) * float(p["pan_pitch"])
        ang = (pos + 1.0) * np.pi / 4.0
        x = x * np.array([np.cos(ang), np.sin(ang)]) * np.sqrt(2.0)
    for fc, q, g in p["body"]:
        x = biquad(x, "peak", float(fc), float(q), float(g))
    x = hp1(x, 25.0)
    k_end = min(n, secs(0.005))
    x[-k_end:] *= np.linspace(1.0, 0.0, k_end)[:, None]
    return x * p["gain"] * level * vel ** 0.8


def acoustic_note(p):
    return lambda f, dur, vel, seed: acoustic_voice(f, dur, p, vel, seed)
