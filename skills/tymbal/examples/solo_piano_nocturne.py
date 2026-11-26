"""Solo piano, a slow nocturne in a major key. Run: python -m tymbal render solo_piano_nocturne.py

Key: Db major (Db, Bbm, Gb, Ab7)
Tempo: 72
Form: 8 bars, broken chords in the left hand, a singing line that peaks at bar 6, one held final chord
Moves: humanize_notes, answer, the length macro (more pedal) for the final chord
Why it works: wide left-hand spreads (root, fifth, tenth) give the sound room; the melody's peak is late, so the last two bars can settle.
"""
from tymbal import genres, moves
from tymbal.compose import humanize_notes, midi, scale

pack = genres.get("solo_piano")
session = s = pack.session(bpm=72, seed=9, name="solo_piano_nocturne")
s.section("song", 8)
spreads = [("Db2", "Ab2", "F3"), ("Bb1", "F2", "Db3"), ("Gb1", "Db2", "Bb2"), ("Ab1", "Eb2", "C3")]

left = pack.part(s, "piano_low", name="left")
for bar in range(7):
    a, b, c = spreads[bar % 4]
    left.at(bar, humanize_notes([(0, 7, a, 0.55), (4, 6, b, 0.45), (8, 7, c, 0.5), (12, 4, b, 0.42)], seed=bar))
s.track("final", "piano", level=-17.0, fx=[("room", {"mix": 0.2})], macros={"length": 0.85}).at(
    7, [(0, 16, p, 0.55) for p in ("Db2", "Ab2", "F3", "Ab3", "Db4")])

line = [(0, 6, "F4", 0.6), (6, 2, "Gb4", 0.5), (8, 8, "Ab4", 0.65)]
sc = scale("Db4", "major", octaves=2)
right = pack.part(s, "piano", name="right")
peaks = [0, 2, 4, 3]
for k, bar in enumerate(range(0, 7, 2)):
    phrase = [(a, b, midi(p) + [0, 2, 5, 0][k], v + 0.05 * (k == 2)) for a, b, p, v in line]
    right.at(bar, humanize_notes(phrase, seed=60 + k))
    if bar + 1 < 7:
        right.at(bar + 1, humanize_notes(moves.answer(phrase, sc, move=-1), seed=70 + k))
