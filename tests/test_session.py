"""Session: tracks, patterns and sections rendered to a measured, mastered mix."""
import json

import numpy as np
import pytest

from tymbal import compose as C
from tymbal import measure as M
from tymbal.core import SR, mtof
from tymbal.session import Session


def beat_session(**kw):
    s = Session(bpm=120, seed=1, **kw)
    s.section("a", 2)
    s.section("b", 2)
    s.track("kick", "kick_house", level=-15, bus="drums").hits(C.steps("x...x...x...x..."), bars=range(4))
    s.track("hat", "hat_trap", level=-24, bus="drums").hits(C.steps("..x...x...x...x.", vel=0.8), bars=range(4))
    s.track("bass", "bass_sub_moog", level=-18, line=True, glide=0.01, duck=("kick", 4.0)).at(
        0, [(0, 3, "F1", 1.0), (6, 2, "Ab1", 0.9), (10, 4, "F1", 0.9)], repeat=4)
    s.track("pad", "pad_sub_strings", level=-22, fx=[("hall", {"mix": 0.2})]).at(0, C.chord_notes("F3", "m7", 0, 32, 0.7), repeat=2, every=2)
    return s


# ------------------------------------------------------------------ compose helpers
def test_steps_reads_a_pattern_string():
    assert C.steps("x..x", vel=0.9) == [(0, 0.9), (3, 0.9)]
    assert C.steps("X.x.o", vel=0.8) == [(0, 1.0), (2, 0.8), (4, 0.4)]      # X accent, x normal, o ghost


def test_chords_scales_and_euclid():
    assert C.chord("F3", "m7") == [53, 56, 60, 63]
    assert C.chord("C4", "maj9") == [60, 64, 67, 71, 74]
    assert C.scale("D4", "minor")[:8] == [62, 64, 65, 67, 69, 70, 72, 74]
    assert C.euclid(3, 8) == [0, 3, 6]
    notes = C.chord_notes("F3", "m7", 0, 8, 0.7)
    assert notes == [(0, 8, 53, 0.7), (0, 8, 56, 0.7), (0, 8, 60, 0.7), (0, 8, 63, 0.7)]


def test_humanize_is_seeded_and_small():
    hits = [(i, 0.8) for i in range(16)]
    a, b = C.humanize(hits, time=0.1, vel=0.1, seed=4), C.humanize(hits, time=0.1, vel=0.1, seed=4)
    assert a == b and a != hits and all(abs(x[0] - y[0]) <= 0.1 and 0 < x[1] <= 1 for x, y in zip(a, hits))


# ------------------------------------------------------------------ timing
def test_session_time_grid():
    s = Session(bpm=120)
    s.section("intro", 4)
    s.section("main", 8)
    assert s.bar == 2.0 and s.step == 0.125 and s.seconds == 24.0
    assert s.at(1) == 2.0 and s.at(1, 4) == 2.5 and s.at("main") == 8.0 and s.at("main", 2) == 8.25


def test_swing_delays_the_off_sixteenths():
    s = Session(bpm=120, swing=0.6)
    assert s.at(0, 1) == pytest.approx(0.125 + 0.2 * 0.125) and s.at(0, 2) == 0.25


# ------------------------------------------------------------------ rendering
def test_render_gives_exact_length_stems_and_a_mastered_mix():
    r = beat_session().render()
    assert r.mix.shape == (8 * SR, 2) and set(r.stems) == {"kick", "hat", "bass", "pad"}
    assert abs(M.lufs(r.mix) - (-14.0)) < 0.6 and M.true_peak_db(r.mix) <= -0.9
    assert np.isfinite(r.mix).all()


def test_tracks_sit_at_their_loudness_budget_before_the_master():
    r = beat_session().render()
    assert abs(M.lufs(r.stems["pad"]) - (-22.0)) < 0.5 and abs(M.lufs(r.stems["kick"]) - (-15.0)) < 0.5


def test_render_is_deterministic():
    assert np.array_equal(beat_session().render().mix, beat_session().render().mix)


def test_changing_one_track_re_renders_only_that_track(tmp_path):
    a = beat_session(cache_dir=tmp_path)
    a.render()
    assert sorted(a.rendered) == ["bass", "hat", "kick", "pad"]
    b = beat_session(cache_dir=tmp_path)
    b.render()
    assert b.rendered == []
    c = beat_session(cache_dir=tmp_path)
    c.tracks["hat"].hits(C.steps("x"), bars=[3])
    c.render()
    assert c.rendered == ["hat"]


def test_a_track_can_be_a_synth_written_on_the_spot():
    def blips(session):
        t = np.arange(int(session.seconds * SR)) / SR
        x = 0.3 * np.sin(2 * np.pi * 880 * t) * (np.sin(2 * np.pi * 2 * t) > 0.9)
        return np.stack([x, x], axis=1)
    s = Session(bpm=120)
    s.section("a", 2)
    s.track("blips", blips, level=-20)
    r = s.render()
    assert abs(M.f0(r.stems["blips"]) - 880) < 5 and r.mix.shape == (4 * SR, 2)


def test_ducking_lowers_a_track_while_its_key_plays():
    ducked = beat_session().render().stems["bass"]
    free = beat_session()
    free.tracks["bass"].duck = None
    free = free.render().stems["bass"]
    rms = lambda x, a, b: np.sqrt(np.mean(x[int(a * SR): int(b * SR)] ** 2))
    ratio = lambda a, b: rms(ducked, a, b) / rms(free, a, b)
    assert ratio(0.02, 0.08) < 0.75                                 # pushed down right after the kick at 0
    assert ratio(0.44, 0.5) > ratio(0.02, 0.08) + 0.2               # and coming back before the next one


