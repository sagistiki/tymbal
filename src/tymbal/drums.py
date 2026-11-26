"""Synthesised drum machine: every hit is generated, no samples."""
import numpy as np

from .core import (SR, TAU, biquad, butter, hp1, lp1, mtof, osc_pulse, osc_saw, secs, smooth, svf, to_stereo)
from .fx.saturation import saturate


def _t(length):
    n = secs(length)
    return n, np.arange(n) / SR


def _tail(x, ms=8.0):
    n = min(len(x), secs(ms / 1000.0))
    x[-n:] = (x[-n:].T * np.linspace(1, 0, n)).T
    return x


# ---------------------------------------------------------------- kick
KICKS = {
    "boom_bap": dict(len=0.55, f_start=170, f_end=56, p_tau=0.030, a_tau=0.16, hold=0.02, click=0.5,
                     click_fc=3500, drive=7.0, kind="tube", knock=(115, 1.2, 3.0), lp=7000),
    "808_long": dict(len=1.6, f_start=130, f_end=47, p_tau=0.045, a_tau=0.55, hold=0.06, click=0.22,
                     click_fc=2500, drive=4.0, kind="tanh", knock=None, lp=5000),
    "trap_punch": dict(len=0.4, f_start=260, f_end=62, p_tau=0.018, a_tau=0.10, hold=0.012, click=0.8,
                       click_fc=6000, drive=9.0, kind="tanh", knock=(140, 1.0, 2.0), lp=9000),
    "techno": dict(len=0.6, f_start=210, f_end=49, p_tau=0.026, a_tau=0.19, hold=0.035, click=0.45,
                   click_fc=5000, drive=12.0, kind="tanh", knock=(95, 1.4, 2.5), lp=8000),
    "soft_acoustic": dict(len=0.5, f_start=120, f_end=64, p_tau=0.02, a_tau=0.13, hold=0.008, click=0.9,
                          click_fc=1800, drive=3.0, kind="tape", knock=(180, 1.0, 2.0), lp=4500),
}


def kick(p, vel=1.0, seed=0):
    if isinstance(p, str):
        p = KICKS[p]
    rng = np.random.default_rng(seed + 21)
    n, t = _t(p["len"])
    f = p["f_end"] + (p["f_start"] - p["f_end"]) * np.exp(-t / p["p_tau"])
    f = f * (1.0 + 0.9 * np.exp(-t / 0.0035))
    body = np.sin(TAU * np.cumsum(f) / SR)
    amp = np.where(t < p["hold"], 1.0, np.exp(-(t - p["hold"]) / p["a_tau"]))
    body *= amp
    click = lp1(hp1(rng.standard_normal(n), 400.0), p["click_fc"]) * np.exp(-t / 0.0025) * p["click"] * (0.5 + 0.5 * vel)
    x = body + click
    x = saturate(x, p["drive"] * (0.6 + 0.4 * vel), p["kind"])
    if p["knock"]:
        x = biquad(x, "peak", *p["knock"])
    x = lp1(x, p["lp"])
    x = hp1(x, 22.0)
    return to_stereo(_tail(x) * vel ** 0.8)


def bass808(notes, total, drive=8.0, a_tau=0.9, glide=0.06, tone=900.0):
    """Pitched 808 line. notes: (t, dur, midi, vel[, slide]). Slides glide into the note."""
    n = secs(total)
    t = np.arange(n) / SR
    f = np.zeros(n)
    amp = np.zeros(n)
    notes = sorted(notes, key=lambda x: x[0])
    f[:] = mtof(notes[0][2])
    for nt in notes:
        s, d, m, v = nt[:4]
        slide = len(nt) > 4 and nt[4]
        i0, i1 = secs(s), min(n, secs(s + d))
        f[i0:] = mtof(m)
        if not slide:
            k = np.arange(n - i0) / SR
            env = np.exp(-k / a_tau) * v
            env[:secs(0.002)] *= np.linspace(0, 1, secs(0.002))
            rel = np.ones(n - i0)
            j = i1 - i0
            if j < len(rel):
                rel[j:] = np.exp(-np.arange(len(rel) - j) / SR / 0.03)
            amp[i0:] = env * rel
            f[i0:min(n, i0 + secs(0.06))] *= 1.0 + 1.6 * np.exp(-np.arange(min(n, i0 + secs(0.06)) - i0) / SR / 0.012)
        else:
            j = i1
            if j < n:
                amp[j:] = amp[j - 1] * np.exp(-np.arange(n - j) / SR / 0.03)
    fs = np.exp(smooth(np.log(f), glide)) if glide > 0 else f
    # keep the fast attack pitch drop un-smoothed
    fs = np.where(f > fs * 1.2, f, fs)
    x = np.sin(TAU * np.cumsum(fs) / SR) * amp
    x = saturate(x, drive, "tanh")
    x = lp1(x, tone * 4)
    return to_stereo(hp1(x, 25.0))


