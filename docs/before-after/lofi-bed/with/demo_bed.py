"""Calm lo-fi bed for a 25-second product demo with a voice-over.
Eb major, 76.8 BPM (8 bars = exactly 25.0 s), ii9 | V13 | Imaj9 | vi9, landing on Imaj9 at 0:20.3.
A bed, not a tune: no lead melody, keys low-passed, a dip at 3 kHz, master at -18 LUFS.
Run: python -m tymbal render demo_bed.py --out out/demo_bed"""
import numpy as np

from tymbal import genres
from tymbal.compose import humanize, steps
from tymbal.core import SR, butter

pack = genres.get("lofi")
session = s = pack.session(seconds=25.0, bpm=76.8, seed=5, name="demo_bed")
s.target_lufs = -18.0          # music under speech (deliver/video.md); the pack's own target is -16
s.end_fade = 1.2               # the last chord rings out; fade it gently
s.master(fx=[("peak", {"f0": 3000, "q": 1.0, "gain_db": -2.5}),      # room for the voice
             ("lowpass", {"fc": 11000.0, "order": 2})])              # the pack's tape-like top

s.section("open", 1)           # 0:00  keys and crackle alone
s.section("groove", 5)         # 0:03  drums and bass in
s.section("land", 2)           # 0:18.75  IV for half a bar, then the last chord at 0:20.3 rings to the end

LAND_BAR, LAND_STEP = 6, 8     # bar 6, beat 3 = 20.31 s, about four fifths of the way through


def crackle(session):
    """Vinyl bed: sparse clicks of uneven size through a band-pass, over a soft low hiss."""
    rng = np.random.default_rng(23)
    n = int(session.seconds * SR)
    clicks = np.zeros(n)
    idx = rng.integers(0, n, int(session.seconds * 6))
    clicks[idx] = rng.choice([-1.0, 1.0], len(idx)) * rng.uniform(0.15, 1.0, len(idx)) ** 3
    x = butter(clicks, [900, 5500], "band", 2) * 5.0 + butter(rng.standard_normal(n), 3500, "low", 1) * 0.018
    return np.stack([x, np.roll(x, 53)], axis=1)


s.track("crackle", crackle, level=-38.0)


def rolled(pitches, step, length, vel, strum=0.3):
    """A chord rolled from the bottom, each note a little softer than the one below."""
    return [(step + i * strum, length, p, vel * (1.0 - 0.03 * i)) for i, p in enumerate(pitches)]


# Rootless close voicings in the middle register; the top note walks G G F Eb | G G Eb, then home to G.
voicings = [
    ("Ab3", "C4", "Eb4", "G4"),     # Fm9
    ("Ab3", "C4", "D4", "G4"),      # Bb13
    ("G3", "Bb3", "D4", "F4"),      # Ebmaj9
    ("G3", "Bb3", "D4", "Eb4"),     # Cm9
    ("Ab3", "C4", "Eb4", "G4"),     # Fm9
    ("Ab3", "C4", "D4", "G4"),      # Bb13
]
keys = pack.part(s, "keys", preset="keys_fm_epiano_v2", fx=[
    ("lowpass", {"fc": 5000, "order": 2}),
    ("tape", {"wow": 0.28, "flutter": 0.08, "drive_db": 2.5, "lowpass": 7000.0}),
    ("room", {"mix": 0.15}),
])
for bar, v in enumerate(voicings):
    keys.at(bar, rolled(v, 0, 8.5, 0.66) + rolled(v[1:], 10, 4.5, 0.42, strum=0.15))
keys.at(LAND_BAR, rolled(("G3", "Bb3", "C4", "Eb4"), 0, 7.0, 0.62))                       # Abmaj9, half a bar
keys.at(LAND_BAR, rolled(("Eb3", "Bb3", "D4", "F4", "G4"), LAND_STEP, 22, 0.7, strum=0.4))  # Ebmaj9, held

bass = pack.part(s, "bass", level=-21.0)      # 1.5 dB under the pack: the first render was 79% below 250 Hz
roots = ["F1", "Bb1", "Eb2", "C2", "F1", "Bb1"]
fifths = ["C2", "F2", "Bb1", "G1", "C2", "F2"]
for bar in range(1, 6):                                   # the bass waits for the drums
    r, f = roots[bar], fifths[bar]
    if bar % 2:
        bass.at(bar, [(0, 6, r, 0.95), (10, 3.5, f, 0.78)])
    else:
        bass.at(bar, [(0, 4.5, r, 0.95), (8, 1.5, r, 0.68), (10, 3, f, 0.8)])
bass.at(LAND_BAR, [(0, 6.5, "Ab1", 0.9), (LAND_STEP, 14, "Eb2", 0.85)])

# Drums: every sound approved by ear. The soft kick stands in for the pack's unapproved kick_lofi,
# a rim click for the snare, a shaker for the hats. All through the pack's tape bus.
kick = s.track("kick", "kick_soft_acoustic_v2", level=-17.0, bus="drums")
kick_bars = ["x.........x.....", "x.......x.x....."]
for bar in range(1, 6):
    kick.hits(humanize(steps(kick_bars[bar % 2], vel=0.9), 0.05, 0.1, seed=50 + bar), bars=[bar])
kick.hits([(0, 0.85), (LAND_STEP, 0.7)], bars=[LAND_BAR])            # one soft kick under the last chord

pack.drums(s, {
    "rim":    ["....x.......x...", "....x......ox..."],
    "shaker": ["x.o.x.o.x.o.x.o."],
}, bars=range(1, 6), levels={"rim": -21.5, "shaker": -26.0})
pack.drums(s, {"rim": ["....x..........."], "shaker": ["x.o.x.o........."]}, bars=[LAND_BAR])   # a breath, then the chord
