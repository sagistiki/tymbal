"""Build a listening-room page: level-matched clips, an A/B switch, good / so-so / no marks and notes."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from ..core import SR, to_stereo
from ..measure import level, lufs, true_peak_db

TEMPLATE = Path(__file__).with_name("template.html")


def encode_mp3(wav_path, mp3_path, bitrate="192k"):
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg is required to encode mp3 and was not found on PATH")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", bitrate,
                    str(mp3_path)], check=True)


def _peaks(x, n=120):
    a = np.max(np.abs(x), axis=1)
    k = int(np.ceil(len(a) / n))
    p = np.pad(a, (0, k * n - len(a))).reshape(n, k).max(axis=1)
    return [round(float(v), 3) for v in p / (p.max() + 1e-9)]


def _json(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def build(clips, out_dir, title, sections, keep_wav=False):
    """Write listening-room.html, audio/*.mp3, manifest.json and files.json into out_dir. Returns the page path.

    clips: dicts with id, section, title, engine, desc, audio; optionally alt (second version for the A/B
    switch), labels (names of the two versions) and prev_note. sections: dicts with id, title, note and
    optionally target_lufs (default -18); every clip of a section is matched to that loudness.
    """
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg is required to encode mp3 and was not found on PATH")
    out = Path(out_dir)
    (out / "audio").mkdir(parents=True, exist_ok=True)
    wav_dir = out / "wav" if keep_wav else Path(tempfile.mkdtemp(prefix="tymbal-listening-"))
    wav_dir.mkdir(parents=True, exist_ok=True)
    targets = {s["id"]: float(s.get("target_lufs", -18.0)) for s in sections}
    order = {s["id"]: i for i, s in enumerate(sections)}
    manifest, files = [], {}
    for c in sorted(clips, key=lambda c: order[c["section"]]):
        target = c.get("target_lufs", targets[c["section"]])
        x = level(to_stereo(c["audio"]), target)
        entry = {k: c[k] for k in ("id", "section", "title", "engine", "desc")}
        versions = [("", x)]
        if c.get("alt") is not None:
            a = to_stereo(c["alt"])
            a = np.vstack([a, np.zeros((max(0, len(x) - len(a)), 2))])
            versions.append(("_alt", level(a, target)))
            entry["alt"] = True
            entry["labels"] = list(c.get("labels", ("רטוב", "יבש")))
        if c.get("prev_note"):
            entry["prev_note"] = c["prev_note"]
        elif "prev_note" in c:
            entry["prev_note"] = ""
        for suffix, y in versions:
            wav = wav_dir / f"{c['id']}{suffix}.wav"
            sf.write(wav, y, SR, subtype="PCM_24")
            encode_mp3(wav, out / "audio" / f"{c['id']}{suffix}.mp3")
            files[f"audio/{c['id']}{suffix}.mp3"] = f"audio/{c['id']}{suffix}.mp3"
        entry.update(dur=round(len(x) / SR, 2), lufs=round(lufs(x), 1), peak=round(true_peak_db(x), 1), peaks=_peaks(x))
        manifest.append(entry)
    if not keep_wav:
        shutil.rmtree(wav_dir, ignore_errors=True)
    html = TEMPLATE.read_text(encoding="utf-8")
    html = html.replace("__TITLE__", title).replace("__MANIFEST__", _json(manifest))
    html = html.replace("__SECTIONS__", _json([{"id": s["id"], "title": s["title"], "note": s.get("note", "")} for s in sections]))
    page = out / "listening-room.html"
    page.write_text(html, encoding="utf-8")
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    (out / "files.json").write_text(json.dumps(files))
    return page