# ---------------------------------------------------------------- snare / rim
SNARES = {
    "boom_bap": dict(len=0.45, modes=((178, 1.0, 0.055), (305, 0.55, 0.04)), drop=0.35, n_hp=900, n_bp=2600,
                     n_q=0.25, n_tau=0.11, n_lv=0.9, drive=7.0, kind="tube", lp=11000),
    "trap": dict(len=0.32, modes=((228, 0.9, 0.035), (410, 0.5, 0.025)), drop=0.25, n_hp=2000, n_bp=5200,
                 n_q=0.2, n_tau=0.075, n_lv=1.1, drive=6.0, kind="tanh", lp=15000),
    "808": dict(len=0.35, modes=((172, 1.0, 0.05), (330, 0.6, 0.035)), drop=0.12, n_hp=1500, n_bp=4000,
                n_q=0.15, n_tau=0.09, n_lv=0.7, drive=2.0, kind="tanh", lp=12000),
    "tight_techno": dict(len=0.28, modes=((205, 0.8, 0.03), (370, 0.4, 0.02)), drop=0.3, n_hp=1800, n_bp=3800,
                         n_q=0.3, n_tau=0.06, n_lv=1.0, drive=9.0, kind="tanh", lp=13000),
}


def snare(p, vel=1.0, seed=0):
    if isinstance(p, str):
        p = SNARES[p]
    rng = np.random.default_rng(seed + 31)
    n, t = _t(p["len"])
    x = np.zeros(n)
    for f0, a, tau in p["modes"]:
        f = f0 * (1.0 + p["drop"] * np.exp(-t / 0.012))
        x += a * np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / tau)
    out = []
    for c in range(2):
        nz = rng.standard_normal(n)
        sp = p.get("n_split")
        if sp:
            # two noise paths with their own envelopes: low-passed noise, and a high-passed band cut from it
            base = butter(nz, sp["lp"], "low", 2)
            nz = (base * np.exp(-t / sp["tau_low"]) * sp["lv_low"]
                  + butter(base, sp["hp"], "high", 2) * np.exp(-t / sp["tau_high"]) * sp["lv_high"])
            nz *= np.clip(t / 0.0008, 0, 1) * p["n_lv"] * (0.6 + 0.4 * vel) * 0.95
        else:
            nz = hp1(hp1(nz, p["n_hp"]), p["n_hp"])
            nz = nz * 0.6 + svf(nz, np.full(n, float(p["n_bp"])), p["n_q"], 1) * 1.2
            env = np.exp(-t / p["n_tau"]) * np.clip(t / 0.0008, 0, 1)
            nz *= env * p["n_lv"] * (0.6 + 0.4 * vel) * 0.95
        out.append(x + nz)
    y = np.stack(out, axis=1)
    m = y.mean(axis=1, keepdims=True)
    y = m + (y - m) * 0.5
    y = saturate(y, p["drive"], p["kind"])
    y = lp1(y, p["lp"])
    y = hp1(y, 90.0)
    return _tail(y) * vel ** 0.9


