"""Clips: audio we made ourselves, to cut up and play again.

A clip is either tracks of a session (rendered when the session renders, through its cache) or an array.
Every operation returns a new clip, so one bounce can feed several tracks in different shapes.

    brk = s.bounce(["kick", "snare", "hat"], bars=2)            # a break synthesised a moment ago
    s.track("break", brk.slice(16), level=-14).chops(0, [(0, 0), (2, 3), (4, 4), (7, 10)])
    s.track("rise", s.bounce("pad", bars=1).reverse(), level=-20).hits([(0, 1.0)], bars=[3])
"""
import hashlib
from fractions import Fraction

import numpy as np
from scipy import signal

from . import fx
from .core import SR, db, note_seconds, secs, to_stereo


def _time(v, bpm):
    return note_seconds(v, bpm) if isinstance(v, str) else float(v)


class Clip:
    def __init__(self, session=None, sources=(), start=0.0, length=None, array=None, ops=()):
        self._session, self._sources, self._start, self._length = session, tuple(sources), float(start), length
        self._array, self._ops = array, tuple(ops)

    @classmethod
    def from_array(cls, x):
        """A clip from any stereo or mono array at 48 kHz."""
        return cls(array=to_stereo(np.asarray(x, dtype=float)))

    def _with(self, op):
        return Clip(self._session, self._sources, self._start, self._length, self._array, self._ops + (op,))

    # ---- operations (each returns a new clip)
    def reverse(self):
        return self._with(("reverse",))

    def pitch(self, semitones):
        """Up or down in pitch, and shorter or longer with it (a sampler, not a time-stretch)."""
        return self._with(("pitch", float(semitones)))

    def stutter(self, time, repeats):
        """The first `time` seconds (or a note value) played `repeats` times, then the rest."""
        return self._with(("stutter", time, int(repeats)))

    def fade(self, time_in=0.0, time_out=0.01):
        return self._with(("fade", time_in, time_out))

    def gain(self, db_):
        return self._with(("gain", float(db_)))

    def slice(self, n):
        """n equal parts, to play one at a time on a chop track."""
        return Slices(self, int(n))

    # ---- rendering
    def key(self, session=None, total=None):
        """A content hash for the cache, or None when a source track cannot be cached."""
        if self._array is not None:
            bpm = session.bpm if session is not None else 120.0        # note values in the operations follow it
            base = [hashlib.sha1(np.ascontiguousarray(self._array).tobytes()).hexdigest(), bpm]
        else:
            s = self._session
            parts = []
            for name in self._sources:
                tr = s.tracks[name]
                k = tr._key(total if total is not None else s.seconds + s._extra)
                if k is None:
                    return None
                parts.append([k, tr.level, tr.pan, tr._gain])
            base = repr([parts, self._start, self._length, s.bpm])
        return hashlib.sha1(repr([base, self._ops]).encode()).hexdigest()

    def render(self, session=None):
        """The clip as an array. A clip made from tracks renders inside its session."""
        if self._array is not None:
            x, bpm = self._array, (session.bpm if session is not None else 120.0)
        else:
            s = session or self._session
            if s is None or session is None:
                raise ValueError("this clip comes from a session's tracks: render it inside that session "
                                 "(clip.render(session)), or play it on a track")
            x, bpm = s._bounce_audio(self._sources, self._start, self._length), s.bpm
        for op in self._ops:
            x = _apply(x, op, bpm)
        return x

    @property
    def seconds(self):
        return len(self.render(self._session)) / SR


class Slices:
    """A clip cut into n equal parts. slices[i] is part i as a clip."""

    def __init__(self, clip, n):
        if n < 1:
            raise ValueError("a clip is sliced into at least 1 part")
        self.clip, self.n = clip, n

    def __getitem__(self, i):
        if not 0 <= i < self.n:
            raise ValueError(f"this clip has {self.n} slices (0 to {self.n - 1}), not slice {i}")
        return self.clip._with(("slice", int(i), self.n))

    def __len__(self):
        return self.n


def _apply(x, op, bpm):
    kind = op[0]
    if kind == "reverse":
        return x[::-1].copy()
    if kind == "pitch":
        r = Fraction(2.0 ** (-op[1] / 12.0)).limit_denominator(256)
        return signal.resample_poly(x, r.numerator, r.denominator, axis=0) if r != 1 else x
    if kind == "stutter":
        return fx.stutter(x, at=0.0, time=_time(op[1], bpm), repeats=op[2])
    if kind == "fade":
        y = x.copy()
        k_in, k_out = min(len(y), secs(_time(op[1], bpm))), min(len(y), secs(_time(op[2], bpm)))
        if k_in:
            y[:k_in] *= np.linspace(0.0, 1.0, k_in)[:, None]
        if k_out:
            y[len(y) - k_out:] *= np.linspace(1.0, 0.0, k_out)[:, None]
        return y
    if kind == "gain":
        return x * db(op[1])
    if kind == "slice":
        i, n = op[1], op[2]
        edges = np.linspace(0, len(x), n + 1).astype(int)
        return x[edges[i]:edges[i + 1]].copy()
    raise ValueError(f"unknown clip operation '{kind}'")
