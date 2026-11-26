"""Session: the little DAW. Tracks, patterns and sections in, a measured and mastered mix out.

    s = Session(bpm=90, swing=0.58)
    s.section("intro", 4)
    s.track("kick", "kick_boom_bap_v2", level=-16, bus="drums").hits(steps("x......x..x....."), bars=range(4))
    s.track("bass", "bass_sub_moog", level=-18, line=True, duck=("kick", 3)).at(0, [(0, 3, "F1", 1.0)], repeat=4)
    result = s.render("out/my-track")

Every track is rendered on its own, cached by its content, set to its loudness budget in LUFS, summed through
its bus, then mastered. Changing one track re-renders only that track.
"""
import dataclasses
import hashlib
import inspect
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import soundfile as sf

from . import __version__, drums, fx, measure, synths
from .compose import midi
from .core import note_seconds, SR, db, hp1, place, secs, to_stereo
from .clip import Clip, Slices
from .presets import store
from .presets.macros import with_macros

_EXTRA = 6.0          # seconds rendered past the end so effect tails exist to be trimmed or folded
_LINES = {"sub": synths.sub_line, "fm": synths.fm_line, "wt": synths.wt_line}


def _check_fx(chain, bpm=120.0):
    """Check effect names; times written as note values ("1/8d") become seconds at the session tempo."""
    out = []
    for step in chain:
        name, args = step[0], dict(step[1] if len(step) > 1 else {})
        if name not in fx.FX:
            raise ValueError(f"unknown effect '{name}'; known: {', '.join(sorted(fx.FX))}")
        known = [k for k in inspect.signature(fx.duck if name == "duck" else fx.FX[name]).parameters][2 if name == "duck" else 1:]
        for k, v in args.items():
            if k not in known:
                raise ValueError(f"effect '{name}' has no argument '{k}'; it takes: {', '.join(known)}")
            if k.startswith("time") and isinstance(v, str):
                args[k] = note_seconds(v, bpm)
        out.append((name, args))
    return out


def _run_fx(x, chain, key=None):
    for name, args in chain:
        x = fx.duck(x, x if key is None else key, **args) if name == "duck" else fx.FX[name](x, **args)
    return to_stereo(x)


def _curve(points, n):
    """(seconds, dB) breakpoints as a per-sample gain column."""
    t, d = zip(*points)
    return db(np.interp(np.arange(n) / SR, t, d))[:, None]


@dataclass
class Result:
    mix: np.ndarray
    stems: dict
    report: dict
    paths: dict = field(default_factory=dict)


