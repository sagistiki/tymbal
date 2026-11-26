"""Ambient, drone. Run: python -m tymbal render ambient.py

Key: D (a pedal on D, the chord drifts from Dsus2 to Gmaj7/D)
Tempo: 60
Form: rise 3, bloom 4, fade 3, 10 bars (40 s)
Moves: sweep (the strings open over the rise and close over the fade), humanize_notes with a large time value, gain swells
Why it works: one pedal note never stops; one chord tone at a time moves, so the harmony drifts; a flute plays four notes far apart into a long hall.
"""
from tymbal import genres, moves
from tymbal.compose import humanize_notes

pack = genres.get("ambient", style="drone")
session = s = pack.session(bpm=60, seed=23, name="ambient")
s.section("rise", 3)
s.section("bloom", 4)
s.section("fade", 3)

pedal = pack.part(s, "pad", name="pedal", preset="pad_dark", macros={"motion": 0.6})
pedal.notes([(0.0, 40.0, "D2", 0.7), (0.0, 40.0, "A2", 0.55)])
strings = pack.part(s, "pad", name="strings", params={"partials": 24})      # a soft pad needs no partials above 8 kHz
strings.notes([(0.0, 22.0, "E4", 0.5), (0.0, 38.0, "A4", 0.5), (2.0, 16.0, "D4", 0.45), (18.0, 20.0, "B3", 0.45),
               (22.0, 16.0, "F#4", 0.45), (26.0, 12.0, "G3", 0.4)])
moves.sweep(strings, start=0.0, time=12.0, f_from=400.0, f_to=7000.0)
strings.gain([(0, -12.0), (12.0, 0.0), (28.0, 0.0), (40.0, -14.0)])
s.track("air", "noise_atmos", level=-29.0, fx=[("hall", {"mix": 0.5})], macros={"bright": 0.3}).notes([(4.0, 34.0, 50, 0.6)])

flute = pack.part(s, "lead")
flute.notes(humanize_notes([(13.0, 3.0, "A5", 0.55), (18.0, 2.5, "F#5", 0.5), (23.5, 3.5, "E5", 0.5), (29.0, 5.0, "D5", 0.45)],
                           time=0.3, vel=0.1, seed=4))
