# Dubstep and bass

Tempo 138 to 150 BPM, usually 140. Swing 50 percent (straight).
Master to -13 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `dubstep.py`: Dubstep, riddim style. The build is four-on-the-floor and the drop is half time, so the drop feels heavier; the wobble repeats a one-bar figure with gaps the snare falls into.
- `dubstep_growl.py`: Dubstep with a talking growl. The growl changes its vowel on sixteenths (its formant filter follows the tempo), so a two-note line already talks; the tape stop resets the ear for the last phrase.
- `dubstep_melodic.py`: Dubstep, melodic style. The chords and the melody are set up before the drop, so the drop's bass notes are heard as that progression.

## Styles

Open one with `genres.get("dubstep", style=...)`. Each changes the tempo, some sounds and adds rules:

- `riddim` (140 BPM): Repetitive: one bass figure of one or two bars, the same through the drop, with gaps between the hits.
- `melodic` (140 BPM): A minor progression of four chords (i VI III VII) carried by supersaws and strings into the drop.

## Rhythm

- Half time: kick on 1, snare on 3 (step 8) at 140 BPM, so it feels like 70.
- The bass talks in sixteenths and triplets between the drums; leave beat 3 to the snare.

## Harmony

- One root note and its fifth; the movement is in the wobble, not in chords.
- In melodic dubstep, four minor chords before the drop and the root and fifth in it.

## Melody

- Before the drop, a supersaw or strings melody; in the drop, the bass is the melody.
- A short pickup of three notes leads into every drop.

## Sound

- Wobble and growl move with the tempo (their filters run in note values).
- A breath of silence (moves.breath) before every drop, a riser into it.

## Mix

- Sub sine under the wobble, mono; the wobble high-passed above 100 Hz.
- Master around -13 LUFS with the limiter under 5 dB: the drop's weight comes from the sub and the gaps, not from squashing.
- Half-time drums are sparse, so their loudness reads low against their peaks: keep the snare's level around -16 LUFS, not -12.

## Avoid

- Four on the floor in the drop.
- A drop without a build or a silence before it.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_hard` | -14.5 |  |
| `snare` | `snare_dnb` | -16 |  |
| `clap` | `clap_808` | -19 |  |
| `hat` | `hat_trap` | -27.5 | humanised |
| `riser` | `riser_hard` | -20 |  |
| `impact` | `cine_impact` | -16 |  |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `bass` | `wobble`, `growl`, `reese` | -17 | mono line, glide 0.02 s; ducks 4 dB under `kick` | none |
| `sub` | `bass_sub_moog` | -18.5 | mono line; ducks 6 dB under `kick` | none |
| `lead` | `supersaw`, `lead_80s_sync` | -19 | chords / poly | `hall` (mix 0.2) |
| `pad` | `pad_dark`, `strings_section` | -24 | chords / poly | `hall` (mix 0.3) |

## Buses and targets

- `drums` bus: `compress` (threshold -14, ratio 3.0, attack 0.01, release 0.1, makeup 1.5)
- energy targets (percent): sub 3 to 60, bass 10 to 60, mid 8 to 60, presence 0.3 to 20, air 0.05 to 15

## A typical form

intro (16 bars) → build (8 bars) → drop (16 bars) → break (16 bars) → build (8 bars) → drop (16 bars) → outro (8 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("dubstep")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
