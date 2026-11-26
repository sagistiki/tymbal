#!/usr/bin/env python3
"""Dark techno DJ-set intro, ~30 s, fully synthesized (numpy/scipy only).

132 BPM, G phrygian, 16 bars + a final impact with a reverb tail.
  bars 1-4   drone, dark texture, muffled heartbeat kick, riser
  bars 5-8   kick + rumble + rolling bass, hats, acid line still closed
  bars 9-12  open hats, clap, dub stabs, acid opening
  bars 13-16 ride, toms, acid wide open; half-bar break with snare roll
  bar 17     impact and tail (the point where the first track comes in)

Run:  python3 make_techno.py   ->  techno.wav (48 kHz stereo) and techno.mp3
"""
import os
import subprocess
import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
BPM = 132.0
BEAT = 60.0 / BPM
STEP = BEAT / 4
BAR = BEAT * 4
NBARS = 16
T_END = NBARS * BAR            # final impact lands here
TAIL = 1.5
N = int((T_END + TAIL) * SR)
ROOT = 49.0                    # G1
rng = np.random.default_rng(1312)
T = np.arange(N) / SR


# ---------------------------------------------------------------- helpers
def butter(x, kind, fc, order=2):
    sos = signal.butter(order, np.asarray(fc) / (SR / 2), btype=kind, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def saw(freq, phase0=0.0):
    """PolyBLEP sawtooth, freq is an array (Hz)."""
    dt = np.asarray(freq, float) / SR
    ph = (phase0 + np.cumsum(dt)) % 1.0
    s = 2 * ph - 1
    m = ph < dt
    t = ph[m] / dt[m]
    s[m] -= t + t - t * t - 1
    m = ph > 1 - dt
    t = (ph[m] - 1) / dt[m]
    s[m] -= t * t + t + t + 1
    return s


def svf(x, fc, q, mode="low"):
    """Zero-delay state variable filter with per-sample cutoff / Q."""
    n = len(x)
    fc = np.broadcast_to(np.clip(np.asarray(fc, float), 20, 0.42 * SR), (n,))
    k = 1.0 / np.broadcast_to(np.asarray(q, float), (n,))
    g = np.tan(np.pi * fc / SR)
    a1 = 1.0 / (1.0 + g * (g + k))
    a2 = g * a1
    a3 = g * a2
    out = [0.0] * n
    ic1 = ic2 = 0.0
    low = mode == "low"
    i = 0
    for xi, c1, c2, c3 in zip(x.tolist(), a1.tolist(), a2.tolist(), a3.tolist()):
        v3 = xi - ic2
        v1 = c1 * ic1 + c2 * v3
        v2 = ic2 + c2 * ic1 + c3 * v3
        ic1 = 2 * v1 - ic1
        ic2 = 2 * v2 - ic2
        out[i] = v2 if low else v1
        i += 1
    return np.array(out)


def place(buf, sig, t, gain=1.0, pan=0.0):
    i = int(round(t * SR))
    if i >= len(buf) or i < 0:
        return
    n = min(len(sig), len(buf) - i)
    if buf.ndim == 1:
        buf[i:i + n] += gain * sig[:n]
    elif sig.ndim == 1:
        a = (pan + 1) * np.pi / 4
        buf[i:i + n, 0] += gain * np.cos(a) * 1.4142 * sig[:n]
        buf[i:i + n, 1] += gain * np.sin(a) * 1.4142 * sig[:n]
    else:
        buf[i:i + n] += gain * sig[:n]


def stereo(m):
    return np.stack([m, m], axis=1)


def env_ad(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / attack) * np.exp(-t / decay)


def fade_tail(x, ms=5):
    k = min(len(x), int(ms * SR / 1000))
    x[-k:] *= np.linspace(1, 0, k) if x.ndim == 1 else np.linspace(1, 0, k)[:, None]
    return x


def make_ir(tau, length, lo=None, hi=None, predelay=0.0):
    n = int(length * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-t / tau)[:, None]
    if lo:
        ir = butter(ir, "high", lo, 2)
    if hi:
        ir = butter(ir, "low", hi, 2)
    ir /= np.sqrt(np.sum(ir ** 2, axis=0))
    if predelay:
        ir = np.vstack([np.zeros((int(predelay * SR), 2)), ir])
    return ir


def reverb(x, ir):
    if x.ndim == 1:
        x = stereo(x)
    return np.stack([signal.fftconvolve(x[:, c], ir[:, c])[:N] for c in (0, 1)], axis=1)


def pingpong(x, dt, fb=0.5, taps=6, lp=3200):
    out = np.zeros((N, 2))
    d = int(round(dt * SR))
    cur = x.copy()
    for k in range(1, taps + 1):
        cur = butter(cur, "low", lp, 1) * fb
        sh = k * d
        if sh >= N:
            break
        out[sh:, k % 2] += cur[:N - sh]
    return out


def sidechain(times, depth, rel, pre=0.004):
    g = np.ones(N)
    r = int(rel * SR)
    p = int(pre * SR)
    x = np.linspace(0, 1, r)
    curve = 1 - depth * (1 - x * x * (3 - 2 * x))
    ramp = np.linspace(1, 1 - depth, p)
    for t in times:
        i = int(round(t * SR))
        if i - p >= 0:
            g[i - p:i] = np.minimum(g[i - p:i], ramp)
        n = min(r, N - i)
        if n > 0:
            g[i:i + n] = np.minimum(g[i:i + n], curve[:n])
    return g


def automation(points):
    """Log-interpolated automation from [(bar_index, value), ...]."""
    tb = np.array([p[0] for p in points]) * BAR
    v = np.log(np.array([p[1] for p in points], float))
    return np.exp(np.interp(T, tb, v))


# ---------------------------------------------------------------- sounds
def make_kick(dur=0.40):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = ROOT + 175 * np.exp(-t / 0.017) + 38 * np.exp(-t / 0.065)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.135) * np.minimum(1, t / 0.0006)
    click = butter(rng.standard_normal(n), "high", 2500, 2) * np.exp(-t / 0.0025) * 0.25
    return fade_tail(np.tanh(2.4 * body + click), 12)


