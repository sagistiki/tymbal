"""Background bed for a presentation or podcast: D major, 100 BPM, 8 bars, nothing that competes with a voice.
Run: python -m tymbal render background.py"""
from tymbal import genres

pack = genres.get("background")
session = s = pack.session(bars=8, seed=4, name="background")

# I | V over its third | vi7 | IVadd9: an eighth-note ostinato on chord tones carries the pulse
ostinato = [["D4", "A4", "F#4", "A4", "D5", "A4", "F#4", "A4"], ["C#4", "A4", "E4", "A4", "C#5", "A4", "E4", "A4"],
            ["B3", "F#4", "D4", "F#4", "A4", "F#4", "D4", "F#4"], ["G3", "D4", "B3", "D4", "A4", "D4", "B3", "D4"]]
held = [["D3", "F#3", "A3"], ["C#3", "E3", "A3"], ["B2", "D3", "F#3", "A3"], ["G2", "D3", "G3", "B3"]]
roots = [("D2", "A1"), ("C#2", "A1"), ("B1", "F#1"), ("G1", "D2")]
accent = [.8, .5, .6, .5, .75, .5, .6, .5]

marimba = pack.part(s, "keys", name="marimba")
pad = pack.part(s, "pad")
bass = pack.part(s, "bass")
for bar in range(8):
    k = bar % 4
    marimba.at(bar, [(i * 2, 2, ostinato[k][i], accent[i]) for i in range(8)])
    pad.at(bar, [(0, 16, n, 0.6) for n in held[k]])
    bass.at(bar, [(0, 7, roots[k][0], 0.85), (8, 6, roots[k][1], 0.7)])
pad.gain([(0, -6.0), (s.at(2), 0.0)])

pack.drums(s, {"shaker": ["x.o.x.o.x.o.x.o."]}, bars=range(8))
pack.drums(s, {"rim": ["............x..."]}, bars=range(2, 8))
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(4, 8))

# one small phrase where a speaker would pause, at the very end
pack.part(s, "lead", name="vibes").at(7, [(8, 2, "A4", 0.6), (10, 2, "F#4", 0.6), (12, 4, "D5", 0.65)])
