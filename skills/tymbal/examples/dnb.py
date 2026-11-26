"""Drum and bass, liquid style. Run: python -m tymbal render dnb.py

Key: F minor (Fm9, Dbmaj9, Bbm9, C7)
Tempo: 174
Form: intro 4 (pads and hats), drop 12, 16 bars
Moves: vary on the ghost snares, breath before the drop, fill (roll) every fourth bar, sweep on the pad in the intro
Why it works: the two-step stays fixed while ghosts move around it; the chords change every two bars so the bass can sing over them.
"""
from tymbal import genres, moves
from tymbal.compose import chord_notes

pack = genres.get("dnb", style="liquid")
session = s = pack.session(bpm=174, seed=12, name="dnb")
s.section("intro", 4)
s.section("drop", 12)
DROP = range(4, 16)

pack.drums(s, {"hat": ["x.x.x.x.x.x.x.x.", "x.x.x.xxx.x.x.x."], "shaker": [".x.x.x.x.x.x.x.x"]}, bars=range(16))
pack.drums(s, {"kick": ["x.........x.....", "x.........x...x."]}, bars=DROP)
pack.drums(s, {"snare": [moves.vary("....x.......x...", 0.3, seed=b, keep=(4, 12)) for b in range(6)]}, bars=DROP)
for bar in (7, 11, 15):
    moves.fill(s.tracks["snare"], bar, kind="roll")

pad = pack.part(s, "pad")
for i, (root, q) in enumerate([("F3", "m9"), ("Db3", "maj9"), ("Bb2", "m9"), ("C3", "7")] * 2):
    pad.at(i * 2, chord_notes(root, q, 0, 32, 0.6))
moves.sweep(pad, start=0.0, time=s.at("drop"), f_from=400.0, f_to=9000.0)

bass = pack.part(s, "bass")
line = [(0, 6, "F1", 1.0), (8, 4, "Ab1", 0.85), (12, 4, "C2", 0.9), (16, 6, "Db1", 1.0), (24, 8, "Eb1", 0.85)]
bass.at("drop", line, repeat=6, every=2)

keys = pack.part(s, "keys")
keys.at("drop", [(6, 2, "C5", 0.6), (10, 2, "Ab4", 0.55), (22, 4, "Eb5", 0.6)], repeat=3, every=4)
moves.breath(s, 4, steps=1, spare=("pad",))