def test_bus_effects_and_unknown_names_are_checked():
    s = beat_session()
    s.bus("drums", fx=[("compress", {"threshold": -18, "ratio": 3})])
    assert np.isfinite(s.render().mix).all()
    with pytest.raises(ValueError, match="nofx"):
        s.bus("drums", fx=[("nofx", {})])
    with pytest.raises(KeyError, match="no_such_preset"):
        Session(bpm=120).track("x", "no_such_preset")
    with pytest.raises(ValueError, match="duck"):
        t = Session(bpm=120)
        t.section("a", 1)
        t.track("a", "kick_house", duck=("ghost", 3)).hits(C.steps("x"), bars=[0])
        t.render()


def test_seconds_fixes_the_length_for_picture():
    s = Session(bpm=100, seconds=7.3)
    s.track("pad", "pad_sub_strings", level=-20).notes([(0, 6, 53, 0.8), (0, 6, 60, 0.8)])
    r = s.render()
    assert len(r.mix) == int(round(7.3 * SR))
    assert np.abs(r.mix[-int(0.01 * SR):]).max() < 0.01           # ends in silence, no cut-off tail


def test_loop_render_folds_the_tail_back_to_the_start():
    def make(loop):
        s = Session(bpm=120, loop=loop)
        s.section("a", 1)
        s.track("snare", "snare_808", level=-16, fx=[("hall", {"mix": 0.4})]).hits([(12, 1.0)], bars=[0])
        return s.render()
    plain, looped = make(False), make(True)
    assert len(looped.mix) == 2 * SR
    head = slice(0, int(0.3 * SR))
    assert np.abs(looped.mix[head]).max() > 5 * max(np.abs(plain.mix[head]).max(), 1e-6)    # reverb tail wraps round


# ------------------------------------------------------------------ report and files
def test_report_measures_the_mix_and_names_problems():
    r = beat_session().render()
    rep = r.report
    assert abs(rep["lufs"] + 14.0) < 0.6 and rep["true_peak_db"] <= -0.9 and rep["seconds"] == 8.0
    assert set(rep["bands"]) == {"sub", "bass", "mid", "presence", "air"} and abs(sum(rep["bands"].values()) - 100) < 1.5
    assert [s["name"] for s in rep["sections"]] == ["a", "b"] and set(rep["stems"]) == {"kick", "hat", "bass", "pad"}
    assert rep["problems"] == []
    s = beat_session()
    s.track("ghost", "pad_sub_strings", level=-20)                 # a track with no notes
    assert any("ghost" in p and "silent" in p for p in s.render().report["problems"])


def test_report_flags_a_spectral_balance_outside_the_target():
    s = beat_session(targets={"bands": {"air": [10, 30]}})
    assert any("air" in p for p in s.render().report["problems"])


def test_render_to_a_folder_writes_everything(tmp_path):
    r = beat_session(name="demo").render(tmp_path)
    for f in ("demo.wav", "demo.mp3", "report.json", "spectrogram.png", "stems/kick.wav", "stems/pad.wav"):
        assert (tmp_path / f).exists(), f
    assert json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))["problems"] == []
    assert (tmp_path / "spectrogram.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert r.paths["mp3"] == tmp_path / "demo.mp3"


# ------------------------------------------------------------------ tuning a sound per track, and volume moves
def test_a_track_can_retune_its_preset_without_touching_the_library():
    def tom(f0):
        s = Session(bpm=120)
        s.section("a", 1)
        s.track("tom", "perc_tom", params={"f0": f0}).hits([(0, 1.0)], bars=[0])
        return s.render().stems["tom"]
    assert M.f0(tom(90.0)[int(0.1 * SR):]) < M.f0(tom(180.0)[int(0.1 * SR):]) * 0.7
    with pytest.raises(ValueError, match="f00"):
        Session(bpm=120).track("tom", "perc_tom", params={"f00": 1})


def test_volume_automation_on_a_track_and_on_the_whole_mix():
    def render(track_points=None, mix_points=None):
        s = Session(bpm=120, glue=False, end_fade=0)
        s.section("a", 2)
        t = s.track("pad", "pad_sub_strings", level=-20).notes([(0, 4, 57, 0.8), (0, 4, 64, 0.8)])
        if track_points:
            t.gain(track_points)
        if mix_points:
            s.gain(mix_points)
        return s.render()
    rms = lambda x, a, b: 20 * np.log10(np.sqrt(np.mean(x[int(a * SR): int(b * SR)] ** 2)))
    flat, ramp = render().stems["pad"], render(track_points=[(0, -12), (2, 0)]).stems["pad"]
    assert rms(ramp, 0.2, 0.6) < rms(flat, 0.2, 0.6) - 8 and abs(rms(ramp, 2.5, 3.5) - rms(flat, 2.5, 3.5)) < 0.5
    a, b = render().mix, render(mix_points=[(0, -9), (3, 0)]).mix
    assert (rms(b, 3.0, 3.8) - rms(b, 0.3, 0.9)) > (rms(a, 3.0, 3.8) - rms(a, 0.3, 0.9)) + 4
