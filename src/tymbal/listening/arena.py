"""The arena: two whole tracks for the same brief, heard blind and at the same loudness; the listener picks one.

    page = arena.build([{"id": "techno", "brief": "...", "a": "x.mp3", "b": "y.mp3"}, ...], "out/arena-01", "Arena 1")

The page shows only "A" and "B". Which file is which is written to key.json beside the page; it is never
published. Votes land in the page's database, collection "votes", one document per pair.
"""
import json
import random
import secrets
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from ..core import SR, to_stereo
from ..measure import level
from .build import _json, _peaks, encode_mp3

TEMPLATE = Path(__file__).with_name("arena.html")


def _read(path):
    path = Path(path)
    if path.suffix.lower() == ".wav":
        x, sr = sf.read(path, always_2d=True)
        if sr == SR:
            return x
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(float)


def build(pairs, out_dir, title, seed=None, target_lufs=-16.0, intro=""):
    out = Path(out_dir)
    (out / "audio").mkdir(parents=True, exist_ok=True)
    if seed is None:                       # the order must not be guessable from the code: a secret seed, kept in key.json
        seed = secrets.randbits(64)
    rng = random.Random(seed)
    ids = [str(pair["id"]) for pair in pairs]
    for i in ids:
        if not i or "/" in i or "\\" in i or i.startswith("_") or ids.count(i) > 1:
            raise ValueError(f"arena: pair id '{i}' must be unique, non-empty, without '/' and not start with '_'")
    manifest, key, files = [], {}, {}
    for pair in pairs:
        sides = [("a", pair["a"]), ("b", pair["b"])]
        rng.shuffle(sides)
        entry = {"id": pair["id"], "brief": pair["brief"], "sides": []}
        key[pair["id"]] = {}
        for label, (_, src) in zip(("A", "B"), sides):
            x = level(to_stereo(_read(src)), target_lufs)
            wav = out / f"_{pair['id']}_{label}.wav"
            sf.write(wav, x, SR, subtype="PCM_24")
            name = f"audio/{pair['id']}_{label}.mp3"
            encode_mp3(wav, out / name)
            wav.unlink()
            files[name] = name
            key[pair["id"]][label] = str(src)          # the full path: two candidates may share a file name
            entry["sides"].append({"label": label, "src": name, "dur": round(len(x) / SR, 1), "peaks": _peaks(x, 90)})
        manifest.append(entry)
    html = TEMPLATE.read_text(encoding="utf-8")
    html = html.replace("__TITLE__", title).replace("__INTRO__", intro).replace("__PAIRS__", _json(manifest))
    page = out / "arena.html"
    page.write_text(html, encoding="utf-8")
    (out / "files.json").write_text(json.dumps(files))
    (out / "key.json").write_text(json.dumps({**key, "_seed": seed}, ensure_ascii=False, indent=1))
    return page
