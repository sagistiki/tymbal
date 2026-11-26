"""Core DSP primitives: oscillators, envelopes, filters, note and time helpers.

Everything is offline, float64, 48 kHz. Per-sample loops are numba-compiled.
"""
import re

import numpy as np
from numba import njit
from scipy import signal

SR = 48000
TAU = 2.0 * np.pi

# ---------------------------------------------------------------- helpers
_NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def n2m(name):
    """'F#2' / 'Bb3' -> midi number."""
    base = _NOTE[name[0]]
    i = 1
    while name[i] in "#b":
        base += 1 if name[i] == "#" else -1
        i += 1
    return base + 12 * (int(name[i:]) + 1)


def note_seconds(value, bpm):
    """A note value as seconds at a tempo: "1/4" is one beat, "1/8d" a dotted eighth, "1/8t" a triplet eighth."""
    m = re.fullmatch(r"(\d+)/(\d+)([dt]?)", value)
    if not m or int(m.group(2)) == 0:
        raise ValueError(f"'{value}' is not a note value; write it like \"1/8\", \"1/8d\" (dotted) or \"1/8t\" (triplet)")
    return 240.0 / bpm * int(m.group(1)) / int(m.group(2)) * {"": 1.0, "d": 1.5, "t": 2.0 / 3.0}[m.group(3)]


def mtof(m):
    return 440.0 * 2.0 ** ((np.asarray(m, dtype=float) - 69.0) / 12.0)


def hz(name):
    return float(mtof(n2m(name)))


def secs(t):
    return int(round(t * SR))


def db(x):
    return 10.0 ** (x / 20.0)


def to_stereo(x):
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        return np.stack([x, x], axis=1)
    return x


def pan(x, p):
    """Equal-power pan of a mono signal, p in -1..1 -> (n,2)."""
    a = (p + 1.0) * np.pi / 4.0
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=1) * np.sqrt(2.0) * 0.7071


def place(buf, x, t, gain=1.0):
    """Mix x into buf (both (n,2)) starting at time t seconds."""
    x = to_stereo(x)
    i = secs(t)
    if i >= len(buf) or i < 0:
        return
    n = min(len(x), len(buf) - i)
    buf[i:i + n] += x[:n] * gain


def fade(x, t_in=0.002, t_out=0.01):
    x = x.copy()
    ni, no = secs(t_in), secs(t_out)
    if ni > 1:
        w = np.linspace(0, 1, ni)
        x[:ni] = (x[:ni].T * w).T
    if no > 1:
        w = np.linspace(1, 0, no)
        x[-no:] = (x[-no:].T * w).T
    return x


# ---------------------------------------------------------------- envelopes
@njit(cache=True)
def env_adsr(n, gate_n, a, d, s, r):
    """Exponential ADSR. a = time to peak, d/r = time to ~99%."""
    out = np.zeros(n)
    ca = np.exp(-1.0 / (max(a, 1e-4) * 0.68 * SR))
    cd = np.exp(-1.0 / (max(d, 1e-4) / 4.6 * SR))
    cr = np.exp(-1.0 / (max(r, 1e-4) / 4.6 * SR))
    v = 0.0
    stage = 0
    for i in range(n):
        if i >= gate_n:
            stage = 2
        if stage == 0:
            v = 1.3 + (v - 1.3) * ca
            if v >= 1.0:
                v = 1.0
                stage = 1
        elif stage == 1:
            v = s + (v - s) * cd
        else:
            v = v * cr
        out[i] = v
    return out


