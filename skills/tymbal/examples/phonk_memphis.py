"""Phonk, Memphis style. Run: python -m tymbal render phonk_memphis.py

Key: F minor
Tempo: 130
Form: 12 bars, the keys loop under everything, the cowbell enters at bar 4
Moves: vary on the hats, answer (the cowbell's second bar), fill on the clap, breath at bar 8
Why it works: slower and darker; worn keys through tape set the mood and the cowbell answers itself across two bars.
"""
from tymbal import genres, moves
from tymbal.compose import chord_notes, midi, scale
from tymbal.core import mtof

pack = genres.get("phonk", style="memphis")
session = s = pack.session(bpm=130, seed=14, name="phonk_memphis")
s.section("loop", 12)

keys = pack.part(s, "keys")
for bar in range(0, 12, 2):
    keys.at(bar, chord_notes("F3", "m7", 0, 16, 0.6) + chord_notes("Db3", "maj7", 16, 16, 0.55))

call = [(0, 1, "F4", 0.9), (3, 1, "Ab4", 0.8), (6, 1, "C5", 0.85), (10, 1, "Ab4", 0.8)]
reply = moves.answer(call, scale("F4", "minor"), move=-1, end_on="F4")
notes = {midi(n[2]) for n in call + reply}
for p in notes:
    s.track(f"bell_{p}", "cowbell_phonk", level=-19.0, params={"f0": float(mtof(p))})
for bar in range(4, 12):
    for st, _, p, v in (call if bar % 2 == 0 else reply):
        s.tracks[f"bell_{midi(p)}"].hits([(st, v)], bars=[bar])

pack.drums(s, {"kick": ["x......x..x....."], "clap": ["........x......."]}, bars=range(12))
pack.drums(s, {"hat": [moves.vary("x.x.x.x.x.x.x.x.", 0.25, seed=b) for b in range(4)]}, bars=range(12))
moves.fill(s.tracks["clap"], 7, kind="flam")
bass = pack.part(s, "bass", preset="bass_808")
bass.at(0, [(0, 7, "F1", 1.0), (10, 5, "Db1", 0.9)], repeat=12)
moves.breath(s, 8, steps=1)