def make_hat(decay, dur, seed_noise):
    n = int(dur * SR)
    t = np.arange(n) / SR
    metal = sum(np.sign(np.sin(2 * np.pi * f * 8.3 * t + ph))
                for f, ph in zip([205.3, 304.4, 369.6, 522.7, 540.0, 800.0], rng.uniform(0, 6, 6))) / 6
    x = butter(0.7 * metal + 0.6 * seed_noise[:n], "high", 7200, 4)
    return fade_tail(x * env_ad(n, 0.0005, decay), 4)


def make_clap():
    n = int(0.30 * SR)
    t = np.arange(n) / SR
    noise = butter(rng.standard_normal(n), "band", [900, 3600], 2)
    e = np.zeros(n)
    for off in (0.0, 0.011, 0.023):
        k = int(off * SR)
        e[k:] += np.exp(-t[:n - k] / 0.007)
    k = int(0.030 * SR)
    e[k:] += 0.8 * np.exp(-t[:n - k] / 0.085)
    return fade_tail(noise * e, 6)


def make_snare():
    n = int(0.14 * SR)
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * (185 + 60 * np.exp(-t / 0.01)) * t) * np.exp(-t / 0.035)
    noise = butter(rng.standard_normal(n), "high", 1400, 2) * np.exp(-t / 0.05)
    return fade_tail(0.6 * tone + 0.7 * noise, 4)


def make_rim():
    n = int(0.06 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 1730 * t) + 0.6 * np.sin(2 * np.pi * 460 * t)
    return x * np.exp(-t / 0.011)


def make_tom(f0):
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.6 * np.exp(-t / 0.03))
    return fade_tail(np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, 0.001, 0.08)), 6)


