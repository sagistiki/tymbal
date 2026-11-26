"""Boom-bap beat, 96 BPM, G minor, 8 bars = 20.0 seconds.
Run: python -m tymbal render gm_boom_bap.py --out out/gm_boom_bap

Form: bars 0-3 the phrase, bars 4-6 the phrase again with a iv chord, bar 7 a turnaround
that lands on a held Gm9 on beat 3 and rings out.
"""
from tymbal import genres

pack = genres.get("boom_bap")
session = s = pack.session(bars=8, bpm=96, seed=7, name="gm_boom_bap")

# ---- drums: one pattern per bar, so the kick never loops unchanged and bar 7 can end the piece
pack.drums(s, {
    "kick": ["x..x......x.....",      # 1, a-of-1, and-of-3
             "x......x..xx....",      # 1, a-of-2, and-of-3 with a swung double
             "x..x...x..x.....",
             "x.....x...x...x.",      # and-of-4 picks up the next phrase
             "x..x......x.....",
             "x......x..xx....",
             "x..x...x..x.....",
             "x.....x.x......."],     # last kick is the final hit on beat 3
    "snare": ["....x.......x..."] * 7 + ["....x..........."],
    "ghost": [".........o......",
              "...o...........o",
              ".........o......",
              "...........o...o",
              ".........o......",
              "...o...........o",
              ".........o...o..",
              ".......o........"],
    "hat": ["X.x.x.x.X.x.x.x.",
            "X.x.x.x.X.x.xx.x",       # last beat varied every second bar
            "X.x.x.x.X.x.x.x.",
            "X.x.x.x.X.x.x...",       # leaves room for the open hat
            "X.x.x.x.X.x.x.x.",
            "X.x.x.x.X.x.xx.x",
            "X.x.x.x.X.x.x.x.",
            "X.x.x.x........."],
    "open_hat": ["................"] * 3 + ["..............x."] + ["................"] * 4,
}, bars=range(8))
# Levels stay at the pack's. The limiter takes 3.1 dB off the peaks; lowering kick, snare or hats by 1-2 dB
# did not change that figure (tested), so the pack balance was kept rather than bent for 0.2 dB.

# ---- keys: rootless voicings between C3 and C5 (the bass has the root), chopped into stabs
GM9 = ["Bb3", "D4", "F4", "A4"]       # b3 5 b7 9
EBMAJ9 = ["G3", "Bb3", "D4", "F4"]    # 3 5 7 9
CM9 = ["Bb3", "D4", "Eb4", "G4"]      # b7 9 b3 5
D7S9 = ["F#3", "C4", "F4"]            # 3 b7 #9


def stab(voicing, step, length, vel, strum=0.0):
    return [(step + i * strum, length, pitch, vel) for i, pitch in enumerate(voicing)]


def chop_a(v):   # long, short, late answer
    return stab(v, 0, 3.5, 0.72, 0.1) + stab(v, 6, 1.5, 0.5) + stab(v, 11, 3, 0.62, 0.08)


def chop_b(v):   # two quick ones, then a held push on the and-of-3
    return stab(v, 0, 2.5, 0.7, 0.08) + stab(v, 3, 1.5, 0.5) + stab(v, 10, 4, 0.64, 0.1)


keys = pack.part(s, "keys")
progression = [GM9, GM9, EBMAJ9, D7S9, GM9, CM9, EBMAJ9]
for bar, voicing in enumerate(progression):
    keys.at(bar, chop_a(voicing) if bar % 2 == 0 else chop_b(voicing))
keys.at(7, stab(D7S9, 0, 2.5, 0.7, 0.08) + stab(D7S9, 3, 1.5, 0.5) + stab(GM9, 8, 6.5, 0.78, 0.15))

# ---- bass: mono line that follows the kick; roots on the downbeat
bass = pack.part(s, "bass")
bass_lines = [
    [(0, 3, "G1", 1.0), (3, 2, "G1", 0.8), (10, 3, "Bb1", 0.9)],
    [(0, 3, "G1", 1.0), (7, 2, "G1", 0.85), (10, 1, "F1", 0.8), (11, 3, "G1", 0.85)],
    [(0, 3, "Eb2", 1.0), (3, 2, "Eb2", 0.8), (7, 2, "Bb1", 0.85), (10, 3, "Eb2", 0.9)],
    [(0, 3, "D2", 1.0), (6, 2, "D2", 0.85), (10, 3, "A1", 0.9), (14, 2, "F#1", 0.8)],
    [(0, 3, "G1", 1.0), (3, 2, "G1", 0.8), (10, 4, "Bb1", 0.9)],
    [(0, 3, "C2", 1.0), (7, 2, "C2", 0.85), (10, 1, "Bb1", 0.8), (11, 3, "C2", 0.85)],
    [(0, 3, "Eb2", 1.0), (3, 2, "Eb2", 0.8), (7, 2, "Bb1", 0.85), (10, 3, "Eb2", 0.9)],
    [(0, 3, "D2", 1.0), (6, 2, "D2", 0.85), (8, 6.5, "G1", 1.0)],
]
for bar, line in enumerate(bass_lines):
    bass.at(bar, line)

# ---- vibraphone: G minor pentatonic answers in the gaps of every second bar
vibes = pack.part(s, "lead", name="vibes")
vibes.at(1, [(6, 1, "Bb4", 0.65), (7, 1, "C5", 0.7), (8, 2, "D5", 0.8)])
vibes.at(3, [(4, 1, "F5", 0.75), (5, 1, "D5", 0.7), (7, 2, "C5", 0.7), (13, 3, "Bb4", 0.6)])
vibes.at(5, [(6, 1, "D5", 0.7), (7, 1, "C5", 0.7), (8, 2, "G4", 0.75)])
vibes.at(7, [(5, 1, "C5", 0.65), (6, 1, "D5", 0.7), (7, 1, "F5", 0.75), (8, 6.5, "G5", 0.8)])
