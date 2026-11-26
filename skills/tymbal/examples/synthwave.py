"""Synthwave, 104 BPM, A minor, 4-bar intro + 8-bar chorus. Run: python -m tymbal render synthwave.py"""
from tymbal import genres
from tymbal.compose import midi

pack = genres.get("synthwave")
session = s = pack.session(seed=14, name="synthwave")
s.section("intro", 4)
s.section("chorus", 8)
ALL, CHORUS = range(12), range(4, 12)

roots = ["A1", "F1", "C2", "G1"]                                   # vi | IV | I | V
pads = [["A3", "C4", "E4", "B4"], ["F3", "A3", "C4", "G4"], ["G3", "C4", "E4", "D5"], ["G3", "B3", "D4", "A4"]]

bass = pack.part(s, "bass")                                         # sixteenth pulse on the root, jumping the octave
pad = pack.part(s, "pad")
for bar in ALL:
    r = midi(roots[bar % 4])
    bass.at(bar, [(i, 0.8, r + (12 if i % 4 == 2 else 0), 0.95 if i % 4 == 0 else 0.7) for i in range(16)])
    pad.at(bar, [(0, 16, n, 0.65) for n in pads[bar % 4]])

pack.drums(s, {"hat": ["x.x.x.x.x.x.x.x."]}, bars=range(0, 4))
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2, 4))
pack.drums(s, {"tom_high": ["..........x....."], "tom": ["............x..."], "tom_low": ["..............x."]}, bars=[3, 11])
pack.drums(s, {"kick": ["x.......x.....x.", "x.......x......."], "snare": ["....x.......x..."], "hat": ["xoxoxoxoxoxoxoxo"],
               "open_hat": ["..............x.", "................"]}, bars=CHORUS)

brass = pack.part(s, "keys", name="brass")                          # stabs punch the top of each chord and answer the lead
for i, bar in enumerate(CHORUS):
    top = pads[i % 4]
    brass.at(bar, [(st, ln, n, v) for st, ln, v in ((0, 2, 0.9), (3, 2, 0.75), (6, 3, 0.85)) for n in top[1:]])

lead = pack.part(s, "lead")                                         # long singable notes, phrases end on a held note
melody = [[(0, 6, "E5", 0.9), (8, 2, "D5", 0.8), (10, 2, "C5", 0.8), (12, 4, "A4", 0.85)],
          [(0, 8, "C5", 0.85), (8, 4, "D5", 0.8), (12, 4, "E5", 0.85, True)],
          [(0, 6, "G5", 0.95), (8, 2, "E5", 0.8), (10, 2, "D5", 0.8), (12, 4, "C5", 0.85)],
          [(0, 12, "D5", 0.9), (12, 4, "B4", 0.75)],
          [(0, 6, "E5", 0.9), (8, 2, "G5", 0.85), (10, 2, "A5", 0.9, True), (12, 4, "G5", 0.85)],
          [(0, 8, "A5", 0.95), (8, 4, "G5", 0.85), (12, 4, "E5", 0.8)],
          [(0, 6, "G5", 0.9), (8, 2, "E5", 0.8), (10, 2, "D5", 0.8), (12, 4, "E5", 0.85)],
          [(0, 16, "D5", 0.9)]]
for i, bar in enumerate(CHORUS):
    lead.at(bar, melody[i])
