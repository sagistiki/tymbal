# Hard techno

Tempo 140 to 155 BPM, usually 148. Swing 50 percent (straight).
Master to -11 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `hard_techno.py`: Hard techno, industrial style. The kick never stops and something changes every 4 bars; the drop lands after a sixteenth of silence and a riser, and the noise bed opens as the stab arrives.
- `hard_techno_rave.py`: Hard techno, rave style. The half-time build makes the four-on-the-floor drop feel twice as fast; the hoover riff is three notes, answered one degree lower the second time.
- `hard_techno_schranz.py`: Hard techno, schranz style. Schranz is loops on loops, so the interest is in which loop drops out and comes back; the kick and the distorted ride never stop.

## Styles

Open one with `genres.get("hard_techno", style=...)`. Each changes the tempo, some sounds and adds rules:

- `industrial` (142 BPM): Noise and metal over tone: the texture role leads, the stab is distorted almost to noise.
- `rave` (150 BPM): A hoover or supersaw riff of three or four notes, the 90s rave way: big, simple, repeated.
- `schranz` (152 BPM): Loops of distorted percussion layered on top of each other; every hit compressed and pumping.

## Rhythm

- A hard, distorted kick on every beat; its tail fills the off-beat, so the open hat is short or absent.
- Rides or metal hats in sixteenths with accents on the off-beats; a clap on 2 and 4, driven.
- Every 8 bars something changes: a fill, a breath before the bar, a layer in or out.

## Harmony

- One minor chord or a single stab note for minutes; tension comes from rhythm and filter, not chords.
- If there is a chord, it is a bare fifth or a minor triad with the octave, never a seventh.

## Melody

- A hoover or a rave stab riff of two to four notes, offbeat, repeated hard; the riff, not a melody.
- Answer the riff every 8 bars with one changed note, not a new riff.

## Sound

- Everything driven: clipper on the kick, saturation on the drum bus, noise beds instead of pads.
- Fast tempo (145 to 155): tighten the kick's length so the bass line has room.

## Mix

- The kick is the loudest thing by 3 to 5 dB; everything else ducks under it.
- Master loud (around -11 LUFS) but keep the limiter under 4 dB.

## Avoid

- A clean bright pad or a pretty chord progression.
- Changing nothing for 16 bars: the energy has to be pushed every 8.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_hard` | -12 |  |
| `hat` | `hat_metal` | -23 | humanised |
| `open_hat` | `hat_open` | -21 | tuned: decay 0.08 |
| `clap` | `clap_808` | -18 | with `saturate` (drive_db 8.0, kind tanh), `plate` (decay 0.4, mix 0.15) |
| `ride` | `hat_metal` | -26 |  |
| `riser` | `riser_hard` | -21 |  |
| `impact` | `cine_impact` | -17 |  |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `stab` | `rave_stab`, `keys_sub_pluck_v2` | -15.5 | chords / poly; ducks 7 dB under `kick` | `highpass` (fc 220.0, order 2), `delay` (time_l 1/8d, time_r 1/8, feedback 0.35, lowpass 3500, mix 0.25) |
| `lead` | `hoover`, `supersaw` | -19 | mono line, glide 0.06 s; ducks 6 dB under `kick` | none |
| `bass` | `acid`, `bass_sub_moog` | -19.5 | mono line, glide 0.04 s; ducks 8 dB under `kick` | none |
| `texture` | `noise_atmos`, `pad_dark` | -27 | chords / poly; ducks 6 dB under `kick` | none |

## Buses and targets

- `drums` bus: `compress` (threshold -14, ratio 4.0, attack 0.01, release 0.1, makeup 2.0)
- master: `saturate` (drive_db 3.0, kind tanh)
- energy targets (percent): sub 3 to 60, bass 10 to 60, mid 8 to 60, presence 0.3 to 20, air 0.05 to 15

## A typical form

intro (16 bars) → build (16 bars) → drop (32 bars) → break (16 bars) → drop (32 bars) → outro (16 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("hard_techno")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
