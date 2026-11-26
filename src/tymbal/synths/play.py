"""Note sequencing shared by the engines: polyphonic placement and monophonic lines."""
import numpy as np
from numba import njit

from ..core import (SR, TAU, biquad, drift, env_adsr, env_gate, hp1, ladder, lp1, mtof, noise, osc_pulse,
                    osc_saw, osc_sine, osc_tri, place, secs, smooth, svf, to_stereo)


def play_poly(voice, notes, total, gain=1.0):
    """notes: (start_s, dur_s, midi, vel). voice(freq_hz, dur, vel, seed) -> (n,2)."""
    buf = np.zeros((secs(total), 2))
    for k, nt in enumerate(notes):
        t, d, m, v = nt[:4]
        place(buf, voice(float(mtof(m)), d, v, k), t, gain)
    return buf


def line_arrays(notes, total, glide=0.0):
    """Mono line -> (freq array, gate array, vel array). 5th item True = legato slide."""
    n = secs(total)
    f = np.zeros(n)
    gate = np.zeros(n)
    vel = np.ones(n)
    notes = sorted(notes, key=lambda x: x[0])
    for k, nt in enumerate(notes):
        t, d, m, v = nt[:4]
        legato = len(nt) > 4 and nt[4]
        i0, i1 = secs(t), min(n, secs(t + d))
        f[i0:] = mtof(m)
        vel[i0:] = v
        gate[i0:i1] = 1.0
        if not legato and i0 >= 3:
            gate[i0 - 3:i0] = 0.0
    first = secs(notes[0][0])
    f[:first] = f[first]
    if glide > 0:
        f = np.exp(smooth(np.log(f), glide))
    return f, gate, vel