def rim(vel=1.0, seed=0):
    rng = np.random.default_rng(seed + 33)
    n, t = _t(0.12)
    x = np.zeros(n)
    for f0, a, tau in ((430, 0.6, 0.012), (1120, 1.0, 0.009), (1780, 0.7, 0.007), (2540, 0.3, 0.005)):
        x += a * np.sin(TAU * f0 * t) * np.exp(-t / tau)
    x += hp1(rng.standard_normal(n), 2500) * np.exp(-t / 0.0015) * 0.6
    x = saturate(x, 6.0, "tanh")
    return to_stereo(_tail(x) * vel)


# ---------------------------------------------------------------- clap
def clap(vel=1.0, seed=0, fc=1250.0, q=0.45, tail=0.085, bursts=(0.0, 0.0105, 0.0205, 0.0295), spread=0.7, bright=0.3):
    rng = np.random.default_rng(seed + 41)
    n, t = _t(0.02 + tail * 5 + 0.05)
    out = []
    for c in range(2):
        nz = rng.standard_normal(n)
        env = np.zeros(n)
        for k, b in enumerate(bursts[:-1]):
            j = secs(b + rng.uniform(0, 0.0012))
            m = n - j
            env[j:] = np.maximum(env[j:], np.exp(-np.arange(m) / SR / 0.0045) * (0.75 + 0.1 * k))
        j = secs(bursts[-1])
        env[j:] = np.maximum(env[j:], np.exp(-np.arange(n - j) / SR / tail))
        x = svf(nz, np.full(n, float(fc)), q, 1) * 1.6 + hp1(nz, 5000.0) * bright * 0.5
        out.append(hp1(x * env, 450.0))
    y = np.stack(out, axis=1)
    m = y.mean(axis=1, keepdims=True)
    y = m + (y - m) * spread
    y = saturate(y, 5.0, "tanh")
    return _tail(y) * vel ** 0.9 * 0.8


# ---------------------------------------------------------------- hats / cymbals
_METAL = np.array([205.3, 304.4, 369.6, 522.7, 540.0, 800.0])


def hat(vel=1.0, seed=0, decay=0.035, tune=1.0, bp=8500.0, hp=6500.0, noise_lv=0.25, length=None, q=0.2):
    rng = np.random.default_rng(seed + 51)
    length = length or max(0.08, decay * 7)
    n, t = _t(length)
    x = np.zeros(n)
    for f0 in _METAL * tune * (1.0 + rng.uniform(-0.004, 0.004, 6)):
        x += osc_pulse(np.full(n, f0 * 1.0), np.full(n, 0.5), rng.random())
    x /= 3.0
    x = x + rng.standard_normal(n) * noise_lv
    y = svf(x, np.full(n, float(bp)), q, 1) * 1.5 + x * 0.25
    y = butter(y, hp, "high", 4)
    env = np.exp(-t / decay) * np.clip(t / 0.0004, 0, 1)
    y = y * env * (0.35 + 0.65 * vel)
    y = lp1(y, 9000.0 + 9000.0 * vel)
    return to_stereo(_tail(y) * 0.6)


def hat_closed(vel=1.0, seed=0):
    return hat(vel, seed, decay=0.028)


def hat_open(vel=1.0, seed=0, decay=0.22):
    return hat(vel, seed, decay=decay, bp=8000.0, noise_lv=0.3)


def shaker(vel=1.0, seed=0, decay=0.045):
    rng = np.random.default_rng(seed + 61)
    n, t = _t(0.25)
    out = []
    for c in range(2):
        nz = butter(rng.standard_normal(n), 4500.0, "high", 2)
        nz = nz * 0.5 + svf(nz, np.full(n, 7200.0), 0.3, 1)
        env = np.clip(t / 0.012, 0, 1) ** 1.5 * np.exp(-np.maximum(t - 0.012, 0) / decay)
        out.append(nz * env)
    y = np.stack(out, axis=1) * 0.35 * vel
    return _tail(y)


