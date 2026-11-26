"""Genre packs: kit, groove, palette, mix targets and writing rules, plus one example session each."""
import runpy
from pathlib import Path

import numpy as np
import pytest

from tymbal import fx, genres, presets
from tymbal.core import SR
from tymbal.session import Session

ROOT = Path(__file__).parents[1]
NAMES = ["boom_bap", "trap", "lofi", "techno", "house", "cinematic", "background", "synthwave"]


def test_all_eight_packs_exist():
    assert sorted(genres.names()) == sorted(NAMES)


@pytest.mark.parametrize("name", NAMES)
def test_pack_is_complete_and_points_at_real_sounds(name):
    p = genres.get(name)
    lo, typical, hi = p.bpm
    assert lo <= typical <= hi and 0.5 <= p.swing <= 0.7 and p.title
    for part in list(p.kit.values()) + list(p.palette.values()):
        for pid in ([part["preset"]] if "preset" in part else part["presets"]):
            presets.get(pid)
        assert -40 <= part["level"] <= -8 and all(step[0] in fx.FX for step in part.get("fx", []))
    assert {"rhythm", "harmony", "melody", "sound", "mix", "avoid"} <= set(p.rules) and all(len(v) >= 2 for v in p.rules.values())
    assert sum(b for _, b in p.arrangement) >= 4 and -24 <= p.master["target_lufs"] <= -8
    assert set(p.targets["bands"]) <= {"sub", "bass", "mid", "presence", "air"}


def test_pack_sets_up_a_session_and_its_drums():
    p = genres.get("boom_bap")
    s = p.session(bars=2, seed=5)
    assert isinstance(s, Session) and s.bpm == p.bpm[1] and s.swing == p.swing and s.seconds == pytest.approx(2 * s.bar)
    p.drums(s, {"kick": ["x......x..x.....", "x.....x...x....."], "snare": ["....x.......x..."]}, bars=range(2))
    assert {"kick", "snare"} <= set(s.tracks) and s.tracks["kick"].bus == "drums"
    assert len(s.tracks["kick"]._hits) == 6 and s.tracks["kick"].level == p.kit["kick"]["level"]
    t = p.part(s, "bass")
    assert t.source == p.palette["bass"]["presets"][0] and t.level == p.palette["bass"]["level"]
    assert p.part(s, "keys", preset=p.palette["keys"]["presets"][-1]).source == p.palette["keys"]["presets"][-1]
    with pytest.raises(KeyError, match="cowbell"):
        p.drums(s, {"cowbell": ["x..."]}, bars=[0])


def test_unknown_pack_lists_the_known_ones():
    with pytest.raises(KeyError, match="boom_bap"):
        genres.get("polka")


@pytest.mark.parametrize("name", NAMES)
def test_example_session_renders_clean(name):
    s = runpy.run_path(str(ROOT / "skills" / "tymbal" / "examples" / f"{name}.py"))["session"]
    r = s.render()
    assert r.report["problems"] == [], r.report["problems"]
    assert len(r.mix) == int(round(s.seconds * SR)) and 8.0 <= s.seconds <= 45.0
    assert r.report.get("limiter_reduction_db", 0) <= 6.0
    assert np.array_equal(r.mix, runpy.run_path(str(ROOT / "skills" / "tymbal" / "examples" / f"{name}.py"))["session"].render().mix)
