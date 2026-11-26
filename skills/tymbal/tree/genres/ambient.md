# Ambient

Tempo 60 to 80 BPM, usually 70. Swing 50 percent (straight).
Master to -18 LUFS, no bus compressor.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `ambient.py`: Ambient, drone. One pedal note never stops; one chord tone at a time moves, so the harmony drifts; a flute plays four notes far apart into a long hall.
- `ambient_cello.py`: Ambient with a cello. A low, slow cello line over a held section with no pulse but a soft frame drum, everything in one big hall.
- `ambient_piano.py`: Ambient with piano. Sparse piano notes ring into a dotted-quarter delay and a cathedral, the pad crossfades its three chords, and nothing in it is on the beat.

## Styles

Open one with `genres.get("ambient", style=...)`. Each changes the tempo, some sounds and adds rules:

- `drone` (60 BPM): One chord or one note for the whole piece; the change is in brightness and texture.
- `piano` (68 BPM): Sparse piano phrases over the pad, each note left to ring into the delay.

## Rhythm

- Almost no pulse: long notes that overlap; a frame drum or a single piano note now and then, never a beat.
- Let notes start off the grid: humanize_notes with a large time value, or note times in seconds.

## Harmony

- Two or three chords for the whole piece, slowly crossfaded; add9 and sus chords, a pedal note in the bass.
- Change one note of the chord at a time, so the harmony drifts instead of stepping.

## Melody

- A few notes far apart, echoed by a long delay; silence between them.
- The lead plays three to six notes per phrase and then rests as long again.

## Sound

- Strings and pads through big halls; noise textures low under everything.
- Sweep the pads open and closed slowly (moves.sweep).

## Mix

- Quiet (-18 LUFS), no bus compression, wide.
- Keep the low end soft: high-pass everything but the lowest pad around 60 Hz.

## Avoid

- A drum beat.
- Anything sudden.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `frame` | `frame_drum` | -24 | humanised; with `hall` (mix 0.4) |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `pad` | `strings_section`, `pad_dark`, `pad_sub_strings` | -19 | chords / poly | `hall` (mix 0.45) |
| `texture` | `noise_atmos` | -27 | chords / poly | `hall` (mix 0.5) |
| `keys` | `piano`, `keys_modal_vibes`, `keys_modal_kalimba` | -21 | chords / poly | `delay` (time_l 1/4d, time_r 1/2, feedback 0.45, lowpass 3000, mix 0.3), `cathedral` (mix 0.3) |
| `lead` | `flute`, `cello` | -22 | chords / poly | `hall` (mix 0.4) |

## Buses and targets

- energy targets (percent): sub 0 to 45, bass 8 to 80, mid 10 to 80, presence 0 to 25, air 0 to 15

## A typical form

rise (8 bars) → bloom (16 bars) → fade (8 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("ambient")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"frame": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
