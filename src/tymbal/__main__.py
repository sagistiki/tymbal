"""Command line: python -m tymbal presets | render | video | player."""
import argparse
import json
import runpy
import sys
from pathlib import Path


def _presets(a):
    from . import genres, presets
    used = None
    if a.genre:
        try:
            used = set(genres.get(a.genre).sounds())
        except KeyError as e:
            print(e.args[0])
            return 1
    rows = [p for p in presets.find(kind=a.kind, role=a.role, status=None if a.status == "all" else a.status)
            if used is None or p.id in used or a.genre in p.genres]
    if a.json:
        print(json.dumps([{"id": p.id, "title": p.title, "kind": p.kind, "role": p.role, "character": p.character,
                           "genres": list(p.genres), "status": p.status, "macros": list(p.macros)} for p in rows],
                         ensure_ascii=False, indent=1))
        return 0
    for p in sorted(rows, key=lambda p: (p.role, p.id)):
        tags = (f"  [{', '.join(p.genres)}]" if p.genres else "") + (f"  macros: {', '.join(p.macros)}" if p.macros else "")
        print(f"{p.role:6s} {p.id:26s} {p.title}{tags}\n       {p.character}")
    print(f"\n{len(rows)} presets ({a.status})")
    return 0


def _share(percent):
    """A share of the energy: one decimal under 1 percent, where targets are that fine."""
    return f"{percent:.1f}%" if percent < 1.0 else f"{percent:.0f}%"


def _render(a):
    from .session import Session
    sys.path.insert(0, str(Path(a.script).resolve().parent))      # a session file may import modules that sit beside it
    ns = runpy.run_path(a.script)
    session = ns.get("session") or (ns["build"]() if "build" in ns else None)
    if not isinstance(session, Session):
        print(f"{a.script}: define a variable `session` (a tymbal Session) or a function build() that returns one")
        return 1
    out = Path(a.out) if a.out else Path("out") / session.name
    if session.cache_dir is None:                      # so the next run rebuilds only the tracks that changed
        session.cache_dir = out / ".cache"
    r = session.render(out)
    rep = r.report
    kept = len(session.tracks) - len(session.rendered)
    print(f"rendered: {', '.join(sorted(session.rendered)) or 'nothing'}" + (f" ({kept} unchanged)" if kept else ""))
    b = rep["bands"]
    print(f"{session.name}: {rep['seconds']:.1f} s, {rep['lufs']:.1f} LUFS, true peak {rep['true_peak_db']:.1f} dBTP, "
          f"limiter -{rep.get('limiter_reduction_db', 0):.1f} dB")
    print("energy: " + "  ".join(f"{k} {_share(b[k])}" for k in ("sub", "bass", "mid", "presence", "air")))
    for s in rep["sections"]:
        print(f"  {s['name']:12s} {s['start']:6.1f}-{s['end']:6.1f} s  {s['lufs']} LUFS")
    for key in ("mp3", "wav", "spectrogram", "report"):
        print(f"{key}: {r.paths[key]}")
    if rep["problems"]:
        print("PROBLEMS:")
        for p in rep["problems"]:
            print(f"  - {p}")
        return 2
    print("No problems found. Send the mp3 to the person; look at the spectrogram yourself.")
    return 0


def _video(a):
    from . import video
    if not Path(a.file).is_file():
        print(f"{a.file}: no such file")
        return 1
    info = video.probe(a.file)
    info["cuts"] = video.cuts(a.file, a.threshold)
    lo, hi = a.bpm
    info["fit"] = video.fit_tempo(info["seconds"], info["cuts"], (lo, hi))
    print(json.dumps(info, indent=1))
    return 0


def _player(a):
    from . import deliver
    print(deliver.player_page(a.audio, a.title or Path(a.audio).stem, a.out or Path(a.audio).with_suffix(".html"), a.subtitle))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tymbal", description="A synth studio for coding agents. Every sound is code.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("presets", help="list the sound library")
    p.add_argument("--role"), p.add_argument("--kind"), p.add_argument("--genre")
    p.add_argument("--status", default="approved", choices=["approved", "pending", "rejected", "all"])
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=_presets)
    p = sub.add_parser("render", help="render a session file to mp3, wav, stems, a report and a spectrogram")
    p.add_argument("script"), p.add_argument("--out")
    p.set_defaults(fn=_render)
    p = sub.add_parser("video", help="length, cuts and a fitted tempo for a video file")
    p.add_argument("file"), p.add_argument("--threshold", type=float, default=0.3)
    p.add_argument("--bpm", type=float, nargs=2, default=[80, 160], metavar=("LOW", "HIGH"))
    p.set_defaults(fn=_video)
    p = sub.add_parser("player", help="wrap an audio file in a one-file player page")
    p.add_argument("audio"), p.add_argument("--title"), p.add_argument("--subtitle", default=""), p.add_argument("--out")
    p.set_defaults(fn=_player)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
