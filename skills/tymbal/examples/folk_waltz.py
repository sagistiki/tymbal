"""Acoustic folk waltz. Run: python -m tymbal render folk_waltz.py

Key: E minor (Em, C, D, B7)
Tempo: 112 (in three)
Form: 8 bars of 3/4 with a clarinet tune, 4 bars with a frame drum, 12 bars
Moves: humanize_notes, answer (the clarinet's second phrase), riser is not used: a waltz breathes, a breath (silence) before the last phrase
Why it works: bass on one, chord on two and three, the clarinet's tune answers itself; the last phrase comes after a beat of silence.
"""
from tymbal import moves
from tymbal.compose import chord, humanize_notes, midi, scale
from tymbal.session import Session

session = s = Session(bpm=112, seed=17, name="folk_waltz", target_lufs=-16.0, beats_per_bar=3)
s.section("tune", 8)
s.section("end", 4)
prog = [("E3", "m"), ("C3", "maj"), ("D3", "maj"), ("B2", "7")]

gtr = s.track("guitar", "guitar_steel", level=-16.0, fx=[("room", {"mix": 0.15})])
bass = s.track("bass", "bass_upright", level=-18.0)
for bar in range(12):
    c = chord(*prog[bar % 4])
    bass.at(bar, [(0, 3, c[0] - 12, 0.85)])
    gtr.at(bar, humanize_notes([(4 + i * 0.1, 3, m, 0.55) for i, m in enumerate(c[1:] + [c[0] + 12])] +
                               [(8 + i * 0.1, 3, m, 0.5) for i, m in enumerate(c[1:] + [c[0] + 12])], seed=bar))

tune = [(0, 4, "B4", 0.7), (4, 4, "G4", 0.6), (8, 4, "E4", 0.65)]
cl = s.track("clarinet", "clarinet", level=-19.0, fx=[("room", {"mix": 0.2})])
sc = scale("E4", "minor", octaves=2)
for bar in range(0, 12, 2):
    lift = 2 if bar in (4, 10) else 0
    phrase = [(a, b, midi(p) + lift, v) for a, b, p, v in tune]
    cl.at(bar, humanize_notes(phrase, seed=bar))
    cl.at(bar + 1, humanize_notes(moves.answer(phrase, sc, move=1, end_on="E4" if bar >= 10 else None), seed=bar + 1))
s.track("frame", "frame_drum", level=-23.0, fx=[("room", {"mix": 0.2})]).hits([(0, 0.8), (8, 0.5)], bars=range(8, 12))
moves.breath(s, 10, steps=4)
