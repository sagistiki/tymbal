"""Dark techno DJ-set intro. 136 BPM, G minor, 17 bars = exactly 30.0 s.

Form: outside the room (4 bars, muffled kick + drone) -> the door opens (4 bars, full kick, stab creeping in,
one beat of silence under a riser) -> main (8 bars, open hat + acid, clap and shaker for the last four)
-> one landing bar (kick + impact + one stab, ringing out) where the first record comes in.

Run: python -m tymbal render dark_intro.py --out .
"""
from tymbal import genres

pack = genres.get("techno")
session = s = pack.session(bpm=136, seed=41, name="dark_intro")
s.end_fade = 0.5                                   # the landing hit rings; a longer fade than the default
s.section("outside", 4)
s.section("door", 4)
s.section("main", 8)
s.section("land", 1)
OUTSIDE, DOOR, MAIN, LAST4, LAND = range(0, 4), range(4, 8), range(8, 16), range(12, 16), 16

# ---- drums
# The kick is there from bar 0, but heard through a wall: the same kick, low-passed, 5.5 dB down.
far = s.track("kick_far", "kick_techno_v2", level=-19.0, bus="drums", fx=[("lowpass", {"fc": 150, "order": 4})])
far.hits([(0, 1.0), (4, 1.0), (8, 1.0), (12, 1.0)], bars=OUTSIDE)

pack.drums(s, {"kick": ["x...x...x...x..."]}, bars=[4, 5, 6])
pack.drums(s, {"kick": ["x...x...x......."]}, bars=[7])               # the last beat before the main section is empty
pack.drums(s, {"kick": ["x...x...x...x..."]}, bars=MAIN)
pack.drums(s, {"kick": ["x..............."]}, bars=[LAND])

pack.drums(s, {"hat": ["..o...o...o...o."]}, bars=[2, 3])              # a ghost of the off-beat before it arrives
pack.drums(s, {"hat": ["oxoxoxoxoxoxoxox"]}, bars=[4, 5, 6])
pack.drums(s, {"hat": ["oxoxoxoxoxox...."]}, bars=[7])
pack.drums(s, {"hat": ["oxoxoxoxoxoxoxox"]}, bars=MAIN)
pack.drums(s, {"open_hat": ["..x...x...x...x."]}, bars=MAIN)

# percussion in odd places, through the pack's delay; never on a beat, never where the stab hits
pack.drums(s, {"tom": [".........x......", "...x.....x......"]}, bars=[0, 1, 2, 3, 4, 5, 6])
pack.drums(s, {"conga": [".....x..........", ".....x.....x...."]}, bars=[4, 5, 6])
pack.drums(s, {"conga": [".....x..........", ".....x.....x...."]}, bars=MAIN)

s.tracks["tom"].pan, s.tracks["conga"].pan = -0.35, 0.35            # percussion low and wide, as a pair

# the last layer in: a single clap on beat four and a shaker on the back half of every beat
pack.drums(s, {"clap": ["............x...", "............x..o"], "shaker": ["..xx..xx..xx..xx"]}, bars=LAST4)

# ---- the stab: a bare fifth with the octave, three hits a bar spread 5-6-5 across the sixteen steps
# The first render had 0.7% of its energy in the presence band, under the pack's floor of 0.8%. The stab is where
# this mix's presence comes from, so it sits 1.5 dB over the pack's level and gets a bell at 3 kHz before its delay.
stab_fx = [tuple(c) for c in pack.palette["stab"]["fx"]]
stab_fx.insert(3, ("peak", {"f0": 3000, "q": 0.9, "gain_db": 5.0}))
stab = pack.part(s, "stab", level=-13.0, fx=stab_fx)
FIFTH = ["G3", "D4", "G4"]
MINOR = ["G3", "Bb3", "D4", "G4"]                  # the third arrives only in the last four bars
motif = [(2, 0.95), (7, 0.75), (13, 0.85)]
answer = [(2, 0.95), (7, 0.75), (10, 0.6), (13, 0.85)]
for bar in range(2, 16):
    if bar == 7:
        hits = [(2, 0.95), (7, 0.75)]              # leaves the empty beat empty
    else:
        hits = answer if bar % 4 == 3 else motif
    notes, length = (MINOR, 2.2) if bar in LAST4 else (FIFTH, 1.5)
    stab.at(bar, [(st, length, p, v) for st, v in hits for p in notes])
stab.at(LAND, [(0, 3.0, p, 1.0) for p in MINOR])
stab.gain([(0, -12.0), (s.at("door"), -8.0), (s.at("main") - 0.01, -3.0), (s.at("main"), 0.0)])

# ---- acid: six pitches around G with the flat second, slides and accents, the same bar for eight bars
acid = pack.part(s, "bass", name="acid", level=-17.5)
line = [(0, 1, "G2", 1.0), (2, 1, "G2", 0.6), (3, 1, "G3", 0.9), (5, 1, "Ab2", 0.7, True), (6, 1, "G2", 0.85),
        (7, 1, "D3", 0.7), (9, 1, "G2", 0.6), (10, 1.2, "Bb2", 1.0), (11, 1, "G2", 0.6), (13, 1, "F3", 0.9, True),
        (14, 1, "G3", 0.75), (15, 1, "Ab2", 0.65)]
acid.at("main", line, repeat=8)
acid.gain([(s.at("main"), -5.0), (s.at(12), 0.0)])                    # comes forward over four bars

# ---- the room before the kick: a low drone on the root and fifth, handing the low end to the kick
drone = s.track("drone", "cine_drone", level=-20.0, duck=("kick", 6.0), fx=[("highpass", {"fc": 90, "order": 2})])
drone.at(0, [(0, 8 * 16, "G2", 0.8), (0, 8 * 16, "D3", 0.6)])
drone.gain([(0, 0.0), (s.at("door"), 0.0), (s.at("main"), -9.0)])

# ---- section marks: a riser that ends on the main downbeat, an impact there and on the landing
s.track("riser", "cine_riser", level=-21.0).hits([(0, 1.0)], bars=[8], late=-4.0)
s.track("impact", "cine_impact", level=-21.0).hits([(0, 1.0)], bars=[8, LAND])
