"""Ambient with piano. Run: python -m tymbal render ambient_piano.py

Key: Eb major (Ebmaj9, Cm11, Abmaj7)
Tempo: 68
Form: 10 bars: three chords, each held 3 bars over a pedal, one bar of the piano alone
Moves: humanize_notes (wide), answer (the piano's second phrase), sweep on the pad, a long delay on the piano
Why it works: sparse piano notes ring into a dotted-quarter delay and a cathedral, the pad crossfades its three chords, and nothing in it is on the beat.
"""
from tymbal import genres, moves
from tymbal.compose import chord_notes, humanize_notes, scale

pack = genres.get("ambient", style="piano")
session = s = pack.session(bpm=68, seed=31, name="ambient_piano")
s.section("float", 10)

pad = pack.part(s, "pad", preset="pad_sub_strings")
for i, (root, q) in enumerate([("Eb3", "maj9"), ("C3", "m9"), ("Ab2", "maj7")]):
    pad.at(i * 3, chord_notes(root, q, 0, 16 * 3 + 6, 0.5))
moves.sweep(pad, start=0.0, time=s.at(5), f_from=500.0, f_to=5000.0)

call = [(2, 6, "G5", 0.55), (10, 10, "Bb5", 0.5)]
reply = moves.answer(call, scale("Eb5", "major"), move=-2, end_on="Eb5")
keys = pack.part(s, "keys")
for k, bar in enumerate((0, 3, 6)):
    keys.at(bar, humanize_notes(call, time=0.8, vel=0.1, seed=k))
    keys.at(bar + 1, humanize_notes(reply, time=0.8, vel=0.1, seed=10 + k))
keys.at(9, [(0, 16, "Eb4", 0.45), (3, 13, "Bb4", 0.4)])
