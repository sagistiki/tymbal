"""Video: read length and cuts, fit a tempo to them, put the music on the picture."""
import shutil
import subprocess

import numpy as np
import pytest
import soundfile as sf

from tymbal import deliver, measure as M, video
from tymbal.core import SR

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    """7.5 s of three flat colours: hard cuts at 2.0 s and 5.0 s. One copy silent, one with a 440 Hz tone."""
    d = tmp_path_factory.mktemp("video")
    parts = []
    for i, (colour, seconds) in enumerate((("red", 2.0), ("blue", 3.0), ("green", 2.5))):
        f = d / f"p{i}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=25:d={seconds}",
                        "-pix_fmt", "yuv420p", str(f)], check=True)
        parts.append(f)
    (d / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    silent = d / "silent.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(d / "list.txt"), "-c", "copy", str(silent)], check=True)
    voiced = d / "voiced.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-f", "lavfi", "-i", "sine=frequency=440:duration=7.5",
                    "-c:v", "copy", "-c:a", "aac", "-shortest", str(voiced)], check=True)
    return {"silent": silent, "voiced": voiced, "dir": d}


def test_probe_reads_length_frame_rate_and_audio(clip):
    a, b = video.probe(clip["silent"]), video.probe(clip["voiced"])
    assert abs(a["seconds"] - 7.5) < 0.06 and a["fps"] == pytest.approx(25.0) and (a["width"], a["height"]) == (320, 180)
    assert a["has_audio"] is False and b["has_audio"] is True and -40 < b["audio_lufs"] < 0


def test_cuts_are_found_within_a_frame(clip):
    found = video.cuts(clip["silent"])
    assert len(found) == 2 and abs(found[0] - 2.0) <= 0.05 and abs(found[1] - 5.0) <= 0.05


def test_fit_tempo_makes_whole_bars_and_puts_cuts_on_beats():
    fit = video.fit_tempo(30.0, [8.0, 16.0, 24.0], bpm_range=(80, 150))
    assert fit["bars"] * 240.0 / fit["bpm"] == pytest.approx(30.0)
    assert fit["bpm"] == pytest.approx(120.0) and fit["error"] < 0.01          # 15 bars of 2 s: every cut on a bar line
    fit = video.fit_tempo(7.5, [2.0, 5.0], bpm_range=(80, 160))
    assert 80 <= fit["bpm"] <= 160 and fit["bars"] * 240.0 / fit["bpm"] == pytest.approx(7.5)
    assert all(abs(h["at"] - h["cut"]) <= 0.13 for h in fit["hits"]) and len(fit["hits"]) == 2


def test_fit_tempo_without_cuts_still_fills_whole_bars():
    fit = video.fit_tempo(12.0, [], bpm_range=(90, 130), prefer=100)
    assert fit["bars"] * 240.0 / fit["bpm"] == pytest.approx(12.0) and fit["bpm"] == pytest.approx(100.0)


def test_music_goes_onto_the_picture(clip):
    t = np.arange(int(7.5 * SR)) / SR
    wav = clip["dir"] / "music.wav"
    sf.write(wav, np.stack([0.2 * np.sin(2 * np.pi * 220 * t)] * 2, axis=1), SR)
    out = video.mux(clip["silent"], wav, clip["dir"] / "out_silent.mp4")
    info = video.probe(out)
    assert info["has_audio"] and abs(info["seconds"] - 7.5) < 0.1
    out2 = video.mux(clip["voiced"], wav, clip["dir"] / "out_voiced.mp4", keep_original=True, duck_db=8.0)
    info2 = video.probe(out2)
    assert info2["has_audio"] and abs(info2["seconds"] - 7.5) < 0.1
    mixed = video.audio(out2)
    assert M.band_db(mixed, 400, 480) > -12 and M.band_db(mixed, 200, 240) > -30      # the original tone and the music are both there


def test_slideshow_builds_a_video_of_the_right_length(clip):
    imgs = []
    for i, colour in enumerate(("red", "blue")):
        f = clip["dir"] / f"s{i}.png"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={colour}:s=320x180", "-frames:v", "1", str(f)], check=True)
        imgs.append(f)
    out = video.slideshow(imgs, [1.5, 2.0], clip["dir"] / "slides.mp4")
    assert abs(video.probe(out)["seconds"] - 3.5) < 0.1
    assert video.sections_from_slides([1.5, 2.0], bpm=120) == [("slide 1", 0.0, 1.5), ("slide 2", 1.5, 3.5)]


def test_player_page_is_one_self_contained_file(tmp_path):
    wav = tmp_path / "a.wav"
    sf.write(wav, np.zeros((SR, 2)) + 0.01, SR)
    page = deliver.player_page(wav, "Test track", tmp_path / "player.html", subtitle="0:01 · 120 BPM")
    html = page.read_text(encoding="utf-8")
    assert "data:audio/" in html and "Test track" in html and "120 BPM" in html and "<audio" in html
    assert "http://" not in html and html.count("https://") == 0          # nothing loaded from the network
