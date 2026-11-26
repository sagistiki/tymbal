"""Ambient with a cello. Run: python -m tymbal render ambient_cello.py

Key: B minor (Bm, G, Em)
Tempo: 56
Form: 8 bars: the section holds, the cello sings a slow line from bar 2, a frame drum every other bar like a heartbeat
Moves: humanize_notes, answer (the cello's second phrase), gain swell on the section, sweep closing at the end
Why it works: a low, slow cello line over a held section with no pulse but a soft frame drum, everything in one big hall.
"""
from tymbal import genres, moves
from tymbal.compose import chord_notes, humanize_notes, scale

pack = genres.get("ambient")
session = s = pack.session(bpm=56, seed=41, name="ambient_cello")
s.section("hold", 8)

section = pack.part(s, "pad")
for i, (root, q) in enumerate([("B2", "m"), ("G2", "maj"), ("E2", "m"), ("B2", "m")]):
    section.at(i * 2, chord_notes(root, q, 0, 34, 0.5))
section.gain([(0, -10.0), (s.at(3), 0.0), (s.at(7), -2.0), (s.at(8), -12.0)])
moves.sweep(section, start=s.at(6), time=s.bar * 2, f_from=6000.0, f_to=700.0)

call = [(0, 8, "F#3", 0.6), (8, 4, "E3", 0.5), (12, 12, "D3", 0.55)]
reply = moves.answer(call, scale("B2", "minor", octaves=2), move=1, end_on="B2")
cello = pack.part(s, "lead", preset="cello")
cello.at(2, humanize_notes(call, time=0.4, vel=0.08, seed=1))
cello.at(4, humanize_notes(reply, time=0.4, vel=0.08, seed=2))
cello.at(6, humanize_notes(call[:2], time=0.4, vel=0.08, seed=3))
pack.drums(s, {"frame": ["x..............."]}, bars=range(0, 8, 2))