# ---------------------------------------------------------------- percussion
def cowbell(vel=1.0, seed=0, human=0.0):
    """human > 0 makes every hit a little different (tuning, phase, the two decay stages), drawn from seed."""
    n, t = _t(0.45)
    j = np.random.default_rng(seed + 101).uniform(-1, 1, 5) * human
    f1, f2 = 540.0 * 2.0 ** (j[0] * 18.0 / 1200.0), 800.0 * 2.0 ** (j[1] * 18.0 / 1200.0)
    x = osc_pulse(np.full(n, f1), np.full(n, 0.5), 0.0) + osc_pulse(np.full(n, f2), np.full(n, 0.5), 0.3 + 0.3 * abs(j[2]))
    x = svf(x, np.full(n, 2640.0), 0.55, 1) + x * 0.15
    env = (0.75 + 0.12 * j[3]) * np.exp(-t / 0.015) + (0.25 - 0.12 * j[3]) * np.exp(-t / (0.11 * (1.0 + 0.35 * j[4])))
    x = hp1(x * env, 300.0)
    return to_stereo(_tail(saturate(x, 4.0, "tanh")) * vel * 0.7)


def tom(vel=1.0, seed=0, f0=110.0, decay=0.22, drop=0.6):
    rng = np.random.default_rng(seed + 71)
    n, t = _t(decay * 5)
    f = f0 * (1.0 + drop * np.exp(-t / 0.03))
    x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / decay)
    x += 0.35 * np.sin(TAU * np.cumsum(f * 1.59) / SR) * np.exp(-t / (decay * 0.4))
    x += lp1(rng.standard_normal(n), 2500.0) * np.exp(-t / 0.006) * 0.5
    x = saturate(x, 5.0, "tube")
    return to_stereo(_tail(hp1(x, 40.0)) * vel)


def conga(vel=1.0, seed=0, f0=230.0):
    return tom(vel, seed, f0=f0, decay=0.11, drop=0.18)


def blip(vel=1.0, seed=0, f0=2500.0, decay=0.03, drop=0.0, noise=0.0, drive=0.0):
    """A short tuned click: clave, woodblock, laser zap (large drop), electro tick."""
    rng = np.random.default_rng(seed + 111)
    n, t = _t(max(0.05, decay * 7))
    f = f0 * (1.0 + drop * np.exp(-t / (decay * 0.6)))
    x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / decay)
    if noise:
        x = x + hp1(rng.standard_normal(n), 1500.0) * np.exp(-t / 0.004) * noise
    x[:secs(0.0005)] *= np.linspace(0, 1, secs(0.0005))
    if drive:
        x = saturate(x, drive, "tanh")
    return to_stereo(_tail(hp1(x, 60.0)) * vel)


def fmdrum(vel=1.0, seed=0, f0=55.0, ratio=1.0, index=3.0, index_decay=0.04, decay=0.15, drop=24.0, drop_time=0.04,
           noise_lv=0.0, noise_decay=0.03, drive_db=0.0):
    """Two-operator FM drum: a sine whose pitch falls `drop` semitones to f0 over drop_time, phase-modulated
    by a second sine at f x ratio whose depth (index) fades over index_decay. decay is the body's time
    constant (it is 40 dB down after about 4.6 x decay). Kicks (ratio near 1), toms,
    metallic percussion and bells (non-integer ratios, long index_decay)."""
    rng = np.random.default_rng(seed + 131)
    n, t = _t(max(0.08, decay * 6))
    f = f0 * 2.0 ** (drop / 12.0 * np.exp(-t / max(drop_time, 1e-4)))
    ph = TAU * np.cumsum(f) / SR
    mod = np.sin(ph * ratio) * index * np.exp(-t / max(index_decay, 1e-4))
    x = np.sin(ph + mod) * np.exp(-t / max(decay, 1e-3))
    if noise_lv:
        x = x + hp1(rng.standard_normal(n), 2000.0) * np.exp(-t / max(noise_decay, 1e-4)) * noise_lv
    k = secs(0.001)
    x[:k] *= np.linspace(0.0, 1.0, k)
    if drive_db:
        x = saturate(x, drive_db, "tanh")
    return to_stereo(_tail(hp1(x, 25.0)) * vel)


