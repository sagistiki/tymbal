"""Solo piano, lullaby. Run: python -m tymbal render solo_piano_lullaby.py

Key: F major (F, Bb, C, Dm)
Tempo: 60 (in three)
Form: tune 8, tune again an octave lower 8, 16 bars of 3/4
Moves: humanize_notes, answer (the second half of the tune), the depth macro for the low repeat
Why it works: a simple tune in three over one bass note and a soft chord per bar, played gently (velocity 0.4 to 0.6); the repeat is lower and darker, like falling asleep.
"""
from tymbal import genres, moves
from tymbal.compose import chord, humanize_notes, midi, scale
from tymbal.session import Session

pack = genres.get("solo_piano", style="lullaby")
session = s = Session(bpm=60, seed=6, name="solo_piano_lullaby", target_lufs=-19.0, glue=False, beats_per_bar=3)
s.section("tune", 8)
s.section("low", 8)
prog = [("F2", "maj"), ("Bb2", "maj"), ("C3", "maj"), ("F2", "maj"), ("D2", "m"), ("Bb2", "maj"), ("C3", "maj"), ("F2", "maj")]

low = s.track("left", "piano", level=-19.0, fx=[("room", {"mix": 0.18})], macros={"depth": 0.6})
for bar in range(16):
    root, q = prog[bar % 8]
    c = chord(root, q)
    low.at(bar, humanize_notes([(0, 11, c[0], 0.5), (4, 7, c[1] + 12, 0.4), (8, 3, c[2] + 12, 0.4)], seed=bar))

tune = [(0, 4, "A4", 0.55), (4, 4, "C5", 0.5), (8, 4, "A4", 0.45)]
sc = scale("F4", "major", octaves=2)
top = s.track("right", "piano", level=-17.0, fx=[("room", {"mix": 0.18})], macros={"bright": 0.3})
for bar in range(0, 16, 2):
    down = -12 if bar >= 8 else 0
    phrase = [(a, b, midi(p) + down, v) for a, b, p, v in tune]
    top.at(bar, humanize_notes(phrase, seed=40 + bar))
    top.at(bar + 1, humanize_notes(moves.answer(phrase, sc, move=-1, end_on=65 + down), seed=50 + bar))
