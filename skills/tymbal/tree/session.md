# Session: the whole API

A session file is plain Python that builds one `Session` in a variable named `session`.
`python -m tymbal render file.py --out folder` renders it.

```python
# runs
from tymbal.session import Session
from tymbal.compose import steps, chord_notes

session = s = Session(bpm=96, swing=0.56, seed=1, name="demo", target_lufs=-16.0)   # four tracks are sparse: -14 would crush the drums
s.section("intro", 2)                     # sections are the form, in bars
s.section("main", 2)

kick = s.track("kick", "kick_boom_bap_v2", level=-16, bus="drums")
kick.hits(steps("x......x..x....."), bars=range(4))          # one bar of sixteenths, repeated on bars 0..3

snare = s.track("snare", "snare_boom_bap_v2", level=-15.5, bus="drums")
snare.hits(steps("....x.......x..."), bars=range(4), late=0.010)   # 10 ms behind the beat

bass = s.track("bass", "bass_sub_moog", level=-18, line=True, glide=0.015, duck=("kick", 3.5))
bass.at(0, [(0, 3, "F1", 1.0), (7, 2, "F1", 0.85), (10, 3, "Ab1", 0.9)], repeat=4)

keys = s.track("keys", "keys_fm_epiano_v2", level=-19, fx=[("room", {"mix": 0.18})])
keys.at("main", chord_notes("F3", "m9", 0, 6, 0.7, inversion=1), repeat=2)

s.bus("drums", fx=[("compress", {"threshold": -16, "ratio": 3.0})])
result = s.render()                        # or s.render("out/demo") to write files
assert result.report["problems"] == []
```

## Time

- `Session(bpm, swing=0.5, seconds=None, seed=0, name="track", loop=False, target_lufs=-14.0, ceiling_db=-1.0, glue=True, end_fade=0.15)`
- A bar has 16 steps (sixteenth notes). `s.bar`, `s.beat` and `s.step` are their lengths in seconds.
- `s.at(bar_or_section, step)` gives seconds. Swing pushes the odd sixteenths late: 0.5 is straight, 0.58 is a
  hip-hop shuffle, 0.66 is triplet feel.
- `seconds=30.0` fixes the length exactly (for picture). Otherwise the length is the sum of the sections.
- `loop=True` makes a seamless loop: tails that run past the end are folded back onto the start.
- `end_fade=0.15` is the fade at the very end, in seconds. A piece that ends on a ringing chord wants a longer one.
- To land on an exact length without `seconds=`, choose the tempo: 8 bars take `8 * 240 / bpm` seconds
  (96 BPM gives exactly 20.0).

## Tracks

`s.track(name, source, level=-20, bus="music", fx=(), line=False, glide=0.0, duck=None, pan=0.0, params=None)`

- `source`: a preset id from the library, or a function `(session) -> stereo array` for a sound you write yourself.
- `level`: the track's loudness in LUFS before the master. This is how you mix: by loudness budget, not by faders.
- `fx`: effects on this track, in order: `[("delay", {...}), ("hall", {"mix": 0.2})]`. See `sound/fx.md`.
  Delay times can be note values that follow the tempo: `{"time_l": "1/8d"}` is a dotted eighth, `"1/4"` one
  beat, `"1/8t"` a triplet eighth. A number is seconds.
- `line=True`: play the notes as one monophonic line (bass, lead) with `glide` seconds of slide between them.
- `duck=("kick", 4.0)`: push this track down by about 4 dB whenever the track named `kick` plays.
- `params={"f0": 110}`: change preset parameters for this track only, such as a tom's pitch or a hat's decay.

Putting notes on a track:

- `track.hits(pattern, bars=..., late=0.0)`: drum hits. `pattern` is `(step, velocity)` pairs for one bar;
  `steps("X..x..o.")` writes them: `X` accent, `x` normal, `o` ghost.
- `track.at(bar_or_section, notes, repeat=1, every=1)`: notes relative to a bar: `(step, length_in_steps, pitch, velocity)`.
  A fifth item `True` slides into the note (mono lines and the 808). Pitch is a name (`"F#2"`) or a MIDI number.