def make_stab():
    n = int(0.75 * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    cut = 240 + 2300 * np.exp(-t / 0.10)
    for ch in (0, 1):
        x = np.zeros(n)
        for semi in (24, 27, 31, 34):                  # Gm7, voiced from G3
            for cents in (-7, 6):
                f = ROOT * 2 ** (semi / 12 + cents / 1200)
                x += saw(np.full(n, f), rng.uniform())
        out[:, ch] = svf(x / 8, cut, 2.2) * env_ad(n, 0.002, 0.20)
    return fade_tail(out, 20)


def make_riser(dur, f0=300.0, f1=9000.0, power=2.0):
    n = int(dur * SR)
    x = np.linspace(0, 1, n)
    cut = f0 * (f1 / f0) ** x
    out = np.zeros((n, 2))
    for ch in (0, 1):
        out[:, ch] = svf(rng.standard_normal(n), cut, 3.0, "band") * x ** power
    return fade_tail(out / np.max(np.abs(out)), 8)


def make_boom(dur=1.4, f_hi=90.0, f_lo=36.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f_lo + (f_hi - f_lo) * np.exp(-t / 0.12)
    return fade_tail(np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, 0.002, 0.45)), 60)


# ---------------------------------------------------------------- arrangement
print("synthesizing ...")
kick = make_kick()
clap = make_clap()
snare = make_snare()
rim = make_rim()
stab = make_stab()

kick_times = []
for b in range(4, NBARS):
    for q in range(4):
        if (b == 7 and q == 3) or (b == 15 and q >= 2):
            continue
        kick_times.append(b * BAR + q * BEAT)
ghost_kicks = [11 * BAR + 14 * STEP]

# --- kick
kick_tr = np.zeros(N)
for t in kick_times:
    place(kick_tr, kick, t)
for t in ghost_kicks:
    place(kick_tr, kick, t, 0.7)
place(kick_tr, kick, T_END)
sc_times = kick_times + ghost_kicks + [T_END]

# muffled heartbeat kick in bars 3-4, filter opening
i0, i1 = int(2 * BAR * SR), int(4 * BAR * SR)
intro = np.zeros(N)
for b in (2, 3):
    for q in range(4):
        if b == 3 and q == 3:
            continue
        place(intro, kick, b * BAR + q * BEAT)
x = np.linspace(0, 1, i1 - i0)
intro_kick = np.zeros(N)
intro_kick[i0:i1] = svf(intro[i0:i1], 65 * (420 / 65) ** x, 0.8) * (0.55 + 0.4 * x)

# --- rumble: reverb of the kick, lowpassed, pumped
ir_rumble = make_ir(0.13, 0.9)
rumble = signal.fftconvolve(kick_tr, ir_rumble[:, 0])[:N]
rumble = butter(butter(rumble, "low", 105, 4), "high", 32, 2)
rumble = np.tanh(2.0 * rumble / np.max(np.abs(rumble)))
rumble *= sidechain(sc_times, 1.0, 0.30)
rumble[int(T_END * SR):] *= np.linspace(1, 0, N - int(T_END * SR)) ** 2

# --- rolling bass on the three 16ths after every kick
bass = np.zeros(N)
n_note = int(0.92 * STEP * SR)
tn = np.arange(n_note) / SR
vel = [0.0, 0.75, 1.0, 0.85]
for b in range(4, NBARS):
    for s in range(16):
        if s % 4 == 0 or (b == 15 and s >= 8):
            continue
        semi = 1 if (b % 2 == 1 and s >= 14) else 0          # flat second = phrygian colour
        f = ROOT * 2 ** (semi / 12)
        note = np.sin(2 * np.pi * f * tn) + 0.35 * saw(np.full(n_note, f))
        place(bass, fade_tail(note * env_ad(n_note, 0.004, 0.075), 5), b * BAR + s * STEP, vel[s % 4])
bass = np.tanh(1.5 * butter(bass, "low", 230, 2))
bass *= sidechain(sc_times, 0.8, 0.22)

