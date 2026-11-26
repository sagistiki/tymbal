"""Findings of the final review of the acoustic and writing stages, each pinned by a test."""
import time

import numpy as np
import pytest

from tymbal import measure as M
from tymbal import moves
from tymbal.compose import scale
from tymbal.core import SR, secs
from tymbal.listening import arena
from tymbal.session import Session
from tymbal.synths.acoustic import acoustic_voice


def am_depth(x, lo=1500.0, hi=6000.0):
    from scipy.signal import butter, sosfilt
    sos = butter(4, [lo, hi], btype="band", fs=SR, output="sos")
    y = np.abs(sosfilt(sos, x))
    k = secs(0.01)
    env = y[: len(y) // k * k].reshape(-1, k).mean(1)[100:280]     # 1 s to 2.8 s: the held note
    return float(env.std() / env.mean())


def test_the_vibrato_timbre_swing_reaches_both_ears():
    p = {"model": "bowed", "partials": 30, "bright": 0.5, "vib": 0.3, "vib_delay": 0.0, "vib_timbre": 0.8,
         "width": 0.6, "players": 1, "attack": 0.1}
    x = acoustic_voice(220.0, 3.0, p, 0.8, seed=1)
    left, right = am_depth(x[:, 0]), am_depth(x[:, 1])
    assert right > 0.6 * left, (left, right)          # before: L 0.67, R 0.02


def test_a_long_section_note_stays_affordable():
    p = {"model": "bowed", "partials": 40, "players": 8, "attack": 0.3, "width": 0.7, "vib": 0.2, "jitter": 0.5}
    t0 = time.perf_counter()
    acoustic_voice(220.0, 8.0, p, 0.8, seed=0)
    assert time.perf_counter() - t0 < 6.0


def test_the_arena_refuses_a_repeated_or_unsafe_pair_id(tmp_path):
    a = tmp_path / "a.wav"
    import soundfile as sf
    sf.write(a, np.zeros((SR, 2)), SR)
    for ids in (["x", "x"], ["a/b"], ["_seed"]):
        with pytest.raises(ValueError):
            arena.build([{"id": i, "brief": "b", "a": a, "b": a} for i in ids], tmp_path / "out", "t")


def test_answer_follows_the_scale_into_every_octave():
    sc = scale("A3", "minor")
    call = [(0, 1, "C6"), (1, 1, "E6"), (2, 1, "G6"), (3, 1, "A1")]
    got = [n[2] for n in moves.answer(call, sc, -1)]
    assert got == [83, 86, 89, 31]                # B5, D6, F6, G1: one step down each, in its own octave


def test_a_fill_lands_in_the_last_beat_of_a_three_four_bar():
    s = Session(bpm=120, beats_per_bar=3)
    tr = s.track("sn", "snare_rim")
    moves.fill(tr, 1)
    times = [h[0] for h in tr._hits]
    assert min(times) >= s.at(1) + 2 * s.beat - 1e-9 and max(times) < s.at(2)
