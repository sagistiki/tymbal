"""Bossa nova. Run: python -m tymbal render jazz_bossa.py

Key: C major (Cmaj7, A7, Dm9, G7, a tritone turnaround Db7)
Tempo: 126
Form: 8 bars: guitar and bass, the clarinet tune from bar 2
Moves: humanize_notes, the bossa clave on the rim, answer (the tune's second phrase), a turnaround in bar 8
Why it works: the guitar's thumb plays the bass on 1 and 3 while the fingers comb the chord on the syncopated eighths; the rim's clave ties it together.
"""
from tymbal import genres, moves
from tymbal.compose import chord, humanize_notes, scale

pack = genres.get("jazz_bossa", style="bossa")
session = s = pack.session(bpm=126, seed=8, name="jazz_bossa")
s.section("song", 8)
prog = [("C3", "maj7"), ("C3", "maj7"), ("A2", "7"), ("A2", "7"), ("D3", "m9"), ("G2", "7"), ("C3", "maj7"), ("Db3", "7")]

gtr = pack.part(s, "guitar")
bass = pack.part(s, "bass")
for bar, (root, q) in enumerate(prog):
    c = chord(root, q)
    upper = [m + 12 for m in c[1:4]]
    hits = [(0, 3, c[0], 0.7)] + [(st, 2, m, 0.5) for st in (3, 6, 10, 13) for m in upper] + [(8, 3, c[0] + 7, 0.6)]
    gtr.at(bar, humanize_notes(hits, time=0.05, vel=0.1, seed=bar))
    bass.at(bar, [(0, 5, c[0] - 12, 0.85), (6, 2, c[0] - 5, 0.7), (8, 6, c[0] - 12, 0.8)])

pack.drums(s, {"rim": ["x..x..x...x..x..", "..x..x...x..x..."], "shaker": ["x.xxx.xxx.xxx.xx"]}, bars=range(8))
call = [(0, 4, "E5", 0.65), (4, 2, "D5", 0.55), (6, 6, "G4", 0.6)]
reply = moves.answer(call, scale("C4", "major", octaves=2), move=-1, end_on="E4")
cl = pack.part(s, "lead")
for bar in (2, 4, 6):
    cl.at(bar, humanize_notes(call, seed=bar))
    cl.at(bar + 1, humanize_notes(reply, seed=bar + 1))