class Track:
    def __init__(self, session, name, source, level, bus, fx_chain, line, glide, duck, pan, params=None, macros=None):
        self.session, self.name, self.source = session, name, source
        self.level, self.bus, self.fx, self.line, self.glide, self.duck, self.pan = level, bus, fx_chain, line, glide, duck, pan
        self.params = dict(params or {})
        self.macros = dict(macros or {})
        self.muted = False                 # bounced into a clip: rendered for the clip, left out of the mix
        self._chops = []
        self._notes, self._hits, self._gain = [], [], []

    def _preset(self):
        """The track's preset, with this track's parameter overrides merged in and checked."""
        if isinstance(self.source, dict):      # a patch written inline: {"kind": "sub", "params": {...}, "chain": [...]}
            d = {"id": f"inline_{self.name}", "role": "keys", "title": self.name, "status": "pending", "chain": [], **self.source}
            d["chain"] = [list(c) for c in d["chain"]]
            p = store.from_dict(d, f"track '{self.name}'")
        else:
            p = store.get(self.source)
        if self.macros:
            p = with_macros(p, self.macros)
        if not self.params:
            return p
        merged = {**p.params, **self.params}
        store._check_params(p.kind, merged, lambda msg: ValueError(f"track '{self.name}': {msg}"))
        return dataclasses.replace(p, params=merged)

    def chops(self, where, events, repeat=1, every=1):
        """Play slices of a sliced clip. events: (step, slice[, velocity[, semitones]]) relative to a bar.
        A slice plays until its end or until the next chop on this track, like one sampler voice."""
        if not isinstance(self.source, Slices):
            raise ValueError(f"track '{self.name}': chops need a sliced clip as the source (clip.slice(n))")
        s = self.session
        start = s._bar_of(where)
        for r in range(repeat):
            for ev in events:
                step, idx = ev[0], int(ev[1])
                if not 0 <= idx < self.source.n:
                    raise ValueError(f"track '{self.name}': the clip has {self.source.n} slices (0 to "
                                     f"{self.source.n - 1}), not slice {idx}")
                vel = float(ev[2]) if len(ev) > 2 else 1.0
                semis = float(ev[3]) if len(ev) > 3 else 0.0
                self._chops.append((max(0.0, round(s.at(start + r * every, step), 6)), idx, vel, semis))
        return self

    def gain(self, points):
        """Volume automation after the level is set: (seconds, dB) points, straight lines between them."""
        self._gain = sorted((float(t), float(d)) for t, d in points)
        return self

    def hits(self, pattern, bars=(0,), late=0.0):
        """Drum hits. pattern: (step, velocity) pairs inside one bar; repeated on every bar in `bars`."""
        for bar in bars:
            for step, vel in pattern:
                self._hits.append((max(0.0, round(self.session.at(bar, step) + late, 6)), float(vel)))
        return self

    def hit_at(self, seconds, vel=1.0):
        """One hit at an absolute time: a riser that must end on a cut, an impact on a logo."""
        self._hits.append((max(0.0, round(float(seconds), 6)), float(vel)))
        return self

    def clear(self):
        """Forget every note and hit on this track, keeping its sound, level and effects."""
        self._notes, self._hits = [], []
        return self

    def at(self, where, notes, repeat=1, every=1):
        """Notes relative to a bar (index or section name): (step, length_in_steps, pitch, velocity[, slide])."""
        s = self.session
        start = s._bar_of(where)
        for r in range(repeat):
            for nt in notes:
                step, length, pitch, vel = nt[:4]
                t = s.at(start + r * every, step)
                self._notes.append((max(0.0, round(t, 6)), round(length * s.step, 6), midi(pitch), float(vel)) + tuple(nt[4:5]))
        return self

    def notes(self, notes):
        """Notes in absolute seconds: (start, length, pitch, velocity[, slide])."""
        for nt in notes:
            self._notes.append((max(0.0, float(nt[0])), float(nt[1]), midi(nt[2]), float(nt[3])) + tuple(nt[4:5]))
        return self

    # ---- rendering
    def _key(self, total):
        s = self.session
        if callable(self.source):
            return None        # a function's output depends on more than its text (closures, globals): never cached
        if isinstance(self.source, (Clip, Slices)):
            clip = self.source.clip if isinstance(self.source, Slices) else self.source
            k = clip.key(s, total)
            if k is None:
                return None
            src = [k, len(self.source) if isinstance(self.source, Slices) else 0, sorted(self._chops)]
        else:
            p = self._preset()
            src = dataclasses.asdict(dataclasses.replace(p, status="", round=0, note="", fingerprint=None,
                                                         macro_fingerprints={}))
        blob = json.dumps([__version__, src, sorted(self._notes, key=repr), sorted(self._hits), self.fx, self.line,
                           self.glide, total, s.loop, s.bpm], sort_keys=True, default=str)
        return hashlib.sha1(blob.encode("utf-8")).hexdigest()

    def _render_clip(self, n):
        s = self.session
        x = np.zeros((n, 2))
        if isinstance(self.source, Clip):
            audio = self.source.render(s)
            for t, vel in sorted(self._hits):
                place(x, audio, t, vel)
            return _run_fx(x, self.fx)
        whole = self.source.clip.render(s)
        edges = np.linspace(0, len(whole), self.source.n + 1).astype(int)
        events = sorted(self._chops)
        fin = secs(0.001)
        for k, (t, idx, vel, semis) in enumerate(events):
            seg = whole[edges[idx]:edges[idx + 1]]
            if semis:
                seg = Clip.from_array(seg).pitch(semis).render()
            seg = seg.copy()
            if k + 1 < len(events):                        # one voice: the next chop cuts this one off
                seg = seg[:max(1, secs(events[k + 1][0] - t))]
            fout = min(len(seg), secs(0.003))
            seg[:min(fin, len(seg))] *= np.linspace(0.0, 1.0, min(fin, len(seg)))[:, None]
            if fout:
                seg[len(seg) - fout:] *= np.linspace(1.0, 0.0, fout)[:, None]
            place(x, seg, t, vel)
        return _run_fx(x, self.fx)

    def _render(self, total):
        s = self.session
        n = secs(total)
        if isinstance(self.source, (Clip, Slices)):
            return self._render_clip(n)
        if callable(self.source):
            x = to_stereo(np.asarray(self.source(s), dtype=float))
            x = np.vstack([x, np.zeros((max(0, n - len(x)), 2))])[:n]
            return _run_fx(x, self.fx)
        p = self._preset()
        src = store.build(p)
        if p.kind in store.SYNTH_KINDS:
            if not self._notes:
                x = np.zeros((n, 2))
            elif self.line:
                if p.kind not in _LINES:
                    raise ValueError(f"track '{self.name}': a '{p.kind}' preset cannot play as a mono line")
                x = _LINES[p.kind](p.params, self._notes, total, glide=self.glide)
            else:
                x = synths.play_poly(src, self._notes, total)
        elif p.kind == "bass808":
            x = src(self._notes, total) if self._notes else np.zeros((n, 2))
        elif p.kind == "fx":
            raise ValueError(f"track '{self.name}': '{p.id}' is an effect, not a sound source; put it in fx=")
        else:
            x = np.zeros((n, 2))
            for k, (t, vel) in enumerate(sorted(self._hits)):
                place(x, src(seed=k) if p.kind in ("impact", "riser") else src(vel, k), t,
                      vel if p.kind in ("impact", "riser") else 1.0)
        return _run_fx(store.apply_chain(p, x, bpm=s.bpm), self.fx)


