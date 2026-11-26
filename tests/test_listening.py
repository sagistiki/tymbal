import json, shutil, numpy as np, pytest
from tymbal.core import SR
from tymbal import listening, measure as M
import soundfile as sf

def tone(f, a): 
    t = np.arange(SR) / SR
    return np.stack([a * np.sin(2 * np.pi * f * t)] * 2, axis=1)

SECTIONS = [{"id": "s", "title": "בדיקה", "note": "", "target_lufs": -18.0}]

def test_build_writes_page_audio_and_manifest(tmp_path):
    clips = [{"id": "a", "section": "s", "title": "A", "engine": "e", "desc": "d", "audio": tone(220, 0.5)},
             {"id": "b", "section": "s", "title": "B", "engine": "e", "desc": "d", "audio": tone(440, 0.05),
              "alt": tone(440, 0.3), "labels": ["גרסה 2", "גרסה 1"], "prev_note": "יותר חד"}]
    page = listening.build(clips, tmp_path, "סבב בדיקה", SECTIONS)
    man = json.loads((tmp_path / "manifest.json").read_text())
    assert page.name == "listening-room.html" and [c["id"] for c in man] == ["a", "b"]
    assert (tmp_path / "audio" / "a.mp3").stat().st_size > 2000 and (tmp_path / "audio" / "b_alt.mp3").exists()
    assert man[1]["labels"] == ["גרסה 2", "גרסה 1"] and man[1]["prev_note"] == "יותר חד"
    html = page.read_text()
    assert "<title>" in html and "__MANIFEST__" not in html and "יותר חד" in html

def test_clips_are_level_matched(tmp_path):
    clips = [{"id": i, "section": "s", "title": i, "engine": "", "desc": "", "audio": tone(300, a)}
             for i, a in (("quiet", 0.01), ("loud", 0.9))]
    listening.build(clips, tmp_path, "t", SECTIONS, keep_wav=True)
    loud = [M.lufs(sf.read(tmp_path / "wav" / f"{i}.wav")[0]) for i in ("quiet", "loud")]
    assert abs(loud[0] - loud[1]) < 0.5 and abs(loud[0] + 18.0) < 0.5

def test_missing_ffmpeg_gives_a_clear_error(tmp_path, monkeypatch):       # Review Focus 4
    monkeypatch.setattr(shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match="ffmpeg is required"):
        listening.build([{"id": "a", "section": "s", "title": "A", "engine": "", "desc": "", "audio": tone(220, 0.5)}],
                        tmp_path, "t", SECTIONS)
