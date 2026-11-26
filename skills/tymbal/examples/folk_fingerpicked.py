"""Acoustic folk, fingerpicked. Run: python -m tymbal render folk_fingerpicked.py

Key: D major (D, A/C#, Bm, G)
Tempo: 84
Form: 8 bars of Travis picking, the bass enters at bar 4
Moves: humanize_notes, vary (which treble string the fingers pick), answer is not needed: the picking is the tune
Why it works: the thumb alternates between two bass strings on every beat while the fingers pick off-beat treble notes, so one guitar sounds like two parts.
"""
from tymbal import genres, moves
from tymbal.compose import chord, humanize_notes

pack = genres.get("folk", style="fingerpicked")
session = s = pack.session(bpm=84, seed=13, name="folk_fingerpicked")
s.section("pick", 8)
shapes = {"D": ([50, 57], [62, 66, 69]), "A": ([49, 57], [61, 64, 69]), "Bm": ([47, 54], [62, 66, 71]), "G": ([43, 50], [59, 62, 67])}
order = ["D", "A", "Bm", "G"]

gtr = pack.part(s, "picked")
for bar in range(8):
    bass2, treble = shapes[order[bar % 4]]
    pick = moves.vary("..x...x...x...x.", 0.25, seed=bar, keep=())
    notes = [(st, 6, bass2[(st // 4) % 2], 0.75) for st in (0, 4, 8, 12)]
    notes += [(i, 3, treble[(i // 2) % 3], 0.55) for i, c in enumerate(pick) if c in "xXo"]
    gtr.at(bar, humanize_notes(notes, time=0.05, vel=0.1, seed=bar))

bass = pack.part(s, "bass")
for bar in range(4, 8):
    r = shapes[order[bar % 4]][0][0] - 12
    bass.at(bar, [(0, 7, r, 0.85), (8, 7, r + 7, 0.75)])