@njit(cache=True)
def env_gate(gate, a, d, s, r):
    """ADSR driven by a gate array; retriggers on every rising edge."""
    n = len(gate)
    out = np.zeros(n)
    ca = np.exp(-1.0 / (max(a, 1e-4) * 0.68 * SR))
    cd = np.exp(-1.0 / (max(d, 1e-4) / 4.6 * SR))
    cr = np.exp(-1.0 / (max(r, 1e-4) / 4.6 * SR))
    v = 0.0
    stage = 2
    prev = 0.0
    for i in range(n):
        g = gate[i]
        if g > 0.5 and prev <= 0.5:
            stage = 0
        elif g <= 0.5:
            stage = 2
        prev = g
        if stage == 0:
            v = 1.3 + (v - 1.3) * ca
            if v >= 1.0:
                v = 1.0
                stage = 1
        elif stage == 1:
            v = s + (v - s) * cd
        else:
            v = v * cr
        out[i] = v
    return out


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


# ---------------------------------------------------------------- oscillators
@njit(cache=True)
def _pb(t, dt):
    if t < dt:
        t /= dt
        return t + t - t * t - 1.0
    elif t > 1.0 - dt:
        t = (t - 1.0) / dt
        return t * t + t + t + 1.0
    return 0.0


@njit(cache=True)
def osc_saw(freq, ph):
    """Band-limited (PolyBLEP) sawtooth; freq is a per-sample array in Hz."""
    n = len(freq)
    out = np.empty(n)
    for i in range(n):
        dt = freq[i] / SR
        out[i] = 2.0 * ph - 1.0 - _pb(ph, dt)
        ph += dt
        if ph >= 1.0:
            ph -= 1.0
    return out


@njit(cache=True)
def osc_pulse(freq, pw, ph):
    """Band-limited pulse with per-sample pulse width (0..1), DC removed."""
    n = len(freq)
    out = np.empty(n)
    for i in range(n):
        dt = freq[i] / SR
        w = pw[i]
        v = 1.0 if ph < w else -1.0
        v += _pb(ph, dt)
        t2 = ph - w
        if t2 < 0.0:
            t2 += 1.0
        v -= _pb(t2, dt)
        out[i] = v - (2.0 * w - 1.0)
        ph += dt
        if ph >= 1.0:
            ph -= 1.0
    return out


@njit(cache=True)
def _sync_os(fm, fs, ph, os_):
    n = len(fm)
    out = np.empty(n * os_)
    pm = ph
    ps = ph
    for i in range(n):
        dm = fm[i] / (os_ * SR)
        ds = fs[i] / (os_ * SR)
        for k in range(os_):
            pm += dm
            ps += ds
            if pm >= 1.0:
                pm -= 1.0
                ps = pm * (ds / dm)      # the slave restarts with the master, keeping the sub-sample offset
            if ps >= 1.0:
                ps -= np.floor(ps)
            out[os_ * i + k] = 2.0 * ps - 1.0
    return out


def osc_sync(freq_master, freq_slave, ph=0.0):
    """Hard-synced sawtooth: pitch follows the master, tone follows the slave. 8x oversampled."""
    return signal.resample_poly(_sync_os(freq_master, freq_slave, ph, 8), 1, 8)[:len(freq_master)]


def osc_sine(freq, ph=0.0):
    return np.sin(TAU * (ph + np.cumsum(freq) / SR))


def osc_tri(freq, ph=0.0):
    p = (ph + np.cumsum(freq) / SR) % 1.0
    return 4.0 * np.abs(p - 0.5) - 1.0


def noise(n, rng, color="white"):
    x = rng.standard_normal(n)
    if color == "pink":
        # Paul Kellet's economy pink filter
        b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
        a = [1, -2.494956002, 2.017265875, -0.522189400]
        x = signal.lfilter(b, a, x) * 5.0
    return x


def smooth(x, t):
    """One-pole lowpass smoothing with time constant t seconds."""
    c = np.exp(-1.0 / (max(t, 1e-5) * SR))
    zi = signal.lfilter_zi([1 - c], [1, -c]) * x[0]   # start settled on the first value
    return signal.lfilter([1 - c], [1, -c], x, zi=zi)[0]


