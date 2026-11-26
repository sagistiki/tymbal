"""Dramatic background music for a 30-second advert.
E minor, 100 BPM, one long build to a hit at 0:24, then a six-second ring-out for the logo.
Run: python -m tymbal render advert_drama.py --out out/advert_drama

No picture was supplied, so the hit sits where a 30-second spot usually reveals its logo (0:24).
At 100 BPM a bar is 2.4 s, so bar 10 starts exactly at 24.0 s.
"""
from tymbal import genres
from tymbal.compose import midi

pack = genres.get("cinematic")
session = s = pack.session(seconds=30.0, bpm=100, seed=27, name="advert_drama")
for name, bars in (("quiet", 4), ("build", 2), ("drive", 4), ("hit", 3)):   # 0:00, 0:09.6, 0:14.4, 0:24
    s.section(name, bars)

BUILD, DRIVE, HIT = s.at("build"), s.at("drive"), s.at("hit")
CUT = [(HIT - s.step - 0.05, 0.0), (HIT - s.step, -60.0)]      # everything stops a sixteenth before the hit

# i  i  bVI bVI | bIII bVII | i  bVI  iv  V(major) | -> i on the hit
seq = ["Em", "Em", "C", "C", "G", "D", "Em", "C", "Am", "B"]
CH = {"Em": ["E3", "G3", "B3", "E4", "G4"], "C": ["E3", "G3", "C4", "E4", "G4"], "G": ["D3", "G3", "B3", "D4", "G4"],
      "D": ["D3", "F#3", "A3", "D4", "F#4"], "Am": ["E3", "A3", "C4", "E4", "A4"], "B": ["D#3", "F#3", "B3", "D#4", "F#4"]}
ROOT = {"Em": "E1", "C": "C2", "G": "G1", "D": "D2", "Am": "A1", "B": "B1"}

# --- the floor: a drone that follows the roots, and a breathing pad for the quiet half
drone = pack.part(s, "bass")
for bar, c in enumerate(seq):
    drone.at(bar, [(0, 16.2, ROOT[c], 0.9) + ((True,) if bar else ())])
drone.gain([(0, -2.0), (DRIVE, -1.0)] + CUT)

pad = pack.part(s, "pad")
for bar in (0, 2):
    pad.at(bar, [(0, 32, n, 0.6) for n in CH[seq[bar]][1:]])
for bar in (4, 5):
    pad.at(bar, [(0, 16, n, 0.6) for n in CH[seq[bar]][1:]])
pad.gain([(0, 0.0)] + CUT)

# --- the clock: eighth notes from the first bar, dry enough to stay rhythmic
pulse = pack.part(s, "pulse", fx=[
    ("delay", {"time_l": 3 * s.step, "time_r": 3 * s.step, "feedback": 0.3, "lowpass": 3000, "pingpong": True, "mix": 0.25}),
    ("room", {"mix": 0.2})])
tick_tone = (0, 0, 1, 0, 2, 0, 1, 0)
tick_vel = (.8, .45, .6, .45, .7, .45, .6, .5)
for bar, c in enumerate(seq):
    pulse.at(bar, [(i * 2, 1, midi(CH[c][tick_tone[i]]) + 12, tick_vel[i]) for i in range(8)])
pulse.gain([(0, -3.0), (BUILD, -1.5), (DRIVE, 0.0)] + CUT)

# --- the motif: four long notes (leap up, then down), stated quietly, then carried by louder voices
quiet_motif = [(0, "E4"), (1, "B4"), (2, "A4"), (3, "G4"),        # over Em
               (4, "E4"), (5, "C5"), (6, "B4"), (7, "G4")]        # over C: same shape, the leap a step wider
keys = pack.part(s, "keys")
keys.notes([(i * s.bar / 2 + 0.02, s.bar / 2 * 1.05, n, 0.6 if i % 4 == 0 else 0.5) for i, n in quiet_motif])

strings = pack.part(s, "strings", params={"cutoff": 1500, "env_amt": 1.7})
for bar in range(4, 10):                                           # chords from the build to the hit
    strings.at(bar, [(0, 16, n, 0.75 if bar < 6 else 0.9) for n in CH[seq[bar]]])
strings.gain([(BUILD, -7.0), (DRIVE, -1.0)] + CUT)

build_motif = [(8, "G4"), (9, "B4"), (10, "D5"), (11, "A4")]       # second statement, rising, over G and D
vibes = pack.part(s, "keys", name="vibes", preset="keys_modal_vibes", level=-24.0)
vibes.notes([(i * s.bar / 2 + 0.02, s.bar / 2 * 1.05, n, 0.6) for i, n in build_motif])

