"""Hard techno, industrial style. Run: python -m tymbal render hard_techno.py

Key: E minor
Tempo: 142
Form: intro 4, build 4, drop 8 (with a breath before it), 20 bars
Moves: vary (the ride changes every bar), breath before the drop, riser_into, sweep on the noise bed, fill on the clap
Why it works: the kick never stops and something changes every 4 bars; the drop lands after a sixteenth of silence and a riser, and the noise bed opens as the stab arrives.
"""
from tymbal import genres, moves
from tymbal.compose import chord

pack = genres.get("hard_techno", style="industrial")
session = s = pack.session(bpm=142, seed=21, name="hard_techno")
s.section("intro", 4)
s.section("build", 4)
s.section("drop", 8)
s.section("tail", 4)
ALL, BUILD, DROP = range(20), range(4, 20), range(8, 16)

pack.drums(s, {"kick": ["x...x...x...x..."]}, bars=ALL)
pack.drums(s, {"hat": [moves.vary("..x...x...x...x.", 0.3, seed=b) for b in range(4)]}, bars=BUILD)
pack.drums(s, {"ride": ["x.x.x.x.x.x.x.x."], "clap": ["....x.......x..."]}, bars=DROP)
moves.fill(s.tracks["clap"], 15, kind="stutter")

noise = pack.part(s, "texture")
noise.notes([(0.0, s.at(16), 40, 0.7)])
moves.sweep(noise, start=0.0, time=s.at("drop"), f_from=300.0, f_to=9000.0)

stab = pack.part(s, "stab")
em = chord("E3", "m") + [64]
for i, bar in enumerate(DROP):
    hits = [(2, 0.95), (10, 0.85)] if i % 2 == 0 else [(2, 0.95), (7, 0.6), (10, 0.85)]
    stab.at(bar, [(st, 1.2, m, v) for st, v in hits for m in em])

bass = pack.part(s, "bass")
bass.at("drop", [(2, 1, "E1", 1.0), (6, 1, "E1", 0.8), (10, 1, "E1", 0.9), (14, 1, "G1", 0.8, True)], repeat=8)

moves.riser_into(s, 8, preset="riser_hard", seconds=s.bar * 2)
s.track("impact", "cine_impact", level=-17.0).hit_at(s.at(8))
moves.breath(s, 8, steps=1, spare=("riser_8", "impact"))
