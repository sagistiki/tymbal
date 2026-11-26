# Trap

Tempo 130 to 150 BPM, usually 140. Swing 50 percent (straight).
Master to -14 LUFS, no bus compressor.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `trap.py`: Trap, 140 BPM half-time, F minor, 2-bar intro + 8 bars.

## Rhythm

- Half-time: the snare or clap lands on beat 3 only (step 8 of a 16-step bar at 130 to 150 BPM).
- Hats in eighths with rolls as the ear-catcher: 16ths, 32nds and sixteenth triplets, with velocity ramping up or down through each roll. One or two rolls per bar, in a different place each bar.
- The kick doubles the 808 on most of its attacks, never on its slides.
- Leave holes: a beat of silence in the drums before a section change does more than a fill.

## Harmony

- Minor key, two to four chords, slow harmonic rhythm. i, iv, bVI and V7 with a flat ninth; the semitone between 5 and b6 is the colour.
- The 808 plays roots and fifths and slides between them; write its slides as part of the melody of the bass.

## Melody

- One motif of four to seven notes that repeats every bar or two with a changed ending; repetition is the hook. Do not wander.
- Use a plucked or struck sound with a clear attack and an echo. Answer the motif an octave higher in the second half.
- Leave beat 3 thin where the snare hits.

## Sound

- The 808 is the loudest element and carries the sub; saturate it so its pitch is audible on a phone.
- Dark and wide: low-pass the melody around 6 kHz, plate and a dotted-eighth ping-pong delay; a quiet low-passed pad underneath.

## Mix

- 808 loudest, then snare and clap, then kick 3 dB under the 808. Hats 6 to 7 dB under the snare.
- Melody 4 dB under the snare. No glue compressor on the master: the 808 would pump everything.

## Avoid

- Long ringing bells that smear into a drone; busy melodies with no repetition; hats at one velocity.
- A kick on every 808 note; four-on-the-floor; bright supersaws.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_trap_punch` | -17 |  |
| `snare` | `snare_trap_v2` | -15 | with `plate` (decay 0.3, mix 0.1, tail 0.3) |
| `clap` | `clap_808` | -18 |  |
| `hat` | `hat_closed_v2` | -21.5 | humanised |
| `open_hat` | `hat_open` | -23 |  |
| `rim` | `snare_rim_v2` | -24 |  |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `bass` | `bass_808`, `bass_808_dist`, `bass_808_clean`, `bass_808_short` | -14 | chords / poly | none |
| `keys` | `keys_ks_harp_v2`, `keys_fm_bell_v2`, `keys_trap_bell`, `keys_modal_kalimba` | -18 | chords / poly | `lowpass` (fc 6500, order 2), `delay` (time_l 1/8d, time_r 1/8d, feedback 0.32, lowpass 3000, pingpong True, mix 0.22), `plate` (decay 0.6, mix 0.2) |
| `pad` | `pad_wt_evolving`, `pad_sub_strings`, `pad_modern_air` | -26 | chords / poly | `lowpass` (fc 2500, order 2), `hall` (mix 0.3) |
| `lead` | `lead_wt_formant`, `lead_fm_brass_v2`, `lead_modern_saw` | -21 | chords / poly | `plate` (decay 0.55, mix 0.2) |

## Buses and targets

- `drums` bus: `compress` (threshold -14, ratio 2.5, attack 0.01, release 0.1, makeup 1.5)
- energy targets (percent): sub 20 to 68, bass 10 to 48, mid 6 to 38, presence 1 to 14, air 1 to 14

## A typical form

intro (4 bars) → hook (8 bars) → verse (16 bars) → hook (8 bars) → outro (4 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("trap")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