# --- acid line (saw into resonant lowpass, cutoff opens across the track)
PAT_A = [0, None, 0, 12, 0, None, 1, 0, None, 0, 12, 0, 3, None, 0, 1]
PAT_B = [0, None, 0, 12, 0, None, 1, 0, None, 0, 12, 0, 10, None, 13, 12]
ACC = [1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0]
base_cut = automation([(0, 110), (2, 110), (4, 190), (8, 400), (12, 950), (15.5, 2300), (16, 3200), (17, 3200)])
env_amt = automation([(0, 60), (2, 60), (4, 220), (8, 700), (12, 1700), (16, 3200), (17, 3200)])
acid_q = automation([(0, 2.5), (4, 3.0), (8, 4.5), (12, 6.5), (16, 8.5), (17, 8.5)])
acid_gain = automation([(0, 0.5), (2, 0.5), (4, 0.8), (8, 0.9), (12, 1.0), (17, 1.0)])
acid_f = np.full(N, 2 * ROOT)
acid_amp = np.zeros(N)
acid_cut = base_cut.copy()
for b in range(2, NBARS):
    pat = PAT_B if b % 4 == 3 else PAT_A
    for s in range(16):
        if pat[s] is None:
            continue
        a, e = int(round((b * BAR + s * STEP) * SR)), int(round((b * BAR + (s + 1) * STEP) * SR))
        n = e - a
        tt = np.arange(n) / SR
        acid_f[a:e] = 2 * ROOT * 2 ** (pat[s] / 12)
        gate = int(0.8 * n)
        amp = env_ad(n, 0.002, 0.11) * (1.0 if ACC[s] else 0.68)
        amp[gate:] *= np.linspace(1, 0, n - gate)
        acid_amp[a:e] = amp
        acid_cut[a:e] = base_cut[a:e] + env_amt[a:e] * (1.35 if ACC[s] else 0.7) * np.exp(-tt / 0.07)
a0 = int(2 * BAR * SR)
acid = np.zeros(N)
acid[a0:] = svf((saw(acid_f) * acid_amp)[a0:], acid_cut[a0:], acid_q[a0:])
acid = butter(np.tanh(2.2 * acid), "high", 130, 2) * acid_gain
acid *= sidechain(sc_times, 0.35, 0.18)

# --- drone (detuned saws, slow filter) + sub for the kickless opening
drone = np.zeros((N, 2))
ramp = np.clip(T / T_END, 0, 1)
for ch, (cents, phi) in enumerate([((-9, -2, 5, 12), 0.0), ((-12, -4, 3, 9), 1.9)]):
    x = sum(saw(np.full(N, 2 * ROOT * 2 ** (c / 1200)), rng.uniform()) for c in cents)
    x = x + 0.45 * saw(np.full(N, 3 * ROOT * 2 ** (cents[0] / 2400)), rng.uniform())   # fifth above
    x = x + 0.30 * saw(np.full(N, 2 * ROOT * 2 ** (1 / 12)), rng.uniform()) * ramp      # flat second creeps in
    cut = 210 + 110 * np.sin(2 * np.pi * 0.11 * T + phi) + 520 * ramp ** 2
    drone[:, ch] = svf(x / 5, cut, 1.6)
drone_env = np.interp(T, [0, 1.5 * BAR, 4 * BAR, 4 * BAR + 0.05, T_END, T_END + TAIL],
                      [0.35, 1.0, 1.0, 0.6, 0.75, 0.0])
drone *= (drone_env * sidechain(sc_times, 0.55, 0.30))[:, None]
sub = np.sin(2 * np.pi * ROOT * T) * np.interp(T, [0, 0.4, 3.5 * BAR, 4 * BAR], [0, 1, 1, 0])

# --- dark air texture
tex = butter(rng.standard_normal((N, 2)), "band", [500, 4200], 2)
tex[:, 0] *= (0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * T)) ** 2
tex[:, 1] *= (0.55 + 0.45 * np.sin(2 * np.pi * 0.19 * T + 2.0)) ** 2
tex *= np.interp(T, [0, BAR, T_END, T_END + TAIL], [0.3, 1.0, 0.7, 0.0])[:, None]

