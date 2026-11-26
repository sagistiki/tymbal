"""Resampling: bounce tracks to a clip, slice it, chop it, reverse it, pitch it. The material is always ours."""
import numpy as np
import pytest

from tymbal import compose as C
from tymbal import measure as M
from tymbal.clip import Clip
from tymbal.core import SR, secs
from tymbal.session import Session


def saw(f, seconds, amp=0.4):
    t = np.arange(secs(seconds)) / SR
    x = amp * (2.0 * ((f * t) % 1.0) - 1.0)
    return np.stack([x, x], axis=1)


def beat(cache_dir=None, kick="x.........x....."):
    s = Session(bpm=170, cache_dir=cache_dir, target_lufs=-16)
    s.section("a", 2)
    s.track("kick", "kick_house", level=-15).hits(C.steps(kick), bars=range(2))
    s.track("snare", "snare_808", level=-16).hits(C.steps("....x.......x..."), bars=range(2))
    s.track("hat", "hat_trap", level=-24).hits(C.steps("x.x.x.x.x.x.x.x."), bars=range(2))
    s.track("ghost", "kick_house", level=-15)                      # a track with no hits
    return s


def test_bounce_and_chop_a_synthesised_break():
    s = beat()
    brk = s.bounce(["kick", "snare", "hat"], bars=2)
    s.track("break", brk.slice(16), level=-14).chops(0, [(0, 0), (4, 4), (6, 6), (8, 12), (12, 4)], repeat=2, every=1)
    r = s.render()
    assert set(r.stems) == {"break", "ghost"} and np.abs(r.stems["break"]).max() > 0.01   # sources muted by default
    assert s.tracks["kick"].muted and not s.tracks["break"].muted


def test_keep_leaves_the_sources_in_the_mix():
    s = beat()
    s.bounce("kick", bars=1, keep=True)
    assert "kick" in s.render().stems


def test_reverse_pitch_and_lengths():
    c = Clip.from_array(saw(110, 1.0))
    assert len(c.pitch(12).render()) == pytest.approx(SR / 2, abs=4)
    assert len(c.pitch(-12).render()) == pytest.approx(2 * SR, abs=8)
    assert np.allclose(c.reverse().render()[::-1], c.render())
    assert c.seconds == pytest.approx(1.0) and len(c.stutter(0.1, 4).render()) == SR + secs(0.3)
    assert len(c.slice(4)[1].render()) == SR // 4


def test_slice_edges_are_refused_or_padded_in_words():
    s = beat()
    long = s.bounce("kick", bars=(1, 4), keep=True)                       # runs 3 bars past the 2-bar piece
    assert len(long.render(s)) == pytest.approx(4 * s.bar * SR, abs=2)
    assert np.abs(long.render(s)[secs(1.2 * s.bar):]).max() == 0.0       # padded with silence
    with pytest.raises(ValueError, match="16 slices"):
        s.track("b", long.slice(16)).chops(0, [(0, 16)])
    assert np.abs(s.bounce("ghost", keep=True).render(s)).max() == 0.0
    with pytest.raises(ValueError, match="nosuch"):
        s.bounce("nosuch")
    with pytest.raises(ValueError, match="session"):
        long.render()


def chopped(cache_dir, kick):
    s = beat(cache_dir, kick)
    s.track("break", s.bounce(["kick", "snare"], bars=2).slice(8), level=-14).chops(0, [(0, 0), (4, 2), (8, 4), (12, 6)])
    return s


def test_a_clip_track_rebuilds_when_its_source_changes(tmp_path):
    a = chopped(tmp_path, "x.........x.....")
    first = a.render().stems["break"]
    b = chopped(tmp_path, "x.x.x.x.x.x.x.x.")
    second = b.render().stems["break"]
    assert "break" in b.rendered and not np.array_equal(first, second)
    c = chopped(tmp_path, "x.x.x.x.x.x.x.x.")
    c.render()
    assert c.rendered == []                                               # nothing changed: all from the cache


def test_chop_events_never_start_before_zero_and_choke_each_other():
    s = beat()
    t = s.track("b", s.bounce("kick", bars=1).slice(4))
    t.chops(0, [(-3, 0), (2, 1, 0.5, 7)])
    assert t._chops[0][0] == 0.0 and t._chops[1][1:] == (1, 0.5, 7.0)
    x = s.render().stems["b"]
    assert np.isfinite(x).all()


def test_a_whole_clip_plays_on_hits():
    s = beat()
    hit = Clip.from_array(saw(220, 0.2)).fade(0.0, 0.05)
    s.track("stab", hit, level=-18).hits(C.steps("x...x..."), bars=[0])
    assert M.f0(s.render().stems["stab"][: secs(0.15)], hint=220) == pytest.approx(220, abs=3)
