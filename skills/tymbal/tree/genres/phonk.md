# Phonk

Tempo 130 to 145 BPM, usually 140. Swing 52 percent.
Master to -11.5 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `phonk.py`: Phonk, drift style. The cowbell is the hook, tuned note by note; the 808 follows its roots and the half-time clap leaves it room.
- `phonk_gym.py`: Phonk, hard and fast. The same riff an octave up and twice the hat density lifts the energy without a new idea.
- `phonk_memphis.py`: Phonk, Memphis style. Slower and darker; worn keys through tape set the mood and the cowbell answers itself across two bars.

## Styles

Open one with `genres.get("phonk", style=...)`. Each changes the tempo, some sounds and adds rules:

- `drift` (142 BPM): The cowbell is very loud and distorted; the 808 pumps on every beat.
- `memphis` (132 BPM): Darker and slower, tape-worn keys and a cowbell farther back.

## Rhythm

- Trap grid: kick and 808 together, snare or clap on 3 (half time), hats in eighths with rolls.
- The cowbell plays the melody in sixteenths, tuned per note (params f0, or a track per note).

## Harmony

- Minor, often phrygian (the flat second): the cowbell riff moves between the root, the flat second and the fifth.
- The 808 follows the cowbell's roots: one or two notes per bar.

## Melody

- The cowbell is the hook: a two-bar riff, repeated, with one change at the end of every fourth bar.
- Leave one beat of silence in the riff every two bars so the 808 slide is heard.

## Sound

- The 808 is clipped hard and loud; it glides between notes.
- Old, dusty keys under it, through tape.

## Mix

- 808 and kick share the low end: duck the 808 a little, keep the kick short.
- Loud and distorted on purpose; the limiter still under 4 dB.

## Avoid

- Clean drums.
- Long chord progressions.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_hard` | -14 |  |
| `snare` | `snare_trap_v2` | -15 |  |
| `clap` | `clap_808` | -17 |  |
| `hat` | `hat_trap` | -23 | humanised |
| `open_hat` | `hat_open` | -22 | tuned: decay 0.12 |
| `cowbell` | `cowbell_phonk` | -17 |  |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `bass` | `bass808_phonk`, `bass_808` | -14.5 | chords / poly; ducks 3 dB under `kick` | none |
| `keys` | `keys_fm_epiano_v2`, `keys_modal_vibes` | -22 | chords / poly | `tape` (wow 0.3), `lowpass` (fc 4500) |
| `pad` | `pad_dark` | -26 | chords / poly | none |

## Buses and targets

- `drums` bus: `saturate` (drive_db 4.0, kind tanh), `compress` (threshold -15, ratio 3.0, attack 0.01, release 0.1, makeup 2.0)
- master: `saturate` (drive_db 2.0, kind tape)
- energy targets (percent): sub 3 to 60, bass 10 to 60, mid 8 to 60, presence 0.3 to 20, air 0.05 to 15

## A typical form

intro (8 bars) → main (16 bars) → switch (8 bars) → main (16 bars) → outro (8 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("phonk")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
