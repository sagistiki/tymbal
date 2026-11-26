"""Jazz ballad. Run: python -m tymbal render jazz_bossa_ballad.py

Key: Bb major (Bbmaj7, G7b9, Cm9, F13)
Tempo: 72
Form: 6 bars: brushes swish, bass on 1 and 3, the piano's rootless voicings, a flute melody
Moves: humanize_notes, answer (the flute), a breath before the last bar, the bright macro down on the piano
Why it works: a slow tempo leaves room for each voicing to ring; rootless chords (3rd, 5th or 13th, 7th, 9th) keep the bass part clear.
"""
from tymbal import genres, moves
from tymbal.compose import humanize_notes, scale

pack = genres.get("jazz_bossa")
session = s = pack.session(bpm=72, seed=19, name="jazz_bossa_ballad")
s.section("ballad", 6)
voicings = [(46, [62, 69, 72, 74]), (43, [59, 65, 68, 76]), (48, [63, 70, 72, 74]), (41, [63, 69, 70, 74])]

piano = pack.part(s, "piano", macros={"bright": 0.3})
bass = pack.part(s, "bass")
for bar in range(6):
    root, v = voicings[bar % 4]
    piano.at(bar, humanize_notes([(2, 12, m, 0.5) for m in v], time=0.1, seed=bar))
    bass.at(bar, [(0, 7, root - 12, 0.8), (8, 7, root - 5, 0.7)])

pack.drums(s, {"brush": ["x.......x.......", "x.......x.....o."]}, bars=range(6))
call = [(0, 6, "D5", 0.55), (6, 2, "C5", 0.45), (8, 8, "F5", 0.6)]
fl = pack.part(s, "lead", preset="flute")
fl.at(0, humanize_notes(call, seed=1))
fl.at(1, humanize_notes(moves.answer(call, scale("Bb4", "major", octaves=2), move=-1), seed=2))
fl.at(3, humanize_notes(call, seed=3))
fl.at(4, humanize_notes(moves.answer(call, scale("Bb4", "major", octaves=2), move=-2, end_on="D5"), seed=4))
moves.breath(s, 5, steps=2)
