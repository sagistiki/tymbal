"""Writing helpers: step patterns, chords, scales, Euclidean rhythms, humanising.

Positions are in sixteenth-note steps inside a bar unless a function says otherwise.
A hit is (step, velocity). A note is (step, length_in_steps, midi, velocity).
"""
import numpy as np

from .core import n2m

QUALITIES = {
    "maj": [0, 4, 7], "m": [0, 3, 7], "dim": [0, 3, 6], "aug": [0, 4, 8], "sus2": [0, 2, 7], "sus4": [0, 5, 7],
    "5": [0, 7], "6": [0, 4, 7, 9], "m6": [0, 3, 7, 9], "7": [0, 4, 7, 10], "maj7": [0, 4, 7, 11], "m7": [0, 3, 7, 10],
    "m7b5": [0, 3, 6, 10], "dim7": [0, 3, 6, 9], "9": [0, 4, 7, 10, 14], "maj9": [0, 4, 7, 11, 14], "m9": [0, 3, 7, 10, 14],
    "m11": [0, 3, 7, 10, 14, 17], "add9": [0, 4, 7, 14], "madd9": [0, 3, 7, 14], "7#9": [0, 4, 7, 10, 15],
    "7b9": [0, 4, 7, 10, 13], "13": [0, 4, 7, 10, 14, 21],
}
SCALES = {
    "major": [0, 2, 4, 5, 7, 9, 11], "minor": [0, 2, 3, 5, 7, 8, 10], "dorian": [0, 2, 3, 5, 7, 9, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10], "lydian": [0, 2, 4, 6, 7, 9, 11], "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "harmonic_minor": [0, 2, 3, 5, 7, 8, 11], "pentatonic_minor": [0, 3, 5, 7, 10], "pentatonic_major": [0, 2, 4, 7, 9],
    "blues": [0, 3, 5, 6, 7, 10],
}


def midi(pitch):
    """A note name ('F#2', 'Bb3') or a number, as a MIDI number."""
    return n2m(pitch) if isinstance(pitch, str) else int(pitch)


def chord(root, quality="maj", inversion=0):
    if quality not in QUALITIES:
        raise ValueError(f"unknown chord quality '{quality}'; known: {', '.join(sorted(QUALITIES))}")
    notes = [midi(root) + i for i in QUALITIES[quality]]
    for _ in range(inversion):
        notes = notes[1:] + [notes[0] + 12]
    return notes


def scale(root, mode="minor", octaves=2):
    if mode not in SCALES:
        raise ValueError(f"unknown scale '{mode}'; known: {', '.join(sorted(SCALES))}")
    r = midi(root)
    return [r + 12 * o + i for o in range(octaves) for i in SCALES[mode]] + [r + 12 * octaves]


def steps(pattern, vel=1.0):
    """'X..x..o.' -> hits. X is an accent (vel x 1.25, at most 1), x a normal hit, o a ghost (vel x 0.5)."""
    gain = {"X": 1.25, "x": 1.0, "o": 0.5}
    return [(i, round(min(1.0, vel * gain[c]), 4)) for i, c in enumerate(pattern) if c in gain]


def euclid(hits, length):
    """Step positions of `hits` spread as evenly as possible over `length` steps."""
    return [i for i in range(length) if (i * hits) % length < hits]


def chord_notes(root, quality, step, length, vel, inversion=0, strum=0.0):
    return [(step + i * strum, length, m, vel) for i, m in enumerate(chord(root, quality, inversion))]


def humanize(events, time=0.08, vel=0.08, seed=0):
    """Nudge step positions by up to +-time steps and velocities by up to +-vel (relative). Seeded."""
    rng = np.random.default_rng(seed)
    out = []
    for e in events:
        v_index = 1 if len(e) == 2 else 3
        e = list(e)
        e[0] = round(float(e[0] + rng.uniform(-time, time)), 4)
        e[v_index] = round(float(np.clip(e[v_index] * (1.0 + rng.uniform(-vel, vel)), 0.05, 1.0)), 4)
        out.append(tuple(e))
    return out


def humanize_notes(notes, time=0.12, vel=0.1, seed=0):
    """Played, not programmed: (step, length, pitch, velocity) notes moved by up to +-time steps and
    velocities by up to +-vel (relative). Seeded, so a render repeats."""
    return humanize(notes, time=time, vel=vel, seed=seed)