# --- hats, ride, clap, percussion
hats = np.zeros((N, 2))
chh = [make_hat(0.016, 0.08, rng.standard_normal(SR)) for _ in range(4)]
ohh = make_hat(0.085, 0.24, rng.standard_normal(SR))
ride = butter(make_hat(0.16, 0.4, rng.standard_normal(SR)), "low", 11000, 2)
cvel = [0.55, 0.30, 0.45, 0.36]
for b in range(2, NBARS):
    level = [0, 0, 0.18, 0.35, 0.6, 0.6, 0.7, 0.7, 1, 1, 1, 1, 1.15, 1.15, 1.2, 1.2][b]
    for s in range(16):
        t = b * BAR + s * STEP
        place(hats, chh[rng.integers(4)], t, level * cvel[s % 4] * rng.uniform(0.85, 1.1) * 0.20,
              pan=0.18 * (1 if s % 2 else -1))
        if s % 4 == 2 and b >= 6:
            place(hats, ohh, t, (0.10 if b < 8 else 0.17), pan=0.1)
        if s % 2 == 0 and b >= 12:
            place(hats, ride, t, 0.055 if s % 4 else 0.035, pan=-0.3)

clap_tr = np.zeros(N)
for b in range(8, NBARS):
    for q in (1, 3):
        if b == 15 and q == 3:
            continue
        place(clap_tr, clap, b * BAR + q * BEAT)

perc = np.zeros((N, 2))
perc_mono = np.zeros(N)
for b in range(4, NBARS):
    for s in (3, 6, 11, 14):
        place(perc, rim, b * BAR + s * STEP, 0.16, pan=0.35)
        place(perc_mono, rim, b * BAR + s * STEP, 0.16)
    if b >= 12:
        for s, f0 in ((7, 150), (10, 118), (15, 150)):
            if b == 15 and s >= 8:
                continue
            place(perc, make_tom(f0), b * BAR + s * STEP, 0.30, pan=-0.35)

roll = np.zeros(N)
hits = [15 * BAR + 8 * STEP + k * STEP for k in range(4)] + [15 * BAR + 12 * STEP + k * STEP / 2 for k in range(8)]
for k, t in enumerate(hits):
    place(roll, snare, t, 0.3 + 0.7 * k / (len(hits) - 1))

# --- stabs
stab_tr = np.zeros((N, 2))
stab_far = np.zeros((N, 2))
place(stab_far, stab, 1 * BAR + 8 * STEP, 0.6)
place(stab_far, stab, 3 * BAR + 8 * STEP, 0.8)
for b in range(8, NBARS):
    place(stab_tr, stab, b * BAR + 3 * STEP, 1.0)
    if b % 2 == 1 and b != 15:
        place(stab_tr, stab, b * BAR + 10 * STEP, 0.8)
stab_tr *= sidechain(sc_times, 0.4, 0.2)[:, None]

# --- risers and impacts
fx = np.zeros((N, 2))
place(fx, make_riser(BAR), 3 * BAR, 0.5)
place(fx, make_riser(2 * BEAT, 500, 7000), 7 * BAR + 2 * BEAT, 0.4)
place(fx, make_riser(BAR, 250, 11000, 2.5), 15 * BAR, 0.8)
boom = np.zeros(N)
place(boom, make_boom(1.6, 80, 38), 0.0, 0.6)
place(boom, make_boom(1.4, 110, 36), T_END, 0.9)
crash_n = int(1.4 * SR)
crash = butter(rng.standard_normal((crash_n, 2)), "high", 2800, 2) * env_ad(crash_n, 0.001, 0.32)[:, None]
crash /= np.max(np.abs(crash))
crash_tr = np.zeros((N, 2))
place(crash_tr, crash, T_END, 0.30)
place(crash_tr, butter(crash, "low", 1800, 2), 0.0, 0.35)
place(crash_tr, crash, 8 * BAR, 0.12)

# ---------------------------------------------------------------- mix
print("mixing ...")
ir_big = make_ir(0.55, 3.2, lo=280, hi=6000, predelay=0.018)
ir_room = make_ir(0.16, 1.0, lo=350, hi=8000, predelay=0.006)