# ---------------------------------------------------------------- soft and hand percussion
def brush(vel=1.0, seed=0, swish=0.8, tap=0.4, length=0.35, tone=4000.0):
    """A brush on a snare: a soft tap and a swept swish of wires. length is the swish."""
    rng = np.random.default_rng(seed + 141)
    n, t = _t(max(0.1, length * 1.4))
    nz = rng.standard_normal(n)
    sweep = tone * (0.6 + 0.6 * np.clip(t / max(length, 0.01), 0, 1))
    wires = svf(nz, sweep, 0.35, 1) * np.clip(t / 0.04, 0, 1) * np.exp(-t / max(length / 2.5, 0.005)) * swish
    hit = svf(nz, np.full(n, tone * 0.8), 0.4, 1) * np.exp(-t / 0.015) * 1.6
    body = np.sin(TAU * 190.0 * t) * np.exp(-t / 0.03) * 0.5
    x = (hit + body) * tap + wires
    x[:secs(0.0008)] *= np.linspace(0, 1, secs(0.0008))
    return to_stereo(_tail(hp1(x, 90.0)) * 0.5 * vel)


def cajon(vel=1.0, seed=0, f0=85.0, decay=0.18, slap=0.0, slap_fc=3000.0):
    """A cajon: the box's low tone from the middle of the face, the snare-like slap from the edge (slap 1)."""
    rng = np.random.default_rng(seed + 151)
    n, t = _t(max(0.15, decay * 5))
    f = f0 * (1.0 + 0.25 * np.exp(-t / 0.012))
    tone_ = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / decay) + 0.3 * np.sin(TAU * f0 * 2.3 * t) * np.exp(-t / (decay * 0.4))
    nz = rng.standard_normal(n)
    crack = svf(nz, np.full(n, float(slap_fc)), 0.3, 1) * np.exp(-t / 0.05) * 1.5 + np.sin(TAU * 380.0 * t) * np.exp(-t / 0.03) * 0.4
    x = tone_ * (1.0 - 0.85 * slap) + crack * slap + lp1(nz, 3000.0) * np.exp(-t / 0.003) * 0.3
    x[:secs(0.0008)] *= np.linspace(0, 1, secs(0.0008))
    return to_stereo(_tail(hp1(x, 35.0)) * 0.6 * vel)


_MEMBRANE = ((1.0, 1.0), (1.59, 0.6), (2.14, 0.45), (2.30, 0.35), (2.65, 0.25), (2.92, 0.2))


def frame_drum(vel=1.0, seed=0, f0=110.0, decay=0.35, damp=0.3):
    """A frame drum or tar: the modes of a circular membrane (ratios 1, 1.59, 2.14, 2.30, 2.65, 2.92).
    damp shortens the upper modes, like a hand resting on the skin."""
    rng = np.random.default_rng(seed + 161)
    n, t = _t(max(0.15, decay * 5))
    x = np.zeros(n)
    for i, (r, a) in enumerate(_MEMBRANE):
        x += a * np.sin(TAU * f0 * r * t + rng.random()) * np.exp(-t / (decay / (1.0 + damp * i * 1.5)))
    x += lp1(rng.standard_normal(n), 1800.0) * np.exp(-t / 0.004) * 0.6
    x[:secs(0.0008)] *= np.linspace(0, 1, secs(0.0008))
    return to_stereo(_tail(hp1(x, 40.0)) * 0.4 * vel)


def tambourine(vel=1.0, seed=0, decay=0.12, jingle=0.8, skin=0.2):
    """A tambourine: pairs of metal jingles (inharmonic partials 5 to 12 kHz) and a little skin."""
    rng = np.random.default_rng(seed + 171)
    n, t = _t(max(0.1, decay * 5))
    x = np.zeros(n)
    for _ in range(10):
        fj = rng.uniform(5000.0, 12000.0)
        start = secs(rng.uniform(0.0, 0.012))
        env = np.zeros(n)
        env[start:] = np.exp(-np.arange(n - start) / SR / (decay * rng.uniform(0.5, 1.2)))
        x += np.sin(TAU * fj * t + rng.random() * 6) * env * jingle * 0.15
    x += hp1(rng.standard_normal(n), 6000.0) * np.exp(-t / (decay * 0.6)) * jingle * 0.4
    x += np.sin(TAU * 210.0 * t) * np.exp(-t / 0.05) * skin
    return to_stereo(_tail(hp1(x, 120.0)) * 0.5 * vel)


