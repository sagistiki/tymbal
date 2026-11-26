"""Hard techno, schranz style. Run: python -m tymbal render hard_techno_schranz.py

Key: D minor (one note)
Tempo: 154
Form: 16 bars of layers, one taken out at bar 12 and back at 14
Moves: vary on three percussion loops, fill (roll) every fourth bar, breath at bar 14
Why it works: schranz is loops on loops, so the interest is in which loop drops out and comes back; the kick and the distorted ride never stop.
"""
from tymbal import genres, moves

pack = genres.get("hard_techno", style="schranz")
session = s = pack.session(bpm=154, seed=5, name="hard_techno_schranz")
s.section("loop", 16)

pack.drums(s, {"kick": ["x...x...x...x..."], "ride": ["xxxxxxxxxxxxxxxx"]}, bars=range(16))
pack.drums(s, {"hat": [moves.vary("..x...x...x...xx", 0.35, seed=b) for b in range(8)]}, bars=range(16))
pack.drums(s, {"clap": [moves.vary("....x.......x...", 0.2, seed=b) for b in range(4)]}, bars=list(range(4, 12)) + [14, 15])
for bar in (3, 7, 11, 15):
    moves.fill(s.tracks["clap"], bar, kind="roll")

stab = pack.part(s, "stab", macros={"dirt": 1.0, "length": 0.1})
for bar in range(4, 16):
    stab.at(bar, [(st, 0.8, "D3", 0.9) for st in (3, 7, 11) if bar < 12 or bar >= 14])

noise = pack.part(s, "texture")
noise.notes([(0.0, s.at(16), 38, 0.8)])
moves.breath(s, 14, steps=1)
