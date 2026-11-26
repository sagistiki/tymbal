"""Boom-bap, 90 BPM, F minor, 8 bars. Run: python -m tymbal render boom_bap.py"""
from tymbal import genres
from tymbal.compose import chord_notes as cn

pack = genres.get("boom_bap")
session = s = pack.session(bars=8, seed=3, name="boom_bap")

pack.drums(s, {
    "kick":     ["x......x..x.....", "x.....xx..x.....", "x......x..x.....", "x..x...x..x...x."],
    "snare":    ["....x.......x..."],
    "ghost":    ["................", ".........o.....o", ".......o........", ".........o...o.o"],
    "hat":      ["x.x.x.x.x.x.x.x.", "x.x.x.x.x.x.xxx."],
    "open_hat": ["................", "................", "................", "..............x."],
}, bars=range(8))

# Fm9 | Fm9 | Dbmaj7 | C7#9, twice; chopped stabs, never held through the bar
chords = [("F3", "m9", 1), ("F3", "m9", 1), ("Db3", "maj7", 2), ("C3", "7#9", 1)]
keys = pack.part(s, "keys")
for bar in range(8):
    root, q, inv = chords[bar % 4]
    keys.at(bar, cn(root, q, 0, 5, 0.72, inv, strum=0.1) + cn(root, q, 7, 2, 0.5, inv) + cn(root, q, 10, 4.5, 0.62, inv, strum=0.08))

bass = pack.part(s, "bass")
lines = [[(0, 3, "F1", 1.0), (7, 1.5, "F1", 0.85), (10, 3, "Ab1", 0.9)],
         [(0, 3, "F1", 1.0), (6, 1, "Eb1", 0.7), (7, 2, "F1", 0.9), (10, 2, "C2", 0.9), (14, 2, "E1", 0.75)],
         [(0, 3, "Db2", 1.0), (7, 2, "Db2", 0.85), (10, 3, "Ab1", 0.9)],
         [(0, 3, "C2", 1.0), (3, 1, "C2", 0.6), (7, 2, "C2", 0.85), (10, 2, "E2", 0.9), (14, 2, "G1", 0.8)]]
for bar in range(8):
    bass.at(bar, lines[bar % 4])

# vibraphone answers in the gaps, every second bar
vibes = pack.part(s, "lead", name="vibes")
vibes.at(1, [(8, 2, "C5", 0.7), (10, 2, "Eb5", 0.75), (12, 4, "F5", 0.8)])
vibes.at(3, [(8, 2, "Eb5", 0.75), (10, 2, "Db5", 0.7), (12, 3, "C5", 0.7), (15, 1, "Bb4", 0.6)])
vibes.at(5, [(6, 2, "Ab4", 0.65), (8, 2, "C5", 0.75), (10, 3, "Bb4", 0.7), (13, 3, "Ab4", 0.65)])
vibes.at(7, [(4, 2, "G4", 0.65), (6, 2, "Bb4", 0.7), (8, 2, "Db5", 0.75), (10, 6, "C5", 0.8)])
