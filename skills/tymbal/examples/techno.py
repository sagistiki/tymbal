"""Techno, 132 BPM, F minor, 16 bars built by layers. Run: python -m tymbal render techno.py"""
from tymbal import genres
from tymbal.compose import chord

pack = genres.get("techno")
session = s = pack.session(seed=9, name="techno")
s.section("intro", 4)
s.section("build", 4)
s.section("main", 8)
ALL, FROM_BUILD, MAIN = range(16), range(4, 16), range(8, 16)

pack.drums(s, {"kick": ["x...x...x...x..."], "hat": ["oxoxoxoxoxoxoxox"]}, bars=ALL)
pack.drums(s, {"conga": ["...x......x.....", "...x.........x.."], "tom": ["................", "......x........."]}, bars=ALL)
pack.drums(s, {"open_hat": ["..x...x...x...x."], "clap": ["....x.......x..."]}, bars=FROM_BUILD)
pack.drums(s, {"shaker": ["x.xxx.xxx.xxx.xx"], "rim": ["..........x.....", ".......x......x."]}, bars=MAIN)

# the stab: a bare minor triad with the octave, hard and short, two or three off-beat hits a bar
stab = pack.part(s, "stab")
fm = chord("F3", "m") + [65]
rhythms = [[(3, 0.95), (11, 0.8)], [(3, 0.95), (11, 0.8), (14, 0.7)], [(3, 0.95), (6, 0.6), (11, 0.85)], [(3, 0.95), (11, 0.8), (13, 0.6), (14, 0.75)]]
for i, bar in enumerate(FROM_BUILD):
    stab.at(bar, [(st, 1.6, m, v) for st, v in rhythms[i % 4] for m in fm])
stab.gain([(0, -6.0), (s.at("main"), 0.0)])                  # it creeps in during the build

# acid line: six pitches, slides and accents, the same bar for the whole section
acid = pack.part(s, "bass", name="acid")
line = [(0, 1, "F2", 1.0), (1, 1, "F2", 0.6), (3, 1, "F3", 0.9), (5, 1, "Eb3", 0.7, True), (6, 1, "F2", 0.9), (8, 1, "Ab2", 1.0),
        (10, 1, "F2", 0.6), (11, 1.2, "F3", 0.95, True), (13, 1, "C3", 0.7), (14, 1, "Eb3", 0.9), (15, 1, "F2", 0.6)]
acid.at("main", line, repeat=8)
acid.gain([(s.at("main"), -8.0), (s.at("main", 64), 0.0)])   # opens up over four bars

pad = pack.part(s, "pad")
pad.at("main", [(0, 8 * 16, m, 0.6) for m in chord("F3", "m7")])

# riser into the main section, and an impact on its first beat
s.track("riser", "cine_riser", level=-22.0).hits([(0, 1.0)], bars=[8], late=-4.0)
s.track("impact", "cine_impact", level=-19.0).hits([(0, 1.0)], bars=[8])
