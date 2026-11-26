"""Dubstep, melodic style. Run: python -m tymbal render dubstep_melodic.py

Key: D minor (Dm, Bb, F, C)
Tempo: 145 (half time)
Form: lift 8 with supersaw chords, drop 8 with the reese carrying the chords' roots, 16 bars
Moves: sweep on the supersaw over the lift, breath before the drop, answer (the lead's second phrase), riser_into
Why it works: the chords and the melody are set up before the drop, so the drop's bass notes are heard as that progression.
"""
from tymbal import genres, moves
from tymbal.compose import chord_notes, scale

pack = genres.get("dubstep", style="melodic")
session = s = pack.session(bpm=145, seed=19, name="dubstep_melodic")
s.section("lift", 8)
s.section("drop", 8)
prog = [("D3", "m"), ("Bb2", "maj"), ("F3", "maj"), ("C3", "maj")]

saws = pack.part(s, "lead", name="chords")
for i, (root, q) in enumerate(prog * 2):
    saws.at(i * 2, chord_notes(root, q, 0, 32, 0.7))
moves.sweep(saws, start=0.0, time=s.at("drop"), f_from=500.0, f_to=14000.0)

call = [(0, 4, "A4", 0.9), (4, 4, "F4", 0.8), (8, 8, "D5", 0.95)]
lead = pack.part(s, "lead", name="melody", preset="lead_80s_sync")
lead.at(0, call, repeat=2, every=4)
lead.at(2, moves.answer(call, scale("D4", "minor"), move=-1, end_on="D5"), repeat=2, every=4)

pack.drums(s, {"kick": ["x.......x......."], "hat": ["..x...x...x...x."]}, bars=range(4, 8))
pack.drums(s, {"kick": [moves.halftime("x.........x.....")], "snare": [moves.halftime("....x.......x...")], "hat": ["x.x.x.x.x.x.x.x."]}, bars=range(8, 16))
bass = pack.part(s, "bass")
for i, (root, _) in enumerate(prog):
    r = root.replace("3", "1").replace("2", "1")
    bass.at(8 + i * 2, [(0, 3, r, 1.0), (4, 2, r, 0.8), (8, 6, r, 0.9), (16, 3, r, 1.0), (24, 6, r, 0.85)])

moves.riser_into(s, 8, preset="riser_hard", seconds=s.bar * 2)
moves.breath(s, 8, steps=1, spare=("riser_8",))
