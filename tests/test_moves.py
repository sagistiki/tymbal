"""Moves: small things a producer does to a session so it does not sit still."""
import numpy as np
import pytest

from tymbal import compose as C
from tymbal import fx, moves
from tymbal import measure as M
from tymbal.core import SR, secs
from tymbal.session import Session


def test_vary_keeps_the_downbeat_and_length():
    base = "x.....x...x....."
    for seed in range(20):
        v = moves.vary(base, amount=0.5, seed=seed)
        assert len(v) == 16 and v[0] == "x" and any(c in "xXo" for c in v)
    assert moves.vary(base, amount=0.0, seed=3) == base


def test_vary_is_seeded():
    assert moves.vary("x...x...x...x...", 0.4, seed=7) == moves.vary("x...x...x...x...", 0.4, seed=7)
    assert len({moves.vary("x...x...x...x...", 0.4, seed=s) for s in range(10)}) > 3


def test_halftime_moves_the_snare_to_beat_three():
    assert moves.halftime("x.......x.......") == "x..............."
    assert moves.halftime("....x.......x...") == "........x......."
    assert moves.double("x.......x.......") == "x...x...x...x..."


def basic(bars=2):
    s = Session(bpm=120)
    s.section("a", bars)
    return s


def test_fill_lands_in_the_last_beat():
    s = basic()
    sn = s.track("snare", "snare_808", level=-16)
    moves.fill(sn, 1, kind="roll")
    times = [t for t, _ in sn._hits]
    assert times and all(s.at(1, 12) - 1e-6 <= t < s.at(2) for t in times) and len(times) == 4
    vels = [v for _, v in sorted(sn._hits)]
    assert vels == sorted(vels)                              # a roll rises
    moves.fill(sn, 0, kind="stutter")
    assert len([t for t, _ in sn._hits if t < s.at(1)]) == 8


def test_breath_is_silent_in_the_gap_and_spares_what_it_is_told():
    s = basic()
    s.track("pad", "pad_sub_strings", level=-20).notes([(0.0, 4.0, 57, 0.8)])
    s.track("keep", "pad_sub_strings", level=-20).notes([(0.0, 4.0, 64, 0.8)])
    moves.breath(s, 1, steps=2, spare=("keep",))
    r = s.render()
    gap = slice(secs(s.at(1) - 2 * s.step + 0.01), secs(s.at(1) - 0.01))
    assert np.abs(r.stems["pad"][gap]).max() < 1e-3 and np.abs(r.stems["keep"][gap]).max() > 1e-2


def test_breath_restores_the_track_curve():
    s = basic()
    tr = s.track("pad", "pad_sub_strings", level=-20).notes([(0.0, 4.0, 57, 0.8)])
    tr.gain([(0.0, -12.0), (4.0, -12.0)])
    moves.breath(s, 1, steps=1)
    curve = dict(tr._gain)
    after = min(t for t in curve if t >= s.at(1))
    assert curve[after] == pytest.approx(-12.0)


def test_riser_ends_on_the_bar():
    s = basic(4)
    tr = moves.riser_into(s, 2, seconds=2.0)
    (t, _), = tr._hits
    assert t == pytest.approx(s.at(2) - 2.0) and tr.params["length"] == 2.0


def test_sweep_opens_the_filter_over_time():
    s = basic()
    # a bright source, so there is something for the filter to reveal
    tr = s.track("pad", "supersaw", level=-20).notes([(0.0, 4.0, 57, 0.8), (0.0, 4.0, 64, 0.8)])
    moves.sweep(tr, start=0.0, time=4.0, f_from=200.0, f_to=12000.0)
    x = s.render().stems["pad"]
    assert M.centroid(x[secs(3.0):secs(3.9)]) >= 1.7 * M.centroid(x[secs(0.1):secs(1.0)])     # power-weighted: the fundamentals hold it down


def test_answer_keeps_the_rhythm_and_lands_where_told():
    sc = C.scale("A3", "minor")
    call = [(0, 2, 69, 0.9), (2, 2, 72, 0.8), (4, 4, 76, 0.9)]
    a = moves.answer(call, sc, move=-1, end_on=69)
    assert [n[:2] for n in a] == [n[:2] for n in call] and a[-1][2] == 69
    assert a[0][2] == 67 and a[1][2] == 71                    # one scale degree down
