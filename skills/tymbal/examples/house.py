"""House, 124 BPM, F minor, 4-bar intro + 8 bars. Run: python -m tymbal render house.py"""
from tymbal import genres
from tymbal.compose import chord

pack = genres.get("house")
session = s = pack.session(seed=12, name="house")
s.section("intro", 4)
s.section("groove", 8)
ALL, GROOVE = range(12), range(4, 12)

pack.drums(s, {"kick": ["x...x...x...x..."], "hat": [".o.x.o.x.o.x.o.x"], "open_hat": ["..x...x...x...x."]}, bars=ALL)
pack.drums(s, {"clap": ["....x.......x..."], "rim": ["...........x....", "......x....x...."]}, bars=range(2, 12))
pack.drums(s, {"shaker": ["x.x.x.x.x.x.x.x."], "conga": ["...x.........x..", "...x......x....."]}, bars=GROOVE)

# Fm7 | Fm7 | Dbmaj7 | Eb6: the bass bounces on the off-beats, never on the kick
roots = ["F1", "F1", "Db2", "Eb2"]
bass = pack.part(s, "bass")
for bar in ALL:
    r = roots[bar % 4] if bar >= 4 else "F1"
    hi = chord(r, "5")[0] + 12
    bass.at(bar, [(2, 1.5, r, 0.95), (6, 1.5, r, 0.9), (8, 1, hi, 0.8), (10, 1.5, r, 0.95), (14, 1.5, chord(r, "m" if bar % 4 < 2 else "maj")[1], 0.85)])

# the organ stab rhythm is the hook: same every bar, one extra hit to turn every fourth bar
voicings = [chord("F3", "m7", 1), chord("F3", "m7", 1), chord("Db3", "maj7", 2), chord("Eb3", "6", 1)]
organ = pack.part(s, "keys", name="organ")
for i, bar in enumerate(GROOVE):
    hits = [(3, 1.5, 0.9), (6, 1.5, 0.75), (11, 1.5, 0.9), (14, 1.2, 0.7)] + ([(15, 1, 0.6)] if i % 4 == 3 else [])
    organ.at(bar, [(st, ln, m, v) for st, ln, v in hits for m in voicings[i % 4]])

pad = pack.part(s, "pad")
for i, bar in enumerate(GROOVE):
    pad.at(bar, [(0, 16, m + 12, 0.6) for m in voicings[i % 4][:3]])
pad.gain([(s.at("groove"), -6.0), (s.at("groove", 32), 0.0)])

riff = pack.part(s, "lead", name="riff")
for bar in (8, 10):
    riff.at(bar, [(0, 2, "C5", 0.8), (3, 2, "Eb5", 0.75), (6, 4, "F5", 0.85)])
riff.at(11, [(0, 2, "C5", 0.8), (3, 2, "Eb5", 0.75), (6, 2, "G5", 0.85), (10, 6, "F5", 0.8)])
