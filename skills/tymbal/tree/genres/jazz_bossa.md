# Jazz trio and bossa

Tempo 100 to 160 BPM, usually 120. Swing 60 percent.
Master to -17 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `jazz_bossa.py`: Bossa nova. The guitar's thumb plays the bass on 1 and 3 while the fingers comb the chord on the syncopated eighths; the rim's clave ties it together.
- `jazz_bossa_ballad.py`: Jazz ballad. A slow tempo leaves room for each voicing to ring; rootless chords (3rd, 5th or 13th, 7th, 9th) keep the bass part clear.
- `jazz_bossa_trio.py`: Jazz trio, swing. The walking bass outlines every chord with a chromatic approach note into the next; the piano comps off the beat and the line ends on a chord's third.

## Styles

Open one with `genres.get("jazz_bossa", style=...)`. Each changes the tempo, some sounds and adds rules:

- `bossa` (126 BPM): Nylon guitar plays the bossa pattern: bass on 1 and 3 with the thumb, chords on the syncopated eighths.
- `trio_swing` (150 BPM): Walking bass in quarters, brushes swishing in swung eighths, piano comping on the off-beats.

## Rhythm

- Swing: ride or brushes in a swung eighth pattern (swing 0.6 to 0.66), walking bass on every beat, piano comping off the beat.
- Bossa: straight eighths, the bossa clave on the rim, bass on 1 and the and-of-2, guitar chords in syncopation.

## Harmony

- ii-V-I in major and minor; seventh chords always, ninths and thirteenths on top; tritone substitutes at the turnaround.
- Bossa uses the same harmony with softer colour: m9, maj9, 7(b9) on the way back to the tonic.

## Melody

- A head of 8 bars, then improvised lines from the chord tones with chromatic approach notes; end phrases on the third or the seventh.
- Leave space for the bass: a phrase of two bars, then two bars of comping.

## Sound

- Piano, upright bass, brushes in one room; clarinet or flute for the tune.
- Brushes swish on 2 and 4 in swing; in bossa they keep straight eighths and the rim plays the clave.

## Mix

- Quiet master (-17 LUFS), little compression; the bass and piano carry the low end together.
- The ride or brushes sit back; the bass is clear and woody, the piano a little wider.

## Avoid

- Triads without sevenths.
- Straight eighths in swing (or swung eighths in bossa).

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `brush` | `brushes` | -19 | humanised |
| `ride` | `hat_open` | -26 | humanised; tuned: decay 0.25 |
| `kick` | `kick_soft_acoustic_v2` | -21 |  |
| `rim` | `snare_rim_v2` | -22 |  |
| `shaker` | `hat_shaker` | -27 | humanised |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `piano` | `piano`, `keys_fm_epiano_v2` | -17 | chords / poly | `room` (mix 0.18) |
| `bass` | `bass_upright` | -17.5 | chords / poly | none |
| `guitar` | `guitar_nylon` | -17.5 | chords / poly | `room` (mix 0.15) |
| `lead` | `clarinet`, `flute` | -19.5 | chords / poly | `room` (mix 0.2) |

## Buses and targets

- energy targets (percent): sub 0 to 45, bass 8 to 80, mid 10 to 80, presence 0 to 25, air 0 to 15

## A typical form

head (8 bars) → solo (16 bars) → head (8 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("jazz_bossa")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"brush": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