def drift(n, rng, cents=3.0, rate=0.6):
    """Slow analog-style pitch drift, returned in semitones."""
    x = rng.standard_normal(n // 64 + 2)
    c = np.exp(-1.0 / (SR / 64 / (TAU * rate)))
    x = signal.lfilter([1 - c], [1, -c], x)
    x = x / (np.std(x) + 1e-9)
    return np.interp(np.arange(n) / 64.0, np.arange(len(x)), x) * cents / 100.0


# ---------------------------------------------------------------- filters
@njit(cache=True)
def svf(x, fc, res, mode):
    """Zero-delay-feedback state variable filter. fc per-sample Hz, res 0..1.
    mode: 0 lowpass, 1 bandpass, 2 highpass, 3 notch."""
    n = len(x)
    out = np.empty(n)
    ic1 = 0.0
    ic2 = 0.0
    k = 2.0 * (1.0 - min(res, 0.94))      # above this the filter rings without limit on a note at its cutoff
    for i in range(n):
        f = fc[i]
        if f > 0.45 * SR:
            f = 0.45 * SR
        if f < 10.0:
            f = 10.0
        g = np.tan(np.pi * f / SR)
        a1 = 1.0 / (1.0 + g * (g + k))
        a2 = g * a1
        a3 = g * a2
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if mode == 0:
            out[i] = v2
        elif mode == 1:
            out[i] = v1
        elif mode == 2:
            out[i] = x[i] - k * v1 - v2
        else:
            out[i] = x[i] - k * v1
    return out


@njit(cache=True)
def ladder(x, fc, res, drive):
    """4-pole ZDF ladder lowpass with tanh in the feedback path.
    res 0..1 (1 = self oscillation), drive 0..1."""
    n = len(x)
    out = np.empty(n)
    s1 = 0.0
    s2 = 0.0
    s3 = 0.0
    s4 = 0.0
    k = 4.0 * res
    dg = 1.0 + 3.0 * drive
    comp = 1.0 + 0.5 * k
    for i in range(n):
        f = fc[i]
        if f > 0.45 * SR:
            f = 0.45 * SR
        if f < 10.0:
            f = 10.0
        g = np.tan(np.pi * f / SR)
        G = g / (1.0 + g)
        G2 = G * G
        S = (1.0 - G) * (G2 * G * s1 + G2 * s2 + G * s3 + s4)
        u = (x[i] * comp - k * S) / (1.0 + k * G2 * G2)
        u = np.tanh(u * dg) / dg
        v = (u - s1) * G
        y1 = v + s1
        s1 = y1 + v
        v = (y1 - s2) * G
        y2 = v + s2
        s2 = y2 + v
        v = (y2 - s3) * G
        y3 = v + s3
        s3 = y3 + v
        v = (y3 - s4) * G
        y4 = v + s4
        s4 = y4 + v
        out[i] = y4
    return out


def _const(n, v):
    return np.full(n, float(v))


def lp1(x, fc):
    c = np.exp(-TAU * fc / SR)
    return signal.lfilter([1 - c], [1, -c], x, axis=0)


def hp1(x, fc):
    return x - lp1(x, fc)


def butter(x, fc, kind="low", order=2):
    sos = signal.butter(order, np.asarray(fc) / (SR / 2), btype=kind, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def biquad(x, kind, f0, q=0.707, gain_db=0.0):
    """RBJ cookbook biquads: peak, lowshelf, highshelf."""
    A = 10 ** (gain_db / 40.0)
    w = TAU * f0 / SR
    al = np.sin(w) / (2 * q)
    c = np.cos(w)
    if kind == "peak":
        b = [1 + al * A, -2 * c, 1 - al * A]
        a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind == "lowshelf":
        s = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) - (A - 1) * c + s), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - s)]
        a = [(A + 1) + (A - 1) * c + s, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - s]
    elif kind == "highshelf":
        s = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * c + s), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - s)]
        a = [(A + 1) - (A - 1) * c + s, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - s]
    else:
        raise ValueError(kind)
    b = np.array(b) / a[0]
    a = np.array(a) / a[0]
    return signal.lfilter(b, a, x, axis=0)
