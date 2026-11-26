"""Sagi's notes on listening round 5, each stated as a measurement (before the fix in the comment).

Passing is necessary, not sufficient: his ear decides.
"""
import numpy as np

from tymbal import measure as M
from tymbal import presets
from tymbal.core import SR, mtof, secs
from tymbal.presets import store
from tymbal.synths import acoustic_note


def frames_db(x, ms=20):
    m = x.mean(axis=1)
    k = secs(ms / 1000)
    n = len(m) // k
    return 20 * np.log10(np.sqrt((m[:n * k].reshape(n, k) ** 2).mean(1)) + 1e-12)


def between_harmonics_db(x, f0, n=6):
    m = x.mean(axis=1)
    mag = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    fr = np.fft.rfftfreq(len(m), 1 / SR)
    on = sum(mag[(fr > f0 * k * 0.97) & (fr < f0 * k * 1.03)].sum() for k in range(1, n + 1))
    off = sum(mag[(fr > f0 * (k + 0.25)) & (fr < f0 * (k + 0.75))].sum() for k in range(1, n))
    return 10 * np.log10(off / on)


def pitch_wander_cents(x, f0):
    seg = x[secs(0.4):secs(1.6)]
    k = secs(0.05)
    f = [M.f0(seg[i:i + 2 * k], hint=f0) for i in range(0, len(seg) - 2 * k, k)]
    return float(np.std(1200 * np.log2(np.array(f) / f0)))


def note(pid, f=440.0, dur=2.0, vel=0.8, **over):
    return acoustic_note({**presets.get(pid).params, **over})(f, dur, vel, 0)


# "לחליל גם חסר אוויר ... הוא נשמע דיגיטלי מדי ... נשמע אלקטרוני"
def test_the_flute_has_air_between_its_harmonics():
    x = note("flute", vib=0.0)[secs(0.3):secs(1.8)]
    assert between_harmonics_db(x, 440.0) >= -26.0                # before: -39.7 dB, almost a pure synth tone


def test_the_flute_breathes_unsteadily_like_a_player():
    x = note("flute", vib=0.0)
    assert np.std(frames_db(x[secs(0.4):secs(1.6)])) >= 0.3        # before: 0.05 dB, machine-steady
    assert pitch_wander_cents(x, 440.0) >= 1.0                       # before: 0.02 cents


# "גם הכינורות חסר להם טבעיות ועדינות"
def test_the_strings_are_softer_on_top():
    y = note("strings_section")
    assert M.band_db(y, 4000, 20000) - M.band_db(y, 20, 20000) <= -25.0     # before: -19.8 dB


def test_each_string_player_drifts_a_little():
    y = note("strings_section", players=1, vib=0.0)
    assert pitch_wander_cents(y, 440.0) >= 1.0


# "הפסנתר לא נשמע כאילו יש לו מספיק חלל"
def test_the_piano_has_a_room_around_it():
    z = store.probe(presets.get("piano"))
    env = M.envelope(z)
    tail = np.nonzero(env > env.max() * 0.01)[0][-1] / SR
    assert tail >= 2.2 and M.width(z) >= 0.6                         # before: 1.2 s and 0.55


def test_the_piano_spreads_low_to_high_across_the_stereo_field():
    p = presets.get("piano").params
    low = acoustic_note(p)(float(mtof(36)), 1.0, 0.8, 0)
    high = acoustic_note(p)(float(mtof(84)), 1.0, 0.8, 0)
    bal = lambda x: 10 * np.log10((x[:, 1] ** 2).sum() / (x[:, 0] ** 2).sum())
    assert bal(high) - bal(low) >= 2.0                                # low notes lean left, high notes right
