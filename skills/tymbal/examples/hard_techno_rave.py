"""Hard techno, rave style. Run: python -m tymbal render hard_techno_rave.py

Key: A minor
Tempo: 150
Form: build 8 with a hoover riff, drop 8, 16 bars
Moves: halftime in the build, riser_into, breath before the drop, vary on the hats, answer (the hoover's second phrase)
Why it works: the half-time build makes the four-on-the-floor drop feel twice as fast; the hoover riff is three notes, answered one degree lower the second time.
"""
from tymbal import genres, moves
from tymbal.compose import scale

pack = genres.get("hard_techno", style="rave")
session = s = pack.session(bpm=150, seed=33, name="hard_techno_rave")
s.section("build", 8)
s.section("drop", 8)

pack.drums(s, {"kick": [moves.halftime("x...x...x...x...")]}, bars=range(0, 6))
pack.drums(s, {"kick": ["x...x...x...x..."]}, bars=range(8, 16))
pack.drums(s, {"hat": [moves.vary("x.x.x.x.x.x.x.x.", 0.25, seed=b) for b in range(4)]}, bars=range(0, 16))
pack.drums(s, {"clap": ["....x.......x..."], "open_hat": ["..x...x...x...x."]}, bars=range(8, 16))

call = [(0, 3, "A3", 1.0), (3, 3, "C4", 0.9), (6, 6, "E4", 0.95)]
reply = moves.answer(call, scale("A3", "minor"), move=-1, end_on="A3")
lead = pack.part(s, "lead")
for bar in range(0, 16, 2):
    lead.at(bar, call)
    lead.at(bar + 1, reply)

bass = pack.part(s, "bass", preset="bass_sub_moog")
bass.at("drop", [(2, 2, "A1", 1.0), (6, 2, "A1", 0.8), (10, 2, "A1", 0.9), (14, 2, "C2", 0.8)], repeat=8)

moves.riser_into(s, 8, preset="riser_hard", seconds=s.bar * 2)
s.track("impact", "cine_impact", level=-17.0).hit_at(s.at(8))
moves.breath(s, 8, steps=2, spare=("riser_8", "impact"))
