"""The arena: two whole tracks per brief, heard blind, Sagi picks one."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from tymbal.core import SR
from tymbal.listening import arena


def tone(path, f):
    t = np.arange(SR * 2) / SR
    x = 0.2 * np.sin(2 * np.pi * f * t)
    sf.write(path, np.stack([x, x], 1), SR)
    return path


def pairs(tmp_path):
    return [{"id": "techno", "brief": "A 30-second hard techno intro", "a": tone(tmp_path / "agent_industrial.wav", 220),
             "b": tone(tmp_path / "agent_rave.wav", 330)},
            {"id": "folk", "brief": "Calm folk for a cooking video", "a": tone(tmp_path / "secret_one.wav", 440),
             "b": tone(tmp_path / "secret_two.wav", 550)}]


def test_the_page_holds_no_labels(tmp_path):
    page = arena.build(pairs(tmp_path), tmp_path / "out", "Arena 1", seed=3)
    html = page.read_text(encoding="utf-8")
    for leak in ("agent_industrial", "agent_rave", "secret_one", "secret_two", str(tmp_path)):
        assert leak not in html
    assert "techno" in html and "Calm folk for a cooking video" in html
    files = json.loads((tmp_path / "out" / "files.json").read_text())
    assert all("secret" not in k and "agent" not in k for k in files)


def test_the_key_maps_every_pair_back(tmp_path):
    arena.build(pairs(tmp_path), tmp_path / "out", "Arena 1", seed=3)
    key = json.loads((tmp_path / "out" / "key.json").read_text())
    assert set(key) == {"techno", "folk", "_seed"} and key["_seed"] == 3
    assert {Path(key["techno"]["A"]).name, Path(key["techno"]["B"]).name} == {"agent_industrial.wav", "agent_rave.wav"}


def test_order_inside_a_pair_is_shuffled_by_seed(tmp_path):
    seen = set()
    for seed in range(8):
        arena.build(pairs(tmp_path), tmp_path / f"o{seed}", "A", seed=seed)
        seen.add(Path(json.loads((tmp_path / f"o{seed}" / "key.json").read_text())["techno"]["A"]).name)
    assert len(seen) == 2


def test_votes_are_per_pair_and_both_sides_level_matched(tmp_path):
    page = arena.build(pairs(tmp_path), tmp_path / "out", "Arena 1", seed=3)
    html = page.read_text(encoding="utf-8")
    assert "votes" in html and '"techno"' in html and '"folk"' in html
    from tymbal import measure as M
    import subprocess
    def lufs(p):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True).stdout
        return M.lufs(np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(float))
    a, b = lufs(tmp_path / "out" / "audio" / "techno_A.mp3"), lufs(tmp_path / "out" / "audio" / "techno_B.mp3")
    assert abs(a - b) < 0.5


def test_without_a_seed_the_order_is_secret_but_recorded(tmp_path):
    arena.build(pairs(tmp_path), tmp_path / "out", "A")
    key = json.loads((tmp_path / "out" / "key.json").read_text())
    assert isinstance(key["_seed"], int) and key["_seed"] not in (0, 3)