class Session:
    def __init__(self, bpm=120.0, seconds=None, swing=0.5, seed=0, name="track", loop=False, cache_dir=None,
                 targets=None, target_lufs=-14.0, ceiling_db=-1.0, glue=True, end_fade=0.15, beats_per_bar=4):
        self.bpm, self.swing, self.seed, self.name, self.loop = float(bpm), float(swing), seed, name, loop
        self.targets, self.target_lufs, self.ceiling_db, self.glue, self.end_fade = targets, target_lufs, ceiling_db, glue, end_fade
        self.beat = 60.0 / self.bpm
        self.bar = self.beat * beats_per_bar
        self.step = self.beat / 4.0
        self._steps_per_bar = 4 * beats_per_bar
        self._seconds = seconds
        self._sections, self.tracks, self._buses = [], {}, {}
        self.master_fx = []
        self._extra = _EXTRA
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self._mem, self.rendered, self._gain = {}, [], []

    # ---- time
    @property
    def seconds(self):
        return float(self._seconds) if self._seconds is not None else sum(b for _, b in self._sections) * self.bar

    def section(self, name, bars):
        self._sections.append((name, int(bars)))
        return self

    def _bar_of(self, where):
        if isinstance(where, str):
            bar = 0
            for name, bars in self._sections:
                if name == where:
                    return bar
                bar += bars
            raise KeyError(f"no section named '{where}'")
        return where

    def at(self, where, step=0.0):
        """Seconds at a bar (index or section name) plus sixteenth steps. Off-sixteenths are pushed by the swing."""
        t = (self._bar_of(where) * self._steps_per_bar + step) * self.step
        if int(np.floor(step + 0.5)) % 2 == 1:
            t += (self.swing - 0.5) * 2.0 * self.step
        return t

    def sections(self):
        out, bar = [], 0
        for name, bars in self._sections:
            out.append((name, bar * self.bar, min(self.seconds, (bar + bars) * self.bar)))
            bar += bars
        return out

    # ---- building
    def track(self, name, source, level=-20.0, bus="music", fx=(), line=False, glide=0.0, duck=None, pan=0.0,
              params=None, macros=None):
        """source: a preset id, or a function(session) -> stereo array for a sound written on the spot.
        params overrides preset parameters for this track only (a tom's pitch, a hat's decay).
        macros sets a family's macros for this track: {"dirt": 0.8}; 0.5 is the sound as written."""
        tr = Track(self, name, source, float(level), bus, _check_fx(fx, self.bpm), line, glide, duck, float(pan), params,
                   macros)
        if not callable(source) and not isinstance(source, (Clip, Slices)):
            tr._preset()
        self.tracks[name] = tr
        return tr

    def bounce(self, tracks, bars=None, keep=False):
        """Tracks rendered into a clip to cut up and play again: after their own effects, level and pan, before
        the buses. bars: None for the whole piece, n for the first n bars, (start, n) for n bars from a bar.
        The bounced tracks leave the mix unless keep=True (the clip is played instead)."""
        names = [tracks] if isinstance(tracks, str) else list(tracks)
        for name in names:
            if name not in self.tracks:
                raise ValueError(f"cannot bounce '{name}': no track by that name (tracks: {', '.join(self.tracks)})")
        if bars is None:
            start, length = 0.0, None
        else:
            first, count = (0, bars) if isinstance(bars, int) else bars
            start, length = first * self.bar, count * self.bar
        if not keep:
            for name in names:
                self.tracks[name].muted = True
        return Clip(self, names, start, length)

    def _track_audio(self, tr, total, n):
        """One track after its own effects, level, pan and volume moves, fitted to the piece."""
        x = self._fit(self._stem(tr, total), n)
        if np.abs(x).max() > 1e-6:
            x = x * db(tr.level - measure.lufs(x))
            if tr.pan:
                a = (np.clip(tr.pan, -1, 1) + 1.0) * np.pi / 4.0
                x = x * np.array([np.cos(a), np.sin(a)]) * np.sqrt(2.0)
            if tr._gain:
                x = x * _curve(tr._gain, n)
        return x

    def _bounce_audio(self, names, start, length):
        n = secs(self.seconds)
        total = self.seconds + _EXTRA
        mix = sum(self._track_audio(self.tracks[name], total, n) for name in names)
        a = secs(start)
        m = secs(length) if length is not None else n - a
        out = np.zeros((m, 2))
        part = mix[a:a + m]
        out[:len(part)] = part
        return out

    def gain(self, points):
        """Volume automation on the whole mix before the master: the piece's large-scale dynamics."""
        self._gain = sorted((float(t), float(d)) for t, d in points)
        return self

    def bus(self, name, fx=()):
        self._buses[name] = _check_fx(fx, self.bpm)
        return self

    def master(self, fx=()):
        self.master_fx = _check_fx(fx, self.bpm)
        return self

    # ---- rendering
    def _stem(self, tr, total):
        key = tr._key(total)
        if key is not None:
            if key in self._mem:
                return self._mem[key]
            f = self.cache_dir / f"{key}.npy" if self.cache_dir else None
            if f is not None and f.exists():
                try:
                    self._mem[key] = np.load(f).astype(float)
                    return self._mem[key]
                except (ValueError, OSError, EOFError):
                    pass                                   # a damaged cache file: render the track again
        x = tr._render(total)
        self.rendered.append(tr.name)
        if key is not None:
            if self.cache_dir:                             # stored as float32; the fresh render is rounded the same way
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                small = x.astype(np.float32)
                tmp = self.cache_dir / f"{key}.{os.getpid()}.tmp.npy"
                np.save(tmp, small)
                os.replace(tmp, self.cache_dir / f"{key}.npy")
                x = small.astype(float)
            self._mem[key] = x
        return x

    def _fit(self, x, n):
        """Trim a rendered buffer to the piece's length; in a loop, fold what runs past the end onto the start."""
        x = np.vstack([x, np.zeros((max(0, n - len(x)), 2))])
        if not self.loop:
            return x[:n].copy()
        y, tail = x[:n].copy(), x[n:]
        while len(tail):
            m = min(n, len(tail))
            y[:m] += tail[:m]
            tail = tail[m:]
        return y

    def render(self, out_dir=None):
        n = secs(self.seconds)
        if n <= 0:
            raise ValueError("the session has no length: add a section or pass seconds=")
        total = self.seconds + _EXTRA
        self.rendered = []
        stems = {}
        playing = {name: tr for name, tr in self.tracks.items() if not tr.muted}
        for name, tr in playing.items():
            stems[name] = self._track_audio(tr, total, n)
        keys = {}                                  # a bounced (muted) track can still key a duck
        for name, tr in playing.items():
            if tr.duck and tr.duck[0] not in stems and tr.duck[0] in self.tracks:
                keys[tr.duck[0]] = self._track_audio(self.tracks[tr.duck[0]], total, n)
        for name, tr in playing.items():
            if tr.duck:
                key, depth = tr.duck
                if key not in stems and key not in keys:
                    raise ValueError(f"track '{name}': duck key '{key}' is not a track")
                stems[name] = fx.duck(stems[name], stems.get(key, keys.get(key)), float(depth), 0.003, 0.12)
        buses = {}
        for name, tr in playing.items():
            buses[tr.bus] = buses.get(tr.bus, 0) + stems[name]
        mix = np.zeros((n, 2))
        for bname, x in buses.items():
            mix += self._fit(_run_fx(x, self._buses.get(bname, [])), n)
        if self._gain:
            mix = mix * _curve(self._gain, n)
        mix, pre_peak = self._master(mix, n)
        rep = measure.report(mix, stems, self.sections(), self.target_lufs, self.ceiling_db, self.targets, pre_peak)
        rep.update(name=self.name, bpm=self.bpm, loop=self.loop)
        result = Result(mix, stems, rep)
        if out_dir is not None:
            result.paths = self._write(result, Path(out_dir))
        return result

    def _master(self, mix, n):
        if np.abs(mix).max() < 1e-9:
            return mix, None
        x = hp1(mix, 22.0)
        x = self._fit(_run_fx(x, self.master_fx), n)
        if self.glue:
            x = fx.compress(x, threshold=-16.0, ratio=2.0, attack=0.03, release=0.2, knee=8.0, makeup=1.5)
        x = x * db(self.target_lufs - measure.lufs(x))
        pre_peak = measure.true_peak_db(x)
        x = fx.limit(x, self.ceiling_db - 0.3, true_peak=True)
        for _ in range(2):          # limiting costs loudness: make it up and limit again until the target holds
            short = self.target_lufs - measure.lufs(x)
            if short < 0.3:
                break
            x = x * db(short)
            pre_peak = max(pre_peak, measure.true_peak_db(x))
            x = fx.limit(x, self.ceiling_db - 0.3, true_peak=True)
        over = measure.true_peak_db(x) - self.ceiling_db
        if over > 0:
            x = x * db(-over - 0.05)
        if not self.loop and self.end_fade > 0:
            k = min(n, secs(self.end_fade))
            x[-k:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, k)))[:, None]
        return x, pre_peak

    def _write(self, result, out):
        from .listening import encode_mp3
        (out / "stems").mkdir(parents=True, exist_ok=True)
        wav = out / f"{self.name}.wav"
        sf.write(wav, result.mix, SR, subtype="PCM_24")
        paths = {"wav": wav, "report": out / "report.json", "spectrogram": out / "spectrogram.png", "stems": out / "stems"}
        for name, x in result.stems.items():
            sf.write(out / "stems" / f"{name}.wav", x, SR, subtype="PCM_24")
        paths["report"].write_text(json.dumps(result.report, ensure_ascii=False, indent=1), encoding="utf-8")
        measure.spectrogram_png(result.mix, paths["spectrogram"])
        paths["mp3"] = out / f"{self.name}.mp3"
        encode_mp3(wav, paths["mp3"])
        return paths
