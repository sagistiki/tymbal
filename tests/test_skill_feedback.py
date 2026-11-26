"""Gaps two agents hit when they produced music from the skill pages alone."""
import json
import subprocess
import sys

import pytest

from tymbal import genres
from tymbal.session import Session


def run(*args):
    return subprocess.run([sys.executable, "-m", "tymbal", *args], capture_output=True, text=True)


def test_presets_genre_lists_the_sounds_of_that_pack():
    rows = json.loads(run("presets", "--genre", "trap", "--role", "bass", "--json").stdout)
    assert "bass_808" in [r["id"] for r in rows]
    cine = [r["id"] for r in json.loads(run("presets", "--genre", "cinematic", "--json").stdout)]
    assert "cine_impact" in cine and "kick_house" not in cine
    assert "no genre pack" in (run("presets", "--genre", "polka").stdout + run("presets", "--genre", "polka").stderr)


def test_a_hit_can_be_placed_in_seconds_and_a_track_cleared():
    s = Session(bpm=100, seconds=10.0)
    tr = s.track("riser", "cine_riser", params={"length": 2.0})
    tr.hits([(0, 1.0)], bars=[0])
    tr.clear().hit_at(6.0, 0.9)
    assert tr._hits == [(6.0, 0.9)]


def test_effect_times_can_be_written_as_note_values():
    s = Session(bpm=100)
    tr = s.track("pad", "pad_sub_strings", fx=[("delay", {"time_l": "1/8d", "time_r": "1/4", "feedback": 0.3})])
    assert tr.fx[0][1]["time_l"] == pytest.approx(0.45) and tr.fx[0][1]["time_r"] == pytest.approx(0.6)
    s.bus("music", fx=[("delay", {"time_l": "1/8t"})])
    assert s._buses["music"][0][1]["time_l"] == pytest.approx(0.2)
    with pytest.raises(ValueError, match="1/8x"):
        s.track("b", "pad_sub_strings", fx=[("delay", {"time_l": "1/8x"})])


def test_pack_delays_follow_the_session_tempo():
    pack = genres.get("cinematic")
    slow, fast = pack.session(bars=2, bpm=100), pack.session(bars=2, bpm=120)
    time = lambda s: next(a["time_l"] for n, a in pack.part(s, "pulse").fx if n == "delay")
    assert time(slow) == pytest.approx(0.45) and time(fast) == pytest.approx(0.375)


def test_a_kit_level_can_be_changed_for_one_track():
    pack = genres.get("boom_bap")
    s = pack.session(bars=1)
    pack.drums(s, {"kick": ["x..."], "snare": ["....x..."]}, bars=[0], levels={"kick": -19.5})
    assert s.tracks["kick"].level == -19.5 and s.tracks["snare"].level == pack.kit["snare"]["level"]
    with pytest.raises(KeyError, match="cowbell"):
        pack.drums(s, {"kick": ["x"]}, bars=[0], levels={"cowbell": -20})


def test_a_pack_session_takes_the_session_settings_a_brief_changes():
    s = genres.get("lofi").session(bars=2, target_lufs=-18.0, end_fade=1.2)
    assert s.target_lufs == -18.0 and s.end_fade == 1.2
    with pytest.raises(TypeError):
        genres.get("lofi").session(bars=2, loudness=-18)


def test_a_kit_drum_can_use_another_sound_for_one_piece():
    pack = genres.get("lofi")
    s = pack.session(bars=1)
    pack.drums(s, {"kick": ["x......."]}, bars=[0], presets={"kick": "kick_soft_acoustic_v2"})
    assert s.tracks["kick"].source == "kick_soft_acoustic_v2" and s.tracks["kick"].level == pack.kit["kick"]["level"]
    with pytest.raises(KeyError, match="gong"):
        pack.drums(s, {"kick": ["x"]}, bars=[0], presets={"gong": "kick_house"})


def test_the_printed_energy_line_shows_small_shares():
    from tymbal.__main__ import _share
    assert _share(0.24) == "0.2%" and _share(0.96) == "1.0%" and _share(26.4) == "26%"


def test_a_role_can_get_one_more_effect_without_losing_the_pack_chain():
    pack = genres.get("techno")
    s = pack.session(bars=1)
    stab = pack.part(s, "stab", extra_fx=[("peak", {"f0": 3000, "gain_db": 4.0, "q": 1.0})])
    assert [n for n, _ in stab.fx] == [c[0] for c in pack.palette["stab"]["fx"]] + ["peak"]


def test_rendering_from_the_command_line_rebuilds_only_changed_tracks(tmp_path):
    script = tmp_path / "beat.py"
    body = '''
from tymbal.session import Session
from tymbal.compose import steps
session = s = Session(bpm=120, name="beat", target_lufs=-16)
s.section("a", 1)
s.track("kick", "kick_house", level=-15).hits(steps("x...x...x...x..."), bars=[0])
s.track("hat", "hat_trap", level=-24).hits(steps("{HAT}"), bars=[0])
'''
    script.write_text(body.replace("{HAT}", "..x...x...x...x."))
    first = run("render", str(script), "--out", str(tmp_path / "out")).stdout
    assert "rendered: hat, kick" in first
    script.write_text(body.replace("{HAT}", "..x...x...x..xx."))
    assert "rendered: hat (1 unchanged)" in run("render", str(script), "--out", str(tmp_path / "out")).stdout


def test_a_band_problem_is_printed_fine_enough_to_compare_with_its_target():
    import numpy as np
    from tymbal import measure as M
    from tymbal.core import SR
    t = np.arange(SR * 2) / SR
    x = np.stack([0.3 * np.sin(2 * np.pi * 100 * t) + 0.0015 * np.sin(2 * np.pi * 3000 * t)] * 2, axis=1)
    probs = M.report(x, {}, [], targets={"bands": {"presence": [0.8, 10]}})["problems"]
    assert any("presence holds 0.0% of the energy" in p for p in probs), probs
