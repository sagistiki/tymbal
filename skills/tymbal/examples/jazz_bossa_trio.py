"""Jazz trio, swing. Run: python -m tymbal render jazz_bossa_trio.py

Key: F major (a ii-V-I in F, then in D minor: Gm7 C7 Fmaj7 Fmaj7, Em7b5 A7 Dm7 G7)
Tempo: 148
Form: 8 bars, walking bass, brushes, the piano comping and then a short line
Moves: humanize_notes, vary (the comping rhythm each bar), answer (the piano line), fill on the brushes at bar 8
Why it works: the walking bass outlines every chord with a chromatic approach note into the next; the piano comps off the beat and the line ends on a chord's third.
"""
from tymbal import genres, moves
from tymbal.compose import chord, humanize_notes, scale

pack = genres.get("jazz_bossa", style="trio_swing")
session = s = pack.session(bpm=148, seed=3, name="jazz_bossa_trio")
s.section("chorus", 8)
prog = [("G2", "m7"), ("C3", "7"), ("F2", "maj7"), ("F2", "maj7"), ("E2", "m7"), ("A2", "7"), ("D2", "m7"), ("G2", "7")]

bass = pack.part(s, "bass")
for bar, (root, q) in enumerate(prog):
    c = chord(root, q)
    nxt = chord(*prog[(bar + 1) % 8])[0]
    walk = [c[0], c[1], c[2], nxt - 1 if bar % 2 else nxt + 1]
    bass.at(bar, [(i * 4, 3.6, m - 12, 0.8 + 0.05 * (i == 0)) for i, m in enumerate(walk)])

piano = pack.part(s, "piano")
for bar, (root, q) in enumerate(prog):
    c = [m + 12 for m in chord(root, q)[1:]]
    comp = moves.vary("...x.....x......", 0.4, seed=bar, keep=())
    piano.at(bar, humanize_notes([(i, 2, m, 0.55) for i, ch in enumerate(comp) if ch in "xXo" for m in c], seed=bar))
line = [(0, 2, "A4", 0.6), (2, 2, "C5", 0.55), (4, 2, "E5", 0.6), (6, 4, "D5", 0.6)]
piano.at(4, humanize_notes(line, seed=40))
piano.at(5, humanize_notes(moves.answer(line, scale("D4", "minor", octaves=2), move=-1, end_on="F4"), seed=41))

pack.drums(s, {"brush": ["x...x...x...x...", "x...x...x...x.x."], "ride": ["x..xx..xx..xx..x"]}, bars=range(8))
moves.fill(s.tracks["brush"], 7, kind="triplet")
