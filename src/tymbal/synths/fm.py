"""FM engine: four operators with a free modulation matrix."""
import numpy as np
from numba import njit

from ..core import (SR, TAU, biquad, drift, env_adsr, env_gate, hp1, ladder, lp1, mtof, noise, osc_pulse,
                    osc_saw, osc_sine, osc_tri, place, secs, smooth, svf, to_stereo)
from .play import line_arrays


@njit(cache=True)
def _fm4(freq, ratios, fixed, env, M, outv, ph0):
    n = len(freq)
    out = np.zeros(n)
    ph = ph0.copy()
    cur = np.zeros(4)
    p1 = np.zeros(4)
    p2 = np.zeros(4)
    for i in range(n):
        for o in range(3, -1, -1):
            mod = 0.0
            for j in range(4):
                m = M[j, o]
                if m != 0.0:
                    if j > o:
                        mod += m * cur[j]
                    else:
                        mod += m * 0.5 * (p1[j] + p2[j])
            cur[o] = np.sin(TAU * ph[o] + mod) * env[o, i]
            ph[o] += (freq[i] * ratios[o] + fixed[o]) / SR
            if ph[o] >= 1.0:
                ph[o] -= 1.0
        s = 0.0
        for o in range(4):
            s += outv[o] * cur[o]
            p2[o] = p1[o]
            p1[o] = cur[o]
        out[i] = s
    return out


def fm_voice(freq, gate_n, p, vel=1.0, seed=0):
    """freq: per-sample array. p['ops']: 4 dicts (ratio, level, a, d, s, r, vel, fixed).
    p['mod']: list of (src, dst, amount); p['out']: 4 carrier gains."""
    n = len(freq)
    rng = np.random.default_rng(seed + 5)
    ops = p["ops"]
    env = np.zeros((4, n))
    f_mid = float(np.median(freq))
    ks = (261.63 / max(f_mid, 20.0)) ** p.get("keyscale", 0.3)
    outv = np.array(p["out"], dtype=float)
    for o, op in enumerate(ops):
        e = env_adsr(n, gate_n, op.get("a", 0.002), op.get("d", 0.5), op.get("s", 0.0), op.get("r", 0.3))
        lv = op["level"] * (1.0 - op.get("vel", 0.5) * (1.0 - vel))
        if outv[o] == 0.0:
            lv *= ks
        env[o] = e * lv
    M = np.zeros((4, 4))
    for src, dst, amt in p["mod"]:
        M[src, dst] = amt
    # "cents" detunes an operator in proportion to pitch; "fixed" adds Hz and so drifts out of tune on low notes
    ratios = np.array([op["ratio"] * 2.0 ** (op.get("cents", 0.0) / 1200.0) for op in ops], dtype=float)
    fixed = np.array([op.get("fixed", 0.0) for op in ops], dtype=float)
    t = np.arange(n) / SR
    semis = np.zeros(n)
    if p.get("vib", 0) > 0:
        semis = p["vib"] * np.sin(TAU * p.get("vib_rate", 5.5) * t) * np.clip((t - p.get("vib_delay", 0.25)) / 0.4, 0, 1)
    cents = p.get("stereo_cents", 3.0)
    chans = []
    for c, sgn in enumerate((-1.0, 1.0)):
        f = freq * 2.0 ** ((semis + sgn * cents / 100.0) / 12.0)
        ph0 = rng.random(4) * p.get("phase_rand", 0.0)
        chans.append(_fm4(f, ratios, fixed, env, M, outv, ph0))
    x = hp1(np.stack(chans, axis=1), 20.0) * p.get("gain", 0.5) * vel ** p.get("vel_amp", 0.5)
    w = p.get("width", 0.6)  # blend toward mono to keep the image stable
    m = x.mean(axis=1, keepdims=True)
    return m + (x - m) * w


def fm_note(p):
    def voice(f, dur, vel, seed):
        rel = max(op.get("r", 0.3) for op in p["ops"])
        n = secs(dur + rel * 1.3 + 0.05)
        return fm_voice(np.full(n, f), secs(dur), p, vel, seed)
    return voice


def fm_line(p, notes, total, glide=0.0):
    """Monophonic FM: each note rendered on a gliding pitch curve, retriggered."""
    f, _, _ = line_arrays(notes, total, glide)
    buf = np.zeros((secs(total), 2))
    rel = max(op.get("r", 0.3) for op in p["ops"])
    for k, nt in enumerate(sorted(notes, key=lambda x: x[0])):
        t, d, m, v = nt[:4]
        i0 = secs(t)
        n = min(len(f) - i0, secs(d + rel * 1.3 + 0.05))
        x = fm_voice(f[i0:i0 + n], secs(d), p, v, k)
        place(buf, x, t)
    return buf
