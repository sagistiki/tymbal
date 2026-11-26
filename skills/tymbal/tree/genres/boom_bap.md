# Boom-bap

Tempo 82 to 98 BPM, usually 90. Swing 58 percent.
Master to -14 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `boom_bap.py`: Boom-bap, 90 BPM, F minor, 8 bars.

## Rhythm

- Kick on beat 1, then syncopated: the last sixteenth of beat 2 and the and-of-3 (steps 7 and 10, counting from 0) are the home positions. Never four on the floor.
- Snare on 2 and 4, played about 10 ms late. Add one or two ghost snares per bar at a quarter of the level, on off-sixteenths.
- Hats in eighths with swing 56 to 62 percent and uneven velocities; vary the last beat of every second or fourth bar.
- Change the kick pattern every bar or two; a loop that repeats one bar unchanged sounds programmed.

## Harmony

- Minor keys with seventh and ninth chords: i9, bVImaj7, iv9, V7 with a sharp ninth. One chord per bar or per two bars.
- Voice chords in the octave below middle C up to the one above, without the root: the bass has it.

## Melody

- Chop the chords: short stabs with rests between them, not held pads. Silence is part of the groove.
- A top line answers the chords in the gaps: two to four notes from the minor pentatonic, every second bar.

## Sound

- Drums sound sampled: short, mid-heavy, through tape and 12-bit grit on the drum bus.
- Keys are dull and warm: low-pass around 5 kHz, tape saturation, a small room. No bright digital pads.

## Mix

- Kick and snare are the loudest things, about equal. The bass sits 2 to 3 dB under the kick and ducks 3 dB when it hits.
- Hats 8 dB under the snare. Keys 4 dB under the snare. Keep most energy below 250 Hz but leave the snare its crack at 3 to 4 kHz.

## Avoid

- Long snares, long reverbs, clean modern kicks, straight sixteenth hats.
- Chords held for the whole bar under everything; trap-style hat rolls.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_boom_bap_v2` | -15.5 | humanised |
| `snare` | `snare_boom_bap_v2` | -15 | 10 ms late; humanised; with `plate` (decay 0.35, mix 0.1, tail 0.3) |
| `ghost` | `snare_boom_bap_v2` | -27 | 12 ms late |
| `hat` | `hat_closed_v2` | -23 | humanised |
| `open_hat` | `hat_open` | -24 |  |
| `rim` | `snare_rim_v2` | -24 | 8 ms late |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `bass` | `bass_sub_moog`, `bass_ks_muted_v2`, `bass_fm` | -18 | mono line, glide 0.015 s; ducks 3.5 dB under `kick` | none |
| `keys` | `keys_fm_epiano_v2`, `keys_modal_vibes`, `keys_ks_nylon_v2` | -19 | chords / poly | `lowpass` (fc 5200, order 2), `saturate` (drive_db 5, kind tape), `room` (mix 0.18) |
| `pad` | `pad_sub_strings`, `pad_wt_evolving` | -26 | chords / poly | `lowpass` (fc 3500, order 2) |
| `lead` | `keys_modal_vibes`, `lead_fm_brass_v2`, `keys_modal_kalimba` | -21 | chords / poly | `room` (mix 0.2) |

## Buses and targets

- `drums` bus: `sp1200` (drive_db 5.0, mix 0.38), `compress` (threshold -16, ratio 3.0, attack 0.02, release 0.12, makeup 2.5)
- energy targets (percent): sub 8 to 45, bass 25 to 62, mid 10 to 42, presence 1.5 to 14, air 0.8 to 10

## A typical form

intro (2 bars) → verse (8 bars) → hook (8 bars) → verse (8 bars) → hook (8 bars) → outro (2 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("boom_bap")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
