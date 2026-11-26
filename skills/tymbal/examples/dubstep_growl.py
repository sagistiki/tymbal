"""Dubstep with a talking growl. Run: python -m tymbal render dubstep_growl.py

Key: G minor (phrygian colour, Ab)
Tempo: 150 (half time)
Form: drop 12, every fourth bar a stutter and a tape stop
Moves: halftime drums, stutter fill, a tape stop on the last bar, vary on the hats, breath at bar 8
Why it works: the growl changes its vowel on sixteenths (its formant filter follows the tempo), so a two-note line already talks; the tape stop resets the ear for the last phrase.
"""
from tymbal import genres, moves

pack = genres.get("dubstep")
session = s = pack.session(bpm=150, seed=27, name="dubstep_growl")
s.section("drop", 12)

pack.drums(s, {"kick": [moves.halftime("x...........x...")], "snare": [moves.halftime("....x.......x...")]}, bars=range(12))
pack.drums(s, {"hat": [moves.vary("x.x.x.x.x.x.x.xx", 0.3, seed=b) for b in range(4)]}, bars=range(12))
for bar in (3, 7):
    moves.fill(s.tracks["snare"], bar, kind="stutter")

growl = pack.part(s, "bass", preset="growl", macros={"motion": 0.9, "dirt": 0.7})
growl.at(0, [(0, 3, "G1", 1.0), (4, 2, "Ab1", 0.9), (8, 4, "G1", 1.0), (14, 2, "D2", 0.85)], repeat=12)
growl.fx = growl.fx + [("tapestop", {"at": s.at(11, 8), "time": s.bar / 2})]
sub = pack.part(s, "sub")
sub.at(0, [(0, 7, "G1", 1.0), (8, 7, "G1", 0.9)], repeat=11)
moves.breath(s, 8, steps=1)
