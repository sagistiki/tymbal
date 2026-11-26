# Techno

Tempo 126 to 140 BPM, usually 132. Swing 50 percent (straight).
Master to -13 LUFS.
A full example to start from: `examples/techno.py`, in the folder that holds this skill's SKILL.md.

## Rhythm

- Kick on every beat, always. The groove comes from what happens between the kicks.
- Open hat on every off-beat (steps 2, 6, 10, 14), cut short. Closed hats or a shaker on the sixteenths with the off-sixteenths louder.
- Percussion in odd places with delay: a tom or conga on steps 3, 7, 11 or 13, never on the beat. Change it every two or four bars.
- Build by adding and removing layers every 4 or 8 bars, not by changing patterns.

## Harmony

- One chord, or two a tone apart. Minor. The tension comes from filter movement and layering, not from chord changes.
- Stabs are a minor triad or a bare fifth in the middle register.

## Melody

- No melody in the song sense. A stab rhythm of two or three hits per bar on off-beats, or a sixteenth-note acid line of four to six pitches with slides and accents.
- A motif repeats for the whole section and changes only in tone: open the filter, raise the resonance, lengthen the decay.

## Sound

- The kick carries its own rumble: its reverb, squashed and distorted, low-passed around 170 Hz. Nothing else lives below 100 Hz.
- Stabs are hard: saturated, high-passed at 250 Hz, short, with a dotted-eighth ping-pong delay that fills the gaps.
- Everything except the kick ducks under the kick.

## Mix

- Kick is the loudest element by 3 dB or more. Stab and open hat next. Percussion low and wide.
- Loud master: -13 LUFS or hotter is normal here, with tape saturation on the bus.

## Avoid

- Soft, pretty chords and long pads in front; chord progressions; snare on 2 and 4 as the backbone.
- A separate bassline fighting the kick's rumble below 100 Hz.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_techno_v2` | -13.5 |  |
| `hat` | `hat_closed_v2` | -24 | humanised |
| `open_hat` | `hat_open` | -20.5 | tuned: decay 0.09 |
| `clap` | `clap_808` | -18.5 | with `plate` (decay 0.4, mix 0.16, tail 0.4) |
| `snare` | `snare_tight_techno_v2` | -20 |  |
| `shaker` | `hat_shaker` | -25 | humanised |
| `tom` | `perc_tom` | -22 | with `delay` (time_l 1/8d, time_r 1/8, feedback 0.4, lowpass 3000, mix 0.35) |
| `conga` | `perc_conga` | -23 | with `delay` (time_l 1/8d, time_r 1/8, feedback 0.35, lowpass 3500, mix 0.3) |
| `rim` | `snare_rim_v2` | -23 |  |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `stab` | `keys_sub_pluck_v2`, `keys_80s_brass`, `keys_80s_poly` | -14.5 | chords / poly; ducks 7 dB under `kick` | `saturate` (drive_db 10.0, kind tanh), `highpass` (fc 260.0, order 2), `peak` (f0 1400.0, q 1.2, gain_db 4.0), `delay` (time_l 1/8d, time_r 1/8d, feedback 0.5, lowpass 2800, highpass 400, pingpong True, mix 0.4), `hall` (mix 0.16) |
| `bass` | `bass_sub_acid`, `bass_acid_square`, `bass_sub_moog` | -19 | mono line, glide 0.05 s; ducks 6 dB under `kick` | none |
| `pad` | `pad_wt_evolving`, `pad_analog_sweep` | -26 | chords / poly; ducks 6 dB under `kick` | `highpass` (fc 300.0, order 2), `hall` (mix 0.3) |
| `lead` | `lead_wt_formant`, `lead_80s_sync` | -22 | chords / poly; ducks 4 dB under `kick` | none |

## Buses and targets

- master: `saturate` (drive_db 2.0, kind tape)
- energy targets (percent): sub 22 to 70, bass 12 to 48, mid 5 to 38, presence 0.8 to 14, air 0.8 to 14

## A typical form

intro (16 bars) → build (16 bars) → main (32 bars) → break (16 bars) → main (32 bars) → outro (16 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("techno")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