- `track.notes(notes)`: notes in absolute seconds: `(start, length, pitch, velocity)`.
- `track.hit_at(seconds, vel=1.0)`: one drum hit at an absolute time (an impact on a cut, a riser before it).
- `track.clear()`: forget the track's notes and hits, keeping its sound, level and effects.
- `track.gain([(seconds, dB), ...])`: volume automation, straight lines between the points.
- `compose.humanize_notes(notes, time=0.12, vel=0.1, seed=0)`: small seeded timing and velocity variation, so a
  part sounds played, not programmed.

## Mix and master

- `s.bus(name, fx=[...])`: effects on everything routed to that bus.
- `s.master(fx=[...])`: effects on the whole mix before the loudness stage. It replaces the chain: a pack
  session already has one, so add to it with `s.master(fx=s.master_fx + [("peak", {...})])`.
- `s.gain([(seconds, dB), ...])`: volume automation on the whole mix: the piece's large-scale dynamics.
- The master high-passes at 22 Hz, glues with a gentle compressor (unless `glue=False`), sets the loudness to
  `target_lufs`, and limits true peaks under `ceiling_db`.

## The result

`python -m tymbal render file.py --out out/my_track` writes `my_track.mp3`, `my_track.wav`, `report.json`,
`spectrogram.png` and `stems/` into that folder and prints the report. Keep one folder per piece, next to the
session file; the file names come from the session's `name`.

`result.mix` and `result.stems[name]` are arrays; `result.report` is a dict; with an output folder,
`result.paths` has `mp3`, `wav`, `stems`, `report` and `spectrogram`.

The report: `lufs`, `true_peak_db`, `limiter_reduction_db`, `crest_db`, `width`, `bands` (percent of energy in
sub 20-60 Hz, bass 60-250, mid 250-2000, presence 2000-6000, air 6000-20000), `sections` (loudness of each),
`stems` (loudness and peak of each track) and `problems`, a list of sentences. An empty list is the goal.
A stem's loudness is measured after ducking and volume automation, so a ducked or faded track reads lower
than its `level`. The command line keeps a cache in the output folder: a second run rebuilds only the tracks
you changed and says which.

## Writing helpers (`tymbal.compose`)

```python
# runs
from tymbal.compose import steps, chord, chord_notes, scale, euclid, humanize

steps("x..x..x.", vel=0.9)              # [(0, 0.9), (3, 0.9), (6, 0.9)]
chord("F3", "m9")                        # MIDI numbers; qualities: maj m 7 maj7 m7 m9 maj9 9 13 7#9 sus2 sus4 dim ...
chord_notes("F3", "m7", 0, 8, 0.7, inversion=1, strum=0.1)    # ready for track.at()
scale("D4", "minor")                     # two octaves of the scale
euclid(3, 8)                             # [0, 3, 6]: three hits spread evenly over eight steps
humanize(steps("x.x.x.x."), time=0.08, vel=0.15, seed=2)      # small seeded timing and velocity changes
```

## With a genre pack

```python
# runs
from tymbal import genres

pack = genres.get("techno")
session = s = pack.session(bars=2, seed=3)               # tempo, swing, buses, master and mix targets set
pack.drums(s, {"kick": ["x...x...x...x..."], "open_hat": ["..x...x...x...x."]}, bars=range(2))
stab = pack.part(s, "stab")                              # the pack's sound, level and effects for that role
stab.at(0, [(3, 1.6, m, 0.9) for m in (53, 56, 60)], repeat=2)
for problem in s.render().report["problems"]:        # two drums and a stab are not a techno mix yet:
    print(problem)                                    # the report says what is missing against the pack's targets
```

`pack.session(bars=None, bpm=None, seconds=None, seed=0, name=None, loop=False, **settings)` gives the pack's
usual tempo unless you pass `bpm`; any other `Session` setting can be passed and wins over the pack's
(`target_lufs=-18` for a bed under a voice, `end_fade=1.0`). `pack.drums(s, patterns, bars, levels=None,
presets=None)` takes one-bar strings per drum and cycles them over the bars, with the pack's levels, lateness
and human variation; `levels={"kick": -17}` changes one drum's loudness for this piece and
`presets={"kick": "kick_soft_acoustic_v2"}` swaps its sound. `pack.sounds()` lists every preset the pack uses. `pack.part(s, role, name=None, preset=None, extra_fx=(), **overrides)` makes a track
for a role (`extra_fx` adds effects after the pack's chain, `fx=` replaces it; a drum's pan is set after
`pack.drums` with `s.tracks["hat"].pan = 0.2`); `pack.palette[role]["presets"]` lists the sounds that suit it, the first being the default.

