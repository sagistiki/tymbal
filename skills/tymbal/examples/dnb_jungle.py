"""Drum and bass, jungle style. Run: python -m tymbal render dnb_jungle.py

Key: D minor
Tempo: 164
Form: 16 bars, a pitched-snare turnaround every 4 bars
Moves: bounce and chop with pitched slices, a rotated slice order every bar, riser_into the second half
Why it works: the break is ours, synthesised and then cut up the way jungle producers cut records: re-ordered every bar, the snare slice pitched up 5 and 7 semitones at the end of each phrase.
"""
from tymbal import genres, moves

pack = genres.get("dnb", style="jungle")
session = s = pack.session(bpm=164, seed=8, name="dnb_jungle")
s.section("roll", 16)

pack.drums(s, {"kick": ["x.....x...x....."], "snare": ["....x..o....x..o"], "hat": ["x.xxx.x.x.xxx.x."]}, bars=[0])
brk = s.bounce(["kick", "snare", "hat"], bars=1)
chops = s.track("break", brk.slice(16), level=-12.5, bus="drums")
for bar in range(16):
    if bar % 4 == 3:
        chops.chops(bar, [(0, 0), (2, 2), (4, 4), (6, 6), (8, 12, 1.0, 5), (10, 12, 0.9, 7), (12, 4, 1.0, 7), (14, 12, 1.0, 12)])
    else:
        order = [0, 2, 4, 6, 8, 10, 12, 14]                  # the eighth-note slices, rotated a little every bar
        rot = (bar * 3) % 8
        chops.chops(bar, [(i * 2, order[(i + rot) % 8] if i % 2 else order[i]) for i in range(8)])

sub = pack.part(s, "sub")
sub.at(0, [(0, 6, "D1", 1.0), (10, 6, "F1", 0.9)], repeat=16)
pad = pack.part(s, "pad")
pad.at(8, [(0, 128, m, 0.55) for m in (50, 53, 57, 60)])
moves.riser_into(s, 8, seconds=s.bar * 2)