acid_st = stereo(acid) * 0.32 + pingpong(acid, 3 * STEP, 0.5, 5) * 0.20
stab_st = stab_tr * 0.30 + pingpong(stab_tr.mean(axis=1), 3 * STEP, 0.55, 6, 2600) * 0.16
perc_st = perc + pingpong(perc_mono, 3 * STEP, 0.45, 4, 4000) * 0.6

send_big = (stab_tr * 0.30 + stab_far * 0.55 + stereo(acid) * 0.06 + fx * 0.35 + crash_tr * 0.8
            + stereo(boom) * 0.25 + tex * 0.10 + stereo(roll) * 0.10)
send_room = stereo(clap_tr) * 0.30 + perc * 0.5 + stereo(roll) * 0.25 + hats * 0.15

stems = {
    "kick": stereo(kick_tr) * 0.85,
    "intro_kick": stereo(intro_kick) * 0.55,
    "rumble": stereo(rumble) * 0.20,
    "bass": stereo(bass) * 0.42,
    "sub": stereo(sub) * 0.12,
    "acid": acid_st,
    "drone": drone * 0.50,
    "tex": tex * 0.05,
    "hats": hats * 2.0,
    "clap": stereo(clap_tr) * 0.42,
    "perc": perc_st * 1.2,
    "roll": stereo(roll) * 0.30,
    "stab": stab_st,
    "fx": fx * 0.42 + crash_tr * 0.5,
    "boom": stereo(boom) * 0.45,
    "rev_big": butter(reverb(send_big, ir_big), "high", 250, 2) * 1.6,
    "rev_room": reverb(send_room, ir_room) * 1.6,
}
mix = np.zeros((N, 2))
for name, s in stems.items():
    print(f"  {name:10s} peak {np.max(np.abs(s)):.3f}  rms {np.sqrt(np.mean(s ** 2)):.4f}")
    mix += s

# ---------------------------------------------------------------- master
mix = butter(mix, "high", 22, 2)
mid = mix.mean(axis=1)
side = (mix[:, 0] - mix[:, 1]) / 2
side = butter(side, "high", 140, 2)                 # mono below ~140 Hz
mix = np.stack([mid + side, mid - side], axis=1)

DRIVE = 1.1
mix = np.tanh(mix * DRIVE * 0.9) / 0.9              # glue / soft saturation


def limiter(x, ceiling=10 ** (-1.0 / 20), look_ms=4.0, rel_ms=90.0):
    up = signal.resample_poly(x, 4, 1, axis=0)       # 4x oversampled peak detection (true peak)
    peak = np.max(np.abs(up).reshape(len(x), 4, 2), axis=(1, 2))
    need = np.minimum(1.0, ceiling / np.maximum(peak, 1e-9))
    look = int(look_ms * SR / 1000)
    g = minimum_filter1d(need, size=2 * look + 1)
    coef = 1 - np.exp(-1 / (rel_ms * SR / 1000))
    out = [1.0] * len(g)
    cur = 1.0
    i = 0
    for gi in g.tolist():
        cur = gi if gi < cur else cur + (gi - cur) * coef
        out[i] = cur
        i += 1
    g = uniform_filter1d(np.minimum(np.array(out), g), size=look)
    print(f"  limiter: max reduction {-20 * np.log10(g.min()):.1f} dB, active {100 * np.mean(g < 0.999):.0f}% of samples")
    return x * g[:, None]


mix = limiter(mix * 1.0)
k = int(0.3 * SR)
mix[-k:] *= np.linspace(1, 0, k)[:, None] ** 2
mix[:48] *= np.linspace(0, 1, 48)[:, None]

wav = os.path.join(HERE, "techno.wav")
mp3 = os.path.join(HERE, "techno.mp3")
sf.write(wav, mix, SR, subtype="PCM_24")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-codec:a", "libmp3lame", "-b:a", "320k", mp3],
               check=True)
print(f"wrote {wav}\nwrote {mp3}\n{N / SR:.2f} s, peak {20 * np.log10(np.max(np.abs(mix))):.2f} dBFS")
