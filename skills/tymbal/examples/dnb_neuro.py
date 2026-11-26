"""Drum and bass, neuro style. Run: python -m tymbal render dnb_neuro.py

Key: G minor (one root)
Tempo: 172
Form: drop 16, the bass changes every half bar
Moves: bounce and chop (the drums re-ordered every bar), answer (the bass's second half), breath at bar 8
Why it works: tight dry drums chopped from their own bounce, and a growl that changes its vowel and rhythm every half bar so it talks.
"""
from tymbal import genres, moves
from tymbal.compose import scale

pack = genres.get("dnb", style="neuro")
session = s = pack.session(bpm=172, seed=4, name="dnb_neuro")
s.section("drop", 16)

pack.drums(s, {"kick": ["x.........x....."], "snare": ["....x.......x..."], "hat": ["x.x.x.x.x.x.x.x."]}, bars=[0, 1])
brk = s.bounce(["kick", "snare", "hat"], bars=2)
chops = s.track("break", brk.slice(32), level=-13.0, bus="drums")
orders = [[0, 2, 4, 6, 8, 10, 12, 14], [0, 2, 4, 5, 8, 10, 12, 13], [0, 3, 4, 6, 8, 11, 12, 15], [0, 2, 4, 6, 24, 26, 28, 30]]
for bar in range(16):
    order = orders[bar % 4]
    chops.chops(bar, [(i * 2, sl) for i, sl in enumerate(order)])

call = [(0, 2, "G1", 1.0), (3, 1, "G1", 0.7), (4, 3, "Bb1", 0.9), (8, 2, "G1", 1.0), (11, 1, "D2", 0.8)]
reply = moves.answer(call, scale("G1", "minor"), move=1, end_on="G1")
bass = pack.part(s, "bass")
for bar in range(0, 16, 2):
    bass.at(bar, call)
    bass.at(bar + 1, reply)
moves.breath(s, 8, steps=2)
