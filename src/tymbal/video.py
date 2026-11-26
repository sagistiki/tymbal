"""Music to picture: read a video's length and cuts, fit a tempo to them, put the music on it. Uses ffmpeg."""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from . import measure
from .core import SR


def _tool(name):
    if shutil.which(name) is None:
        raise RuntimeError(f"{name} is required for video work and was not found on PATH")
    return name


def _run(args):
    return subprocess.run(args, capture_output=True, text=True, check=True)


def audio(path):
    """The video's soundtrack as a stereo array at 48 kHz."""
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "a.wav"
        _run([_tool("ffmpeg"), "-y", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "2", "-ar", str(SR), str(wav)])
        x, _ = sf.read(wav, always_2d=True)
    return x


def probe(path):
    """Length, frame rate, size, and whether there is a soundtrack (with its loudness)."""
    out = _run([_tool("ffprobe"), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)]).stdout
    info = json.loads(out)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    num, den = (v["r_frame_rate"].split("/") + ["1"])[:2] if v else ("0", "1")
    res = {"seconds": float(info["format"]["duration"]), "fps": float(num) / float(den or 1) if v else None,
           "width": int(v["width"]) if v else None, "height": int(v["height"]) if v else None,
           "has_audio": has_audio, "audio_lufs": None}
    if has_audio:
        res["audio_lufs"] = round(measure.lufs(audio(path)), 1)
    return res


def cuts(path, threshold=0.3):
    """Times in seconds of the scene changes. threshold: 0..1, lower finds softer cuts."""
    p = subprocess.run([_tool("ffmpeg"), "-hide_banner", "-i", str(path), "-vf", f"select='gt(scene,{threshold})',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    return [round(float(m), 3) for m in re.findall(r"pts_time:([0-9.]+)", p.stderr)]


def fit_tempo(seconds, cut_times=(), bpm_range=(80, 160), prefer=None, beats_per_bar=4):
    """Pick a tempo at which the piece is a whole number of bars and the cuts fall as close to beats as possible.

    Returns bpm, bars, error (mean distance in seconds from a cut to the nearest beat) and, for every cut,
    the nearest sixteenth step: a place to put a hit."""
    lo, hi = bpm_range
    prefer = prefer if prefer is not None else (lo + hi) / 2.0
    best = None
    n = 1
    while True:
        bpm = n * beats_per_bar * 60.0 / seconds
        if bpm > hi:
            break
        if bpm >= lo:
            beat = 60.0 / bpm
            bar = beat * beats_per_bar
            on_beat = [abs(c - round(c / beat) * beat) for c in cut_times]
            on_bar = [abs(c - round(c / bar) * bar) for c in cut_times]
            err = float(np.mean(on_beat)) if cut_times else 0.0
            score = (err + 0.25 * (float(np.mean(on_bar)) if cut_times else 0.0), abs(bpm - prefer))
            if best is None or score < best[0]:
                best = (score, bpm, n, err)
        n += 1
    if best is None:
        raise ValueError(f"no whole number of bars fits {seconds} s between {lo} and {hi} BPM; widen bpm_range")
    _, bpm, bars, err = best
    step = 60.0 / bpm / 4.0
    hits = []
    for c in cut_times:
        k = int(round(c / step))
        hits.append({"cut": c, "at": round(k * step, 4), "bar": k // (4 * beats_per_bar), "step": k % (4 * beats_per_bar)})
    return {"bpm": bpm, "bars": bars, "error": round(err, 4), "hits": hits}


def mux(video, music, out, keep_original=False, duck_db=8.0, music_db=0.0):
    """Put a music file on a video. keep_original mixes it under the video's own sound, ducking the music
    by about duck_db whenever the original is audible (speech stays on top)."""
    out = Path(out)
    base = [_tool("ffmpeg"), "-y", "-loglevel", "error", "-i", str(video), "-i", str(music)]
    if keep_original and probe(video)["has_audio"]:
        ratio = max(1.5, duck_db / 2.0)
        graph = (f"[1:a]volume={music_db}dB[m];[0:a]asplit=2[o1][o2];"
                 f"[m][o1]sidechaincompress=threshold=0.03:ratio={ratio}:attack=20:release=400[d];"
                 f"[o2][d]amix=inputs=2:normalize=0[a]")
        args = base + ["-filter_complex", graph, "-map", "0:v", "-map", "[a]"]
    else:
        args = base + ["-filter_complex", f"[1:a]volume={music_db}dB[a]", "-map", "0:v", "-map", "[a]"]
    _run(args + ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)])
    return out


def slideshow(images, durations, out, fps=25):
    """A video from still images, each shown for its duration in seconds."""
    if len(images) != len(durations):
        raise ValueError("slideshow needs one duration per image")
    out = Path(out)
    size = _run([_tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                 "-of", "csv=p=0", str(images[0])]).stdout.strip().split(",")
    w, h = (int(size[0]) // 2 * 2, int(size[1]) // 2 * 2)          # every slide is fitted into the first one's frame
    args, graph = [], ""
    for i, (image, seconds) in enumerate(zip(images, durations)):
        args += ["-loop", "1", "-t", str(float(seconds)), "-i", str(image)]
        graph += (f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,"
                  f"setsar=1,fps={fps},format=yuv420p[v{i}];")
    graph += "".join(f"[v{i}]" for i in range(len(images))) + f"concat=n={len(images)}:v=1:a=0[v]"
    _run([_tool("ffmpeg"), "-y", "-loglevel", "error", *args, "-filter_complex", graph, "-map", "[v]",
          "-t", str(sum(map(float, durations))), str(out)])
    return out


def sections_from_slides(durations, bpm=None):
    """(name, start, end) per slide: use them as the piece's sections so the music changes with the slides."""
    out, t = [], 0.0
    for i, d in enumerate(durations):
        out.append((f"slide {i + 1}", round(t, 3), round(t + float(d), 3)))
        t += float(d)
    return out