drive_motif = [(12, 1, "E5"), (13, 1, "B5"), (14, 1, "C6"), (15, 1, "G5"),      # third statement, an octave up
               (16, 1, "A5"), (17, 1, "E6"), (18, 2, "D#6")]                    # the leading tone hangs into the hit
high = pack.part(s, "lead", name="high", params={"aa": 0.4, "ar": 0.8, "cutoff": 2200})
high.notes([(i * s.bar / 2, d * s.bar / 2, n, 0.8) for i, d, n in drive_motif])
high.gain([(DRIVE, -4.0), (HIT - s.bar, 0.0)] + CUT)

# --- the drive: a sixteenth-note ostinato on chord tones and a low eighth-note chug on the root
# keys_spiccato is the pack's first choice here but nobody has approved it yet; the analog pluck is approved.
ostinato = pack.part(s, "spiccato", name="ostinato", preset="keys_sub_pluck_v2")
chug = pack.part(s, "spiccato", name="chug", preset="keys_sub_pluck_v2", level=-23.0)
order = [0, 2, 1, 2, 3, 2, 1, 2, 0, 2, 1, 2, 4, 3, 2, 1]
for bar in range(6, 10):
    c = seq[bar]
    ostinato.at(bar, [(i, 0.8, midi(CH[c][order[i]]) + 12, 0.95 if i % 4 == 0 else 0.55 + 0.1 * (i % 2 == 0))
                      for i in range(16)])
    chug.at(bar, [(i * 2, 1.3, midi(ROOT[c]) + 12, 0.9 if i % 2 == 0 else 0.6) for i in range(8)])
ostinato.gain([(DRIVE, -4.0), (HIT - s.bar, 0.0)] + CUT)
chug.gain([(DRIVE, -3.0), (HIT - s.bar, 0.0)] + CUT)

# --- drums: none in the quiet section, bar lines in the build, twice as dense in the drive, a roll into the hit
pack.drums(s, {"taiko": ["x..............."], "taiko_high": ["..............o."]}, bars=[4, 5])
pack.drums(s, {"taiko": ["X.......x......."], "taiko_high": ["......o.....x.x."]}, bars=[6, 7])
pack.drums(s, {"taiko": ["X.....x.x.....x."], "taiko_high": ["....o.....o.x.x."]}, bars=[8])
pack.drums(s, {"taiko": ["X.......x...o.x."], "taiko_high": ["......o.....xxxX"]}, bars=[9])   # the roll (cut by the breath)
pack.drums(s, {"taiko": ["X..............."]}, bars=[10])

# --- brass blasts: the downbeat of the drive, then the iv and the V
braam = pack.part(s, "braam")
braam.notes([(DRIVE, 2.8, n, 0.9) for n in ("E1", "E2", "B2")]
            + [(s.at(8), 2.0, n, 0.95) for n in ("A1", "A2", "E3")]
            + [(s.at(9), 1.8, n, 1.0) for n in ("B1", "B2", "F#3")])
braam.gain([(DRIVE, 0.0)] + CUT)

# --- the hit at 0:24 and its ring-out
pack.part(s, "braam", name="braam_final", level=-15.5).notes([(HIT, 3.8, n, 1.0) for n in ("E1", "E2", "B2", "E3")])
pack.part(s, "strings", name="strings_final", level=-17.0, params={"aa": 0.02, "ar": 1.8}).notes(
    [(HIT, 3.8, n, 1.0) for n in ("E2", "B2", "E3", "B3", "E4", "G4", "B4", "E5")])
pack.part(s, "bell").notes([(HIT, 4.5, "E4", 1.0)])

pack.drums(s, {"riser": ["x..............."]}, bars=[10])
s.tracks["riser"]._hits[:] = [(HIT - 4.0, 1.0)]                 # the riser is 4 s long and must end on the hit
pack.drums(s, {"impact": ["x..............."]}, bars=[10])
s.track("impact_early", "cine_impact", level=-24.0).hits([(0, 1.0)], bars=[4, 6])   # soft booms mark the build and the drive

# --- the large shape: the opening sits 5 dB under the climax (the first render measured the quiet section
# 11.6 dB under the drive, so it was lifted a little); a fade over the last second and a half
s.gain([(0, -5.0), (BUILD, -3.5), (DRIVE, -1.5), (HIT - 0.5, 0.0), (28.4, 0.0), (30.0, -30.0)])
