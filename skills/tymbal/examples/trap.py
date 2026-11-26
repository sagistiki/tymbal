"""Trap, 140 BPM half-time, F minor, 2-bar intro + 8 bars. Run: python -m tymbal render trap.py"""
from tymbal import genres
from tymbal.compose import chord_notes, midi

pack = genres.get("trap")
session = s = pack.session(seed=5, name="trap")
s.section("intro", 2)
s.section("drop", 8)
DROP = range(2, 10)

# one motif, four notes that matter, repeated with a changed ending: Fm | Bbm | Fm | C7b9
a = [(0, 2, "F4", 0.85), (2, 2, "Ab4", 0.7), (4, 4, "C5", 0.9), (8, 2, "Db5", 0.8), (10, 2, "C5", 0.7), (12, 4, "Ab4", 0.75)]
b = [(0, 2, "G4", 0.8), (2, 2, "Bb4", 0.7), (4, 4, "Db5", 0.9), (8, 2, "C5", 0.8), (10, 2, "Ab4", 0.7), (12, 4, "F4", 0.75)]
a2 = a[:5] + [(12, 2, "Ab4", 0.75), (14, 2, "F5", 0.85)]
c = [(0, 2, "E4", 0.8), (2, 2, "G4", 0.7), (4, 4, "Bb4", 0.85), (8, 2, "Db5", 0.85), (10, 2, "C5", 0.75), (12, 4, "E4", 0.7)]
phrase = [a, b, a2, c]

harp = pack.part(s, "keys", name="harp")
harp.at(0, a).at(1, b)
for i, bar in enumerate(DROP):
    harp.at(bar, phrase[i % 4])
bell = pack.part(s, "keys", name="bell", preset="keys_fm_bell_v2", level=-23.0)      # answers an octave up, second half only
for i, bar in enumerate(range(6, 10)):
    bell.at(bar, [(st, ln, midi(p) + 12, v * 0.8) for st, ln, p, v in phrase[i % 4] if st in (4, 8, 12, 14)])

pad = pack.part(s, "pad")
for bar, (root, q) in zip(range(10), [("F3", "m"), ("Bb2", "m")] + [("F3", "m"), ("Bb2", "m"), ("F3", "m"), ("C3", "7")] * 2):
    pad.at(bar, chord_notes(root, q, 0, 16, 0.6))

# 808: roots and fifths, slides written as part of the line (5th item True = glide into the note)
lines = [[(0, 6, "F1", 1.0), (7, 1.5, "F1", 0.85), (10, 5, "F1", 0.95)],
         [(0, 5, "Bb1", 1.0), (6, 2, "Bb1", 0.9), (8, 3, "Db2", 0.9, True), (11, 2, "Bb1", 0.9), (14, 2, "Bb1", 0.85)],
         [(0, 6, "F1", 1.0), (7, 1.5, "F1", 0.85), (10, 3, "F1", 0.95), (13, 3, "Ab1", 0.9, True)],
         [(0, 4, "C2", 1.0), (4, 3, "G1", 0.9, True), (8, 4, "C2", 0.95), (12, 4, "E2", 0.9, True)]]
bass = pack.part(s, "bass")
for i, bar in enumerate(DROP):
    bass.at(bar, lines[i % 4])

pack.drums(s, {
    "kick":  ["x......x..x.....", "x.....x....x..x.", "x......x..x.....", "x.......x......."],
    "snare": ["........x.......", "........x.......", "........x.......", "........x....oxX"],
    "clap":  ["........x......."],
    "hat":   ["x.x.x.x.x.x.x...", "x.x.x...x.x.x.x.", "x.x.x.x.x.x.x.x.", "x.x.x.x.x.x....."],
    "open_hat": ["................", "............x...", "................", "............x..."],
}, bars=DROP)
hat = s.tracks["hat"]
for i, bar in enumerate(DROP):          # the rolls: a different one each bar, velocity ramping through it
    kind = i % 4
    if kind == 0:
        hat.hits([(14 + k * 0.5, 0.35 + 0.15 * k) for k in range(4)], bars=[bar])            # 32nds, rising
    elif kind == 1:
        hat.hits([(6 + k * 2 / 3, 0.8 - 0.15 * k) for k in range(3)], bars=[bar])            # triplet, falling
    elif kind == 3:
        hat.hits([(12 + k * 1 / 3, 0.3 + 0.07 * k) for k in range(9)], bars=[bar])           # fast triplets into the turn