# ---------------------------------------------------------------- cinematic
def taiko(vel=1.0, seed=0, f0=62.0, decay=0.9, bend=0.22, slap_lv=1.0, slap_lp=2600.0):
    rng = np.random.default_rng(seed + 81)
    n, t = _t(decay * 4)
    bend = 1.0 + bend * np.exp(-t / 0.04)   # per-sample pitch multiplier from here on
    x = np.zeros(n)
    for ratio, a, d in ((1.0, 1.0, 1.0), (1.59, 0.6, 0.55), (2.14, 0.4, 0.4), (2.30, 0.3, 0.35), (2.65, 0.2, 0.28),
                        (2.92, 0.2, 0.25), (3.6, 0.12, 0.18)):
        x += a * np.sin(TAU * np.cumsum(f0 * ratio * bend) / SR + rng.random()) * np.exp(-t / (decay * d / 2.2))
    slap = lp1(hp1(rng.standard_normal(n), 300.0), slap_lp) * np.exp(-t / 0.014) * 1.3
    slap += lp1(rng.standard_normal(n), 900.0) * np.exp(-t / 0.05) * 0.5
    x = x + slap * (0.4 + 0.6 * vel) * slap_lv
    x[:secs(0.001)] *= np.linspace(0, 1, secs(0.001))
    x = saturate(x, 8.0, "tube")
    return to_stereo(_tail(hp1(x, 28.0), 30) * vel)


def impact(seed=0, f_end=34.0, length=4.0):
    """Sub drop + noise burst: the trailer 'boom'."""
    rng = np.random.default_rng(seed + 91)
    n, t = _t(length)
    f = f_end + 110.0 * np.exp(-t / 0.09)
    sub = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / (length / 7.0))
    out = []
    for c in range(2):
        nz = rng.standard_normal(n)
        cut = 200.0 + 7000.0 * np.exp(-t / 0.12)
        nz = svf(nz, cut, 0.1, 0) * np.exp(-t / 0.35)
        out.append(sub + nz * 0.55)
    y = saturate(np.stack(out, axis=1), 9.0, "tanh")
    return _tail(y, 60)


def riser(length=4.0, seed=0, f0=55.0):
    """Noise + rising tone sweep ending in a hard cut."""
    rng = np.random.default_rng(seed + 95)
    n, t = _t(length)
    x = t / length
    out = []
    for c in range(2):
        nz = rng.standard_normal(n)
        cut = 250.0 * (9000.0 / 250.0) ** (x ** 1.6)
        y = svf(nz, cut, 0.72, 1)
        out.append(y * (x ** 2.2) * 0.35)
    f = f0 * 2.0 ** (x ** 2 * 3.0)
    tone = np.zeros(n)
    for det in (-9, 0, 8):
        tone += osc_saw(f * 2.0 ** (det / 1200.0), rng.random())
    tone = svf(tone, np.clip(f * 6.0, 100, 12000), 0.3, 0) * (x ** 1.8) * 0.22
    trem = 1.0 - 0.5 * x * (0.5 + 0.5 * np.sin(TAU * np.cumsum(4.0 + 20.0 * x ** 2) / SR))
    y = (np.stack(out, axis=1) + tone[:, None]) * trem[:, None]
    y[-secs(0.004):] *= np.linspace(1, 0, secs(0.004))[:, None]
    return y


# ---------------------------------------------------------------- registry
def _with_params(fn):
    """kick and snare take their parameter dict as the first argument."""
    return lambda vel=1.0, seed=0, **params: fn(params, vel, seed)


HITS = {"kick": _with_params(kick), "snare": _with_params(snare), "rim": rim, "clap": clap, "hat": hat,
        "shaker": shaker, "cowbell": cowbell, "tom": tom, "conga": conga, "taiko": taiko, "blip": blip,
        "fmdrum": fmdrum, "brush": brush, "cajon": cajon, "frame_drum": frame_drum, "tambourine": tambourine}