## Families: one sound, a few knobs

A family is a sound with 3 or 4 macros, each from the same short list: `bright`, `dirt`, `width`, `motion`,
`length`, `punch`, `depth`, `pitch`. Each goes from 0 to 1; 0.5 is the sound as a person approved it, and
the ends were approved too, so any setting in between is safe to use.

```python
# runs
from tymbal import genres

pack = genres.get("techno")
session = s = pack.session(bars=2, bpm=145, name="families")
pack.drums(s, {"kick": ["x...x...x...x..."]}, bars=range(2), presets={"kick": "kick_hard"},
           macros={"kick": {"punch": 0.7, "dirt": 0.9}})
s.track("bass", "reese", macros={"dirt": 0.8, "width": 0.3}, line=True, level=-17, duck=("kick", 4)).at(
    0, [(2, 2, "F1", 1.0), (6, 2, "F1", 0.9), (10, 2, "Ab1", 0.9), (14, 2, "F1", 0.9)], repeat=2)
s.track("stab", "rave_stab", macros={"length": 0.2}, level=-20).at(0, [(3, 1, m, 0.9) for m in (53, 56, 60)], repeat=2)
print(s.render().report["problems"])
```

`python -m tymbal presets` shows each family's macros. Change one macro at a time, render, and read what
moved; two tracks of one family at different settings is how you get variety from one approved sound.

## Resampling: cut up what you made

Render tracks into a clip, then play the clip in pieces: chopped breaks, reversed swells, pitched stabs. The
material is always synthesised here, never a sample.

```python
# runs
from tymbal.session import Session
from tymbal.compose import steps

session = s = Session(bpm=172, name="chops", target_lufs=-16)
s.section("a", 2)
s.track("kick", "kick_house", level=-15).hits(steps("x.........x....."), bars=range(2))
s.track("snare", "snare_808", level=-16).hits(steps("....x.......x..."), bars=range(2))
s.track("hat", "hat_trap", level=-24).hits(steps("x.x.x.x.x.x.x.x."), bars=range(2))

brk = s.bounce(["kick", "snare", "hat"], bars=1)           # those three leave the mix; the clip replaces them
chop = s.track("break", brk.slice(16), level=-14, bus="drums")
chop.chops(0, [(0, 0), (2, 2), (4, 4), (6, 4, 0.7), (7, 6), (8, 8), (10, 0), (12, 12), (14, 13, 0.8, 5)], repeat=2)
s.track("swell", brk.reverse().fade(0.5, 0.01), level=-24).hits([(0, 1.0)], bars=[1])
print(s.render().report["problems"])
```

- `s.bounce(tracks, bars=None, keep=False)`: `bars` is `n` (the first n bars) or `(start, n)`. With
  `keep=True` the sources stay in the mix too.
- A clip: `.slice(n)`, `.reverse()`, `.pitch(semitones)` (shorter and higher, like a sampler),
  `.stutter(time, repeats)`, `.fade(time_in, time_out)`, `.gain(db)`. Times may be note values.
- `track.chops(where, [(step, slice, velocity, semitones), ...], repeat, every)`: one voice, so each chop cuts
  the one before it. A whole clip plays on `track.hits(...)` instead.
- Classic moves: re-order the slices of one bar (jungle), repeat one slice on 16ths before a drop, pitch the
  snare slice up 5 to 7 semitones for the last hit of a phrase, reverse a pad bar into the downbeat.

## A sound written on the spot

```python
# runs
import numpy as np
from tymbal.core import SR
from tymbal.session import Session

def wind(session):
    """Any function that returns a stereo array the length of the piece is a sound source."""
    rng = np.random.default_rng(1)
    n = int(session.seconds * SR)
    x = np.cumsum(rng.standard_normal(n)) * 1e-3
    x = x - np.linspace(x[0], x[-1], n)
    return np.stack([x, np.roll(x, 4800)], axis=1)

session = s = Session(bpm=100, name="wind")
s.section("a", 1)
s.track("wind", wind, level=-24)
assert s.render().mix.shape[1] == 2
```

For synth voices with pitch, build from the engines instead: see `sound/design.md`.
