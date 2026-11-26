"""Phonk, hard and fast. Run: python -m tymbal render phonk_gym.py

Key: A minor (A, Bb, E)
Tempo: 145
Form: 8 bars main, 4 bars with the cowbell an octave up, 12 bars
Moves: double-time hats in the second half, vary on the kick, fill (stutter) before the change, breath at bar 8
Why it works: the same riff an octave up and twice the hat density lifts the energy without a new idea.
"""
from tymbal import genres, moves
from tymbal.core import hz

pack = genres.get("phonk")
session = s = pack.session(bpm=145, seed=31, name="phonk_gym")
s.section("main", 8)
s.section("up", 4)

riff = [(0, "A4"), (2, "A4"), (4, "Bb4"), (6, "A4"), (8, "E4"), (10, "A4"), (12, "Bb4"), (14, "E4")]
for octave, bars in ((0, range(0, 8)), (12, range(8, 12))):
    for st, n in riff:
        name = f"bell_{n}_{octave}"
        if name not in s.tracks:
            s.track(name, "cowbell_phonk", level=-18.0, params={"f0": float(hz(n)) * 2 ** (octave / 12)}, macros={"dirt": 0.8})
        s.tracks[name].hits([(st, 0.85)], bars=list(bars))

pack.drums(s, {"kick": [moves.vary("x......x..x.....", 0.25, seed=b, keep=(0,)) for b in range(4)], "clap": ["........x......."]}, bars=range(12))
pack.drums(s, {"hat": ["x.x.x.x.x.x.x.x."]}, bars=range(8))
pack.drums(s, {"hat": [moves.double("x.x.x.x.x.x.x.x.").replace(".", "x")]}, bars=range(8, 12))
moves.fill(s.tracks["clap"], 7, kind="stutter")
bass = pack.part(s, "bass")
bass.at(0, [(0, 6, "A1", 1.0), (8, 3, "A1", 0.9), (12, 3, "Bb1", 0.9, True)], repeat=12)
moves.breath(s, 8, steps=1)
