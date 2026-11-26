"""Phonk, drift style. Run: python -m tymbal render phonk.py

Key: C# phrygian (C#, D, G#)
Tempo: 142
Form: intro 2 (cowbell alone), main 8, switch 2, 12 bars
Moves: vary on the hats, fill (roll) every fourth bar, breath before the main section, a different cowbell figure in the switch
Why it works: the cowbell is the hook, tuned note by note; the 808 follows its roots and the half-time clap leaves it room.
"""
from tymbal import genres, moves
from tymbal.core import hz

pack = genres.get("phonk", style="drift")
session = s = pack.session(bpm=142, seed=3, name="phonk")
s.section("intro", 2)
s.section("main", 8)
s.section("switch", 2)

riff = [(0, "C#5"), (3, "C#5"), (6, "D5"), (8, "G#4"), (11, "C#5"), (14, "D5")]
switch = [(0, "G#4"), (2, "G#4"), (4, "D5"), (8, "C#5"), (10, "C#5"), (12, "G#4"), (14, "C#5")]
for name in {n for _, n in riff + switch}:
    s.track(f"bell_{name}", "cowbell_phonk", level=-18.0, params={"f0": float(hz(name))}, macros={"dirt": 0.7})
for bar in range(12):
    for st, n in (switch if bar >= 10 else riff):
        s.tracks[f"bell_{n}"].hits([(st, 0.9 if st % 4 == 0 else 0.75)], bars=[bar])

pack.drums(s, {"kick": ["x.......x..x...."], "clap": ["........x......."]}, bars=range(2, 12))
pack.drums(s, {"hat": [moves.vary("x.x.x.x.x.x.x.x.", 0.3, seed=b) for b in range(4)]}, bars=range(2, 12))
for bar in (5, 9):
    moves.fill(s.tracks["hat"], bar, kind="stutter")
bass = pack.part(s, "bass")
bass.at("main", [(0, 7, "C#1", 1.0), (8, 3, "C#1", 0.9), (11, 4, "D1", 0.9, True)], repeat=8)
moves.breath(s, 2, steps=1)
