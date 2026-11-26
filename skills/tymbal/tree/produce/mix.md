# Mix, master, and the report

You mix by loudness budget and by reading numbers. The loop is: set levels, render, read the report, fix.

## Levels are loudness, in LUFS

Every track has `level=`, its integrated loudness before the master. Typical budgets:

| Element | Level | Note |
|---|---|---|
| Kick | -14 to -16 | the anchor in most styles |
| 808 or sub bass as lead low end | -13 to -15 | the loudest thing in trap |
| Snare, clap | -15 to -17 | at or just under the kick; above it in 80s styles |
| Bass under a kick | -17 to -19 | 2 to 3 dB under the kick |
| Chords, stabs, keys | -17 to -20 | |
| Lead or melody | -18 to -21 | |
| Hats, shakers | -21 to -26 | 6 to 8 dB under the snare |
| Pads | -22 to -27 | felt, not noticed |
| Percussion, ear candy | -22 to -26 | |
| Noise beds, crackle | -34 to -40 | |

A genre pack sets these for you; change them when the report says so.

## Making room

- **Duck** anything that shares the low end with the kick: `duck=("kick", 3 to 7)`. Club styles duck everything musical.
- **High-pass** pads, keys and reverbs so only kick and bass live below about 150 Hz: `("highpass", {"fc": 180, "order": 2})`.
- **Low-pass** what should sit behind: keys at 4 to 6 kHz in dusty styles, pads at 2 to 4 kHz.
- **One reverb character per piece.** Short room for drums and plucks, hall for sustained parts; `mix` 0.1 to 0.3.
  Reverb on the bass or the kick muddies everything (the techno rumble is the designed exception).
- **Pan** sparingly and in pairs; keep kick, bass, snare and lead in the centre.

## Reading the report

| The report says | What to do |
|---|---|
| `track 'x' is silent` | it has no notes, or they fall outside the piece; fix or delete the track |
| `loudness misses the target` | usually the limiter is working too hard; see the next row |
| `the limiter is taking N dB off the peaks` | lower the loudest track (kick, 808, impact) by 2 dB. If the figure does not move, the peaks come from sustained low end: lower the bass by 2 dB, or lower `target_lufs` by 1 |
| `sub holds N%, outside the target` | too high: lower kick or bass, shorten the kick, high-pass other tracks. Too low: raise the bass, check its octave |
| any band outside its target | find which track holds that band before changing levels: `from tymbal import measure; {n: measure.bands(x) for n, x in result.stems.items()}`. Raising a track that has nothing there does nothing; an EQ bell on the one that does (`extra_fx=[("peak", {"f0": 3000, "gain_db": 4, "q": 1})]`) works |
| `presence holds N%` (too low) | raise snare, clap, stab or lead; brighten with a `peak` at 2.5 kHz; lower the bass |
| `air holds N%` (too low) | raise hats; add a `highshelf` at 8 kHz on the master |
| `mid` too high | lower pads and keys, or high-pass them |
| `left and right are out of phase` | reduce `widen`, chorus mix or unison spread on the widest track |
| `true peak is over the ceiling` | should not happen; report it as a bug |

Also read the numbers that are not problems:

- **Sections**: does the loudness rise where the piece is meant to build? If the build is flat, use `gain()`.
- **Stems**: a stem whose peak is far above its loudness (20 dB or more) is all transient; one whose peak is
  close to its loudness is a wall. Both are fine if intended.
- **Limiter reduction** under 3 dB is clean, 3 to 6 is audible on drums, over 6 distorts.

## Looking at the spectrogram

Open `spectrogram.png`. Time runs left to right, low frequencies at the bottom, about 30 Hz to 20 kHz.

- Vertical stripes are hits; they should line up with the grid you wrote.
- A solid bright band along the bottom all the time means the low end never breathes: shorten the bass notes or duck harder.
  The exception is a kick with its own rumble (techno): there the band is the sound, and it only needs to dip between kicks.
- Horizontal lines that never stop are notes ringing into each other: shorten releases or lower the reverb.
- A dark upper third means a dull mix; a bright haze up there all the time means noise or too much reverb.
- A thin vertical line where there should be silence is a click: a note cut off without a release.

## Master

The session masters for you: gentle glue compression, loudness to the target, true-peak limiting at -1 dBTP.

- Targets: -14 LUFS for music on its own; -16 for a bed with dynamics; -18 for music under speech;
  -13 or hotter for club tracks, if the limiter figure allows.
- `glue=False` when one element (an 808, a braam) would make the whole mix pump.
- `s.master(fx=[("highshelf", {"f0": 8000, "gain_db": 2})])` for a last tilt. Do not add saturation to a mix
  that already has distorted elements.

## What you say about a mix

Report what the numbers show: loudness, peak, limiter work, the band split, which problems you fixed and how.
Say plainly that you have not heard it.
