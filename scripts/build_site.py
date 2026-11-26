"""Build the landing page's data: audio, waveform peaks, the before/after pairs and the numbers.

    python scripts/build_site.py            # after rendering the examples into out/examples/<name>/

Reads docs/before-after/<case>/case.json and out/examples/<name>/, writes site/audio/, site/assets/ and site/tracks.json.
"""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

from tymbal import drums, fx, genres, measure, presets, synths

ROOT = Path(__file__).resolve().parent.parent
SITE, CASES, EXAMPLES = ROOT / "site", ROOT / "docs" / "before-after", ROOT / "out" / "examples"
ORDER = ["cinematic", "boom_bap", "trap", "techno", "house", "lofi", "synthwave", "background"]
BARS = 110


def decode(path, sr=48000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(float)


def peaks(x, bars=BARS):
    mono = np.abs(x).max(axis=1)
    edges = np.linspace(0, len(mono), bars + 1).astype(int)
    p = np.array([mono[a:b].max() if b > a else 0.0 for a, b in zip(edges[:-1], edges[1:])])
    return [round(float(v), 3) for v in p / max(p.max(), 1e-9)]


def clock(seconds):
    return f"{int(seconds // 60)}:{int(round(seconds % 60)):02d}"


def code_lines(path):
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.strip().startswith("#"))


def main():
    audio = SITE / "audio"
    shutil.rmtree(audio, ignore_errors=True)
    (audio / "compare").mkdir(parents=True)
    (SITE / "assets").mkdir(exist_ok=True)

    compare = []
    for case in sorted((json.loads(f.read_text()) | {"dir": f.parent} for f in CASES.glob("*/case.json")), key=lambda c: c["order"]):
        pair = {"title": case["title"], "prompt": case["prompt"]}
        for side in ("without", "with"):
            src = case["dir"] / side / case[side]["audio"]
            name = f"{case['dir'].name}-{side}.mp3"
            shutil.copyfile(src, audio / "compare" / name)                  # exactly as the agent delivered it
            x = decode(src)
            lines = code_lines(case["dir"] / side / case[side]["script"])
            pair[side] = {"src": f"audio/compare/{name}", "peaks": peaks(x),
                          "meta": f"{clock(len(x) / 48000)} · {measure.lufs(x):.1f} LUFS · {lines} lines of code",
                          "code": f"docs/before-after/{case['dir'].name}/{side}/{case[side]['script']}"}
        compare.append(pair)

    tracks = []
    for name in ORDER:
        folder, pack = EXAMPLES / name, genres.get(name)
        rep = json.loads((folder / "report.json").read_text())
        assert rep["problems"] == [], (name, rep["problems"])
        shutil.copyfile(folder / f"{name}.mp3", audio / f"{name}.mp3")
        bpm = rep.get("bpm", pack.bpm[1])
        tracks.append({"title": pack.title, "src": f"audio/{name}.mp3", "peaks": peaks(decode(folder / f"{name}.mp3")),
                       "meta": f"{clock(rep['seconds'])} · {bpm:g} BPM · {rep['lufs']:.1f} LUFS · {name}.py"})

    shutil.copyfile(ROOT / "docs" / "brand" / "app-icon.svg", SITE / "assets" / "app-icon.svg")
    shutil.copyfile(EXAMPLES / "boom_bap" / "spectrogram.png", SITE / "assets" / "spectrogram.png")

    approved = len(presets.find(status="approved"))
    numbers = [[str(len(synths.ENGINES)), "synth engines"], [str(len(drums.HITS)), "drum and percussion voices"],
               [str(len(fx.FX)), "effects"], [str(approved), "sounds approved by ear"], [str(len(genres.names())), "styles"],
               ["0", "samples", True]]
    (SITE / "tracks.json").write_text(json.dumps({"compare": compare, "tracks": tracks, "numbers": numbers}, separators=(",", ":")), encoding="utf-8")
    size = sum(f.stat().st_size for f in SITE.rglob("*") if f.is_file()) / 1e6
    print(f"{len(compare)} pairs, {len(tracks)} tracks, numbers {[n[0] for n in numbers]}, site is {size:.1f} MB")


if __name__ == "__main__":
    main()
