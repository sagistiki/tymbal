"""Dramatic music for a 30-second advert: D minor, 120 BPM, one build to a hit at 0:24.
Run: python -m tymbal render cinematic.py"""
from tymbal import genres
from tymbal.compose import midi

pack = genres.get("cinematic")
session = s = pack.session(seconds=30.0, bpm=120, seed=11, name="cinematic")
for name, bars in pack.arrangement:            # quiet 0:00, build 0:08, drive 0:16, hit 0:24
    s.section(name, bars)
HIT = s.at("hit")
CUT = [(HIT - 0.2, 0.0), (HIT - 0.04, -60.0)]   # the breath before the hit

seq = ["Dm", "Dm", "Bb", "Bb", "F", "F", "C", "C", "Dm", "Bb", "Gm", "A"]
CH = {"Dm": ["D3", "F3", "A3", "D4", "F4"], "Bb": ["D3", "F3", "Bb3", "D4", "F4"], "F": ["C3", "F3", "A3", "C4", "F4"],
      "C": ["C3", "E3", "G3", "C4", "E4"], "Gm": ["D3", "G3", "Bb3", "D4", "G4"], "A": ["C#3", "E3", "A3", "C#4", "E4"]}
ROOT = {"Dm": "D1", "Bb": "Bb1", "F": "F1", "C": "C2", "Gm": "G1", "A": "A1"}

bass = pack.part(s, "bass")                     # one evolving low voice following the roots
for bar, c in enumerate(seq):
    bass.at(bar, [(0, 16.2, ROOT[c], 0.9) + ((True,) if bar else ())])
bass.gain([(0, -4.0)] + CUT)

pad = pack.part(s, "pad")
for bar in range(0, 8, 2):
    pad.at(bar, [(0, 32, n, 0.6) for n in CH[seq[bar]][1:]])
pad.gain([(0, 0.0)] + CUT)

motif = [("A4", 0, 1), ("F4", 1, 1), ("E4", 2, 1.5), ("D4", 3.5, .5), ("D5", 4, 1), ("Bb4", 5, 1), ("A4", 6, 1.5), ("F4", 7.5, .5),
         ("C5", 8, 1), ("A4", 9, 1), ("G4", 10, 1), ("A4", 11, 1), ("G4", 12, 1), ("E4", 13, 1), ("G4", 14, 1), ("C5", 15, 1)]
keys = pack.part(s, "keys")
keys.notes([(t + 0.02, d * 1.1, n, 0.55 + 0.1 * (i % 4 == 0)) for i, (n, t, d) in enumerate(motif)])
vibes = pack.part(s, "keys", name="vibes", preset="keys_modal_vibes", level=-27.0)
vibes.notes([(t + 0.02, d * 1.1, midi(n) + 12, 0.5) for n, t, d in motif if t >= 8])

pulse = pack.part(s, "pulse")                   # the ticking clock
for bar, c in enumerate(seq):
    pulse.at(bar, [(i * 2, 1, midi(CH[c][(0, 0, 1, 0, 2, 0, 1, 0)[i]]) + 12, (.8, .45, .6, .45, .7, .45, .6, .5)[i]) for i in range(8)])
pulse.gain([(0, -5.0), (16, 0.0)] + CUT)

strings = pack.part(s, "strings", params={"cutoff": 1500, "env_amt": 1.7})
for bar in (4, 6):
    strings.at(bar, [(0, 32, n, 0.75) for n in CH[seq[bar]]])
for bar in range(8, 12):
    strings.at(bar, [(0, 16, n, 0.9) for n in CH[seq[bar]]])
strings.gain([(8, -8.0)] + CUT)

high = pack.part(s, "lead", name="high", params={"aa": 0.4, "ar": 0.8, "cutoff": 2200})
high.notes([(16, 2, "A5", 0.8), (18, 2, "Bb5", 0.8), (20, 2, "D6", 0.8), (22, 2, "C#6", 0.8)])
high.gain([(16, -4.0)] + CUT)

spicc = pack.part(s, "spiccato")
cello = pack.part(s, "spiccato", name="cello", level=-23.0, params={"cutoff": 420, "ad": 0.2})
order = [3, 0, 1, 0, 2, 0, 1, 0, 3, 0, 1, 0, 2, 0, 1, 2]
for bar in range(8, 12):
    c = seq[bar]
    spicc.at(bar, [(i, 0.8, midi(CH[c][order[i]]) + 12, 0.95 if i % 4 == 0 else 0.55 + 0.1 * (i % 2 == 0)) for i in range(16)])
    cello.at(bar, [(i * 2, 1.3, midi(ROOT[c]) + 12, 0.9 if i % 2 == 0 else 0.6) for i in range(8)])
spicc.gain([(16, -4.0)] + CUT)
cello.gain([(16, -3.0)] + CUT)

pack.drums(s, {"taiko": ["x..............."], "taiko_high": ["............o.x."]}, bars=range(4, 8))
pack.drums(s, {"taiko": ["X.......x......."], "taiko_high": ["......o.....x.x."]}, bars=range(8, 11))
pack.drums(s, {"taiko": ["X.......x...o.x."], "taiko_high": ["......o......x.X"]}, bars=[11])     # the roll into the hit
pack.drums(s, {"taiko": ["X..............."]}, bars=[12])

braam = pack.part(s, "braam")
braam.notes([(16, 2.6, n, 0.9) for n in ("D1", "D2", "A2")] + [(20, 1.7, n, 0.95) for n in ("G1", "G2", "D3")]
            + [(22, 1.5, n, 1.0) for n in ("A1", "A2", "E3")])
braam.gain([(16, 0.0)] + CUT)
pack.part(s, "braam", name="braam_final", level=-15.5).notes([(HIT, 3.6, n, 1.0) for n in ("D1", "D2", "A2", "D3")])
pack.part(s, "strings", name="strings_final", level=-17.0, params={"aa": 0.02, "ar": 1.8}).notes(
    [(HIT, 3.6, n, 1.0) for n in ("D2", "A2", "D3", "A3", "D4", "F4", "A4", "D5")])
pack.part(s, "bell").notes([(HIT, 4.0, "D4", 1.0)])

pack.drums(s, {"riser": ["x..............."]}, bars=[12])
s.tracks["riser"].clear().hit_at(HIT - 4.0)                     # a riser ends on the hit, so it starts 4 s before it
pack.drums(s, {"impact": ["x..............."]}, bars=[12])
s.track("impact_early", "cine_impact", level=-24.0).hits([(0, 1.0)], bars=[4, 8])

s.gain([(0, -6.0), (8, -3.5), (16, -1.5), (23.5, 0.0), (28.4, 0.0), (30.0, -30.0)])     # the large-scale arc and the fade
