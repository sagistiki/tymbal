"""Moves: the small things a producer does so a track does not sit still.

    moves.vary("x.....x...x.....", 0.3, seed=bar)     # the same groove, never quite the same bar
    moves.fill(snare, 7)                              # a roll into the next section
    moves.breath(s, 8, steps=1, spare=("pad",))       # a sixteenth of silence before the drop
    moves.riser_into(s, 8)                            # a riser that ends on bar 8
    moves.sweep(pad, start=s.at(4), time=s.at(8) - s.at(4))   # the filter opens over the build
    moves.answer(call, scale("A3", "minor"), -1, end_on=57)    # call and response
"""
import numpy as np

from .compose import midi

_HIT = "xXo"


def vary(pattern, amount=0.25, seed=0, keep=(0,)):
    """The same groove with a few hits moved, dropped or added as ghosts. Steps in `keep` never change."""
    cells = list(pattern)
    if amount <= 0:
        return pattern
    rng = np.random.default_rng(seed)
    hits = [i for i, c in enumerate(cells) if c in _HIT and i not in keep]
    changes = max(1, int(round(amount * max(len(hits), 2))))
    for _ in range(changes):
        hits = [i for i, c in enumerate(cells) if c in _HIT and i not in keep]
        empty = [i for i, c in enumerate(cells) if c not in _HIT and i not in keep]
        op = rng.choice(["move", "drop", "ghost"])
        if op == "move" and hits:
            i = int(rng.choice(hits))
            j = i + int(rng.choice([-1, 1]))
            if 0 <= j < len(cells) and cells[j] not in _HIT and j not in keep:
                cells[j], cells[i] = cells[i], "."
        elif op == "drop" and len(hits) > 1:
            cells[int(rng.choice(hits))] = "."
        elif empty:
            cells[int(rng.choice(empty))] = "o"
    if not any(c in _HIT for c in cells):
        cells[0] = "x"
    return "".join(cells)


def halftime(pattern):
    """The first half of the bar stretched over the whole bar: the snare on 2 and 4 moves to 3."""
    n = len(pattern)
    return "".join(pattern[j // 2] if j % 2 == 0 else "." for j in range(n))


def double(pattern):
    """The whole bar played twice as fast, twice."""
    n = len(pattern)
    return "".join(pattern[(2 * j) % n] for j in range(n))


_FILLS = {
    "roll": [(12, 0.55), (13, 0.7), (14, 0.85), (15, 1.0)],
    "stutter": [(12 + k / 2.0, 0.5 + 0.06 * k) for k in range(8)],
    "triplet": [(12, 0.8), (12 + 4 / 3.0, 0.85), (12 + 8 / 3.0, 1.0)],
    "flam": [(11.7, 0.4), (12, 0.95), (13.7, 0.4), (14, 1.0)],
}


def fill(track, bar, kind="roll", vel=0.8):
    """Hits in the last beat of `bar` (in any metre): roll (rising 16ths), stutter (32nds), triplet or flam."""
    if kind not in _FILLS:
        raise ValueError(f"fill kind '{kind}' unknown; use one of: {', '.join(_FILLS)}")
    off = track.session._steps_per_bar - 16                     # the fills are written for 4/4
    track.hits([(st + off, min(1.0, v * vel / 0.8)) for st, v in _FILLS[kind]], bars=[bar])
    return track


def _gain_at(points, t):
    if not points:
        return 0.0
    ts, ds = zip(*points)
    return float(np.interp(t, ts, ds))


def breath(session, bar, steps=1, spare=()):
    """Silence for `steps` sixteenths before `bar` on every track but `spare`: the held breath before a drop.
    Each track's own volume curve is kept on both sides of the gap. Call it last: it acts on the tracks
    that exist when it is called."""
    t1 = session.at(bar)
    t0 = t1 - steps * session.step
    for name, tr in session.tracks.items():
        if name in spare:
            continue
        before, after = _gain_at(tr._gain, t0 - 0.004), _gain_at(tr._gain, t1)
        kept = [(t, d) for t, d in tr._gain if not (t0 - 0.004 <= t <= t1)]
        tr._gain = sorted(kept + [(t0 - 0.004, before), (t0, -90.0), (t1 - 0.003, -90.0), (t1, after)])
    return session


def riser_into(session, bar, preset="cine_riser", seconds=4.0, level=-22.0, name=None):
    """A riser of `seconds` that ends exactly on `bar`."""
    tr = session.track(name or f"riser_{bar}", preset, level=level, params={"length": float(seconds)})
    tr.hit_at(session.at(bar) - seconds)
    return tr


def sweep(track, start, time, f_from=200.0, f_to=12000.0, res=0.3):
    """A low-pass that opens from f_from to f_to over `time` seconds from `start` (seconds, or note values
    for time). Swap the two to close it."""
    from .session import _check_fx
    track.fx = list(track.fx) + _check_fx([("filter_sweep", {"start": float(start), "time": time, "f_from": f_from,
                                                             "f_to": f_to, "res": res})], track.session.bpm)
    return track


def answer(call, scale, move=-1, end_on=None):
    """Call and response: the call's rhythm, each pitch moved `move` degrees along `scale` (a list of MIDI
    notes, e.g. compose.scale("A3", "minor")), the last note on `end_on` when given."""
    root = min(scale)
    pcs = sorted({(s - root) % 12 for s in scale})
    sc = [root + 12 * o + pc for o in range(-11, 11) for pc in pcs]      # the scale repeats in every octave
    sc = [s for s in sc if 0 <= s <= 127]
    out = []
    for i, n in enumerate(call):
        p = midi(n[2])
        k = int(np.argmin([abs(p - s) for s in sc]))
        k = int(np.clip(k + move, 0, len(sc) - 1))
        q = sc[k]
        if i == len(call) - 1 and end_on is not None:
            q = midi(end_on)
        out.append((n[0], n[1], q) + tuple(n[3:]))
    return out
