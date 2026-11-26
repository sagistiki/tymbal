"""Acoustic folk, strummed. Run: python -m tymbal render folk.py

Key: G major (G, D, Em, C)
Tempo: 104
Form: verse 4, chorus 4 (tambourine and a flute answer), 8 bars
Moves: humanize_notes on the strums, strum (chord_notes with strum), vary on the cajon, answer (the flute)
Why it works: down strums on the beats and lighter up strums between them, each strum spread across the strings; the chorus only adds the tambourine and a two-note flute answer.
"""
from tymbal import genres, moves
from tymbal.compose import chord, humanize_notes, scale

pack = genres.get("folk", style="strummed")
session = s = pack.session(bpm=104, seed=5, name="folk")
s.section("verse", 4)
s.section("chorus", 4)
prog = [("G3", "maj"), ("D3", "maj"), ("E3", "m"), ("C3", "maj")]

gtr = pack.part(s, "guitar")
for bar in range(8):
    notes = chord(*prog[bar % 4]) + [chord(*prog[bar % 4])[0] + 12]
    strums = []
    for st, v, up in ((0, 0.85, False), (4, 0.75, False), (6, 0.5, True), (8, 0.8, False), (10, 0.5, True), (12, 0.75, False), (14, 0.5, True)):
        order = notes[::-1] if up else notes
        strums += [(st + i * 0.12, 3.5, m, v * (0.9 if up else 1.0)) for i, m in enumerate(order)]
    gtr.at(bar, humanize_notes(strums, time=0.06, vel=0.08, seed=bar))

bass = pack.part(s, "bass")
for bar in range(8):
    r = chord(*prog[bar % 4])[0] - 24
    bass.at(bar, [(0, 6, r, 0.9), (8, 6, r + 7, 0.8)])
pack.drums(s, {"cajon": [moves.vary("x.......x.......", 0.2, seed=b) for b in range(4)], "slap": ["....x.......x..."]}, bars=range(8))
pack.drums(s, {"tambourine": ["..x...x...x...x."]}, bars=range(4, 8))

call = [(4, 2, "B4", 0.7), (6, 6, "D5", 0.75)]
flute = pack.part(s, "lead")
for bar in (4, 6):
    flute.at(bar, call)
    flute.at(bar + 1, moves.answer(call, scale("G4", "major"), move=-1, end_on="G4"))
