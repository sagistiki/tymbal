"""Solo piano, neo-classical style. Run: python -m tymbal render solo_piano.py

Key: A minor (Am, F, C, G)
Tempo: 66
Form: a 4 (left hand alone), b 4 (melody enters), a' 3 (melody an octave up), coda 1, 12 bars
Moves: answer (each melody phrase is answered a degree lower), humanize_notes on both hands, the depth macro on the left hand
Why it works: a repeating left-hand arpeggio carries the harmony while a slow melody rises to its peak in the third phrase; velocity, not volume, shapes it.
"""
from tymbal import genres, moves
from tymbal.compose import chord, humanize_notes, midi, scale

pack = genres.get("solo_piano", style="neo_classical")
session = s = pack.session(bpm=66, seed=2, name="solo_piano")
s.section("a", 4)
s.section("b", 4)
s.section("a2", 3)
s.section("coda", 1)
prog = [("A2", "m"), ("F2", "maj"), ("C3", "maj"), ("G2", "maj")]

left = pack.part(s, "piano_low", name="left")
for bar in range(11):
    root, q = prog[bar % 4]
    notes = chord(root, q) + [chord(root, q)[1] + 12]
    arp = [(i * 2, 3, notes[k], 0.5 + 0.1 * (i % 4 == 0)) for i, k in enumerate([0, 1, 2, 3, 2, 1, 2, 3])]
    left.at(bar, humanize_notes(arp, seed=bar))
left.at(11, [(0, 16, "A2", 0.55), (0, 16, "E3", 0.5), (0, 16, "C4", 0.5)])

call = [(0, 6, "E5", 0.7), (6, 2, "D5", 0.55), (8, 8, "C5", 0.65)]
sc = scale("A4", "minor", octaves=2)
right = pack.part(s, "piano", name="right")
for k, bar in enumerate(range(4, 11, 2)):
    lift = 12 if bar >= 8 else 0
    phrase = [(st, ln, midi(p) + lift, v + 0.1 * (bar >= 8)) for st, ln, p, v in call]
    right.at(bar, humanize_notes(phrase, seed=10 + k))
    right.at(bar + 1, humanize_notes(moves.answer(phrase, sc, move=-1, end_on=69 + lift if bar < 10 else 72 + lift), seed=20 + k))
