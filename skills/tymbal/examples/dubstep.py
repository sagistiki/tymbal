"""Dubstep, riddim style. Run: python -m tymbal render dubstep.py

Key: F minor (root and fifth)
Tempo: 140 (half time)
Form: build 4, drop 8, 12 bars
Moves: halftime drums, riser_into the drop, breath of two sixteenths before it, fill (triplet) at the end of the build
Why it works: the build is four-on-the-floor and the drop is half time, so the drop feels heavier; the wobble repeats a one-bar figure with gaps the snare falls into.
"""
from tymbal import genres, moves

pack = genres.get("dubstep", style="riddim")
session = s = pack.session(bpm=140, seed=7, name="dubstep")
s.section("build", 4)
s.section("drop", 8)

pack.drums(s, {"kick": ["x...x...x...x..."], "hat": ["..x...x...x...x."]}, bars=range(4))
pack.drums(s, {"snare": ["....x.......x..."]}, bars=[2, 3])
moves.fill(s.tracks["snare"], 3, kind="triplet")
pack.drums(s, {"kick": [moves.halftime("x.........x.....")], "hat": ["x.x.x.x.x.x.x.x."]}, bars=range(4, 12))
pack.drums(s, {"snare": [moves.halftime("....x.......x...")]}, bars=range(4, 12))

wob = pack.part(s, "bass")
figure = [(0, 2, "F1", 1.0), (3, 1, "F1", 0.8), (4, 3, "C2", 0.9), (10, 2, "F1", 1.0), (13, 2, "Ab1", 0.85)]
wob.at("drop", figure, repeat=8)
sub = pack.part(s, "sub")
sub.at("drop", [(0, 7, "F1", 1.0), (10, 5, "F1", 0.9)], repeat=8)

moves.riser_into(s, 4, preset="riser_hard", seconds=s.bar * 2)
s.track("impact", "cine_impact", level=-16.0).hit_at(s.at(4))
moves.breath(s, 4, steps=2, spare=("riser_4", "impact"))
