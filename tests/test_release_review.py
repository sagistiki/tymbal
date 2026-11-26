"""Findings of the review before the first public release, each pinned by a test."""
import subprocess
import sys

import numpy as np
import pytest

from tymbal import compose as C
from tymbal import genres, measure as M, video
from tymbal.core import SR
from tymbal.session import Session


def tone(freq):
    def source(session):
        t = np.arange(int(session.seconds * SR)) / SR
        x = 0.2 * np.sin(2 * np.pi * freq * t)
        return np.stack([x, x], axis=1)
    return source


def test_two_sounds_from_one_function_factory_are_not_confused(tmp_path):
    def make():
        s = Session(bpm=120, cache_dir=tmp_path)
        s.section("a", 1)
        s.track("low", tone(110.0), level=-20)
        s.track("high", tone(1760.0), level=-20)
        return s
    r = make().render()
    assert abs(M.f0(r.stems["low"]) - 110) < 3 and abs(M.f0(r.stems["high"]) - 1760) < 20
    again = make()
    again.render()
    assert sorted(again.rendered) == ["high", "low"]          # a function's output cannot be known from its text: never cached


def test_a_hit_before_the_start_lands_on_the_start():
    s = Session(bpm=120)
    s.section("a", 1)
    tr = s.track("kick", "kick_house", level=-15)
    tr.hits([(0, 1.0)], bars=[0], late=-0.01)
    tr.hit_at(-2.0, 0.5)
    assert [t for t, _ in tr._hits] == [0.0, 0.0]
    stem = s.render().stems["kick"]
    assert np.abs(stem[: int(0.05 * SR)]).max() > 0.01


def test_an_effect_argument_that_does_not_exist_is_refused_with_the_real_names():
    s = Session(bpm=120)
    with pytest.raises(ValueError, match=r"peak.*freq.*f0"):
        s.track("pad", "pad_sub_strings", fx=[("peak", {"freq": 3000, "gain": 4})])
    with pytest.raises(ValueError, match="threshhold"):
        s.bus("drums", fx=[("compress", {"threshhold": -18})])
    s.track("ok", "pad_sub_strings", fx=[("peak", {"f0": 3000, "gain_db": 4, "q": 1})], duck=None)


def test_a_role_played_as_a_line_accepts_a_sound_that_cannot_glide():
    pack = genres.get("boom_bap")
    s = pack.session(bars=1)
    pack.drums(s, {"kick": ["x..............."]}, bars=[0])
    bass = pack.part(s, "bass", preset="bass_ks_muted_v2")
    bass.at(0, [(0, 4, "F1", 1.0)])
    assert bass.line is False and np.isfinite(s.render().mix).all()


def test_drum_patterns_may_be_one_string():
    pack = genres.get("boom_bap")
    s = pack.session(bars=2)
    pack.drums(s, {"kick": "x......x..x....."}, bars=range(2))
    assert len(s.tracks["kick"]._hits) == 6


def test_slideshow_keeps_its_length_with_images_of_different_sizes_and_odd_names(tmp_path):
    a, b, c = tmp_path / "one.png", tmp_path / "it's two.png", tmp_path / "three.png"
    for path, size, colour in ((a, "640x480", "red"), (b, "800x600", "green"), (c, "320x400", "blue")):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={colour}:s={size}", "-frames:v", "1", str(path)], check=True)
    out = video.slideshow([a, b, c], [2, 3, 2], tmp_path / "deck.mp4")
    info = video.probe(out)
    assert abs(info["seconds"] - 7.0) < 0.15 and (info["width"], info["height"]) == (640, 480)


def test_the_cache_is_compact_and_survives_a_damaged_file(tmp_path):
    def make():
        s = Session(bpm=120, cache_dir=tmp_path)
        s.section("a", 1)
        s.track("kick", "kick_house", level=-15).hits(C.steps("x...x...x...x..."), bars=[0])
        return s
    first = make().render().mix
    files = list(tmp_path.glob("*.npy"))
    assert len(files) == 1 and files[0].stat().st_size < (2 + 6) * SR * 2 * 4 * 1.1          # float32, not float64
    assert np.array_equal(make().render().mix, first)                                       # cached and fresh agree exactly
    files[0].write_bytes(files[0].read_bytes()[:1000])
    again = make()
    assert np.array_equal(again.render().mix, first) and again.rendered == ["kick"]


def run(*args, cwd=None):
    return subprocess.run([sys.executable, "-m", "tymbal", *args], capture_output=True, text=True, cwd=cwd)


SCRIPT = '''
from helper import PATTERN
from tymbal.session import Session
from tymbal.compose import steps
session = s = Session(bpm=120, name="tiny", target_lufs=-16)
s.section("a", 1)
s.track("kick", "kick_house", level=-15).hits(steps(PATTERN), bars=[0])
'''


def test_render_writes_beside_the_working_folder_and_finds_sibling_modules(tmp_path):
    proj, work = tmp_path / "proj", tmp_path / "work"
    proj.mkdir(), work.mkdir()
    (proj / "helper.py").write_text('PATTERN = "x...x...x...x..."\n')
    (proj / "tiny.py").write_text(SCRIPT)
    out = run("render", str(proj / "tiny.py"), cwd=work)
    assert out.returncode in (0, 2), out.stderr
    assert (work / "out" / "tiny" / "tiny.mp3").exists() and not (proj / "tiny").exists()


def test_a_missing_video_is_reported_in_words(tmp_path):
    out = run("video", str(tmp_path / "missing.mp4"))
    assert out.returncode == 1 and "missing.mp4" in out.stdout and "Traceback" not in out.stderr
