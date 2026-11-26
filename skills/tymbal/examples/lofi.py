"""Lo-fi, 78 BPM, Ab major, 8 bars, with a vinyl-crackle track written on the spot.
Run: python -m tymbal render lofi.py"""
import numpy as np

from tymbal import genres
from tymbal.compose import chord_notes as cn
from tymbal.core import SR, butter

pack = genres.get("lofi")
session = s = pack.session(bars=8, seed=8, name="lofi")


def crackle(session):
    """Vinyl: sparse clicks through a band-pass, over a low hiss. A sound source can be any function."""
    rng = np.random.default_rng(7)
    n = int(session.seconds * SR)
    x = np.zeros(n)
    idx = rng.integers(0, n, int(session.seconds * 9))
    x[idx] = rng.uniform(-1, 1, len(idx)) * rng.uniform(0.2, 1.0, len(idx)) ** 2
    x = butter(x, [1200, 7000], "band", 2) * 6.0 + butter(rng.standard_normal(n), 5000, "low", 1) * 0.02
    return np.stack([x, np.roll(x, 37)], axis=1)


s.track("crackle", crackle, level=-38.0)

# IVmaj9 | iii7 | ii9 | V13, rolled from the bottom, re-struck softly late in the bar
chords = [("Db3", "maj9", 0), ("C3", "m7", 1), ("Bb2", "m9", 1), ("Eb3", "13", 0)]
keys = pack.part(s, "keys")
for bar in range(8):
    root, q, inv = chords[bar % 4]
    keys.at(bar, cn(root, q, 0, 10, 0.68, inv, strum=0.28) + cn(root, q, 12, 3.5, 0.45, inv, strum=0.12))

bass = pack.part(s, "bass")
roots = ["Db2", "C2", "Bb1", "Eb2"]
fifth = ["Ab1", "G1", "F1", "Bb1"]
for bar in range(8):
    bass.at(bar, [(0, 6, roots[bar % 4], 0.95), (10, 3, fifth[bar % 4], 0.8), (14, 2, roots[bar % 4], 0.7)])

kalimba = pack.part(s, "lead", name="kalimba")
kalimba.at(1, [(6, 2, "Eb5", 0.7), (8, 3, "C5", 0.75), (12, 4, "Ab4", 0.65)])
kalimba.at(3, [(4, 2, "Bb4", 0.65), (6, 2, "C5", 0.7), (8, 6, "Eb5", 0.75)])
kalimba.at(5, [(8, 2, "F5", 0.7), (10, 2, "Eb5", 0.7), (12, 4, "C5", 0.65)])
kalimba.at(7, [(2, 2, "Ab4", 0.6), (4, 2, "Bb4", 0.65), (6, 2, "C5", 0.7), (8, 8, "Ab4", 0.7)])

pack.drums(s, {
    "kick":  ["x.....x...x.....", "x......x..x.x..."],
    "snare": ["....x.......x..."],
    "rim":   ["................", ".......o.......o"],
    "hat":   ["x.x.x.x.x.x.x.x."],
    "shaker": ["..o...o...o...o."],
}, bars=range(8))
