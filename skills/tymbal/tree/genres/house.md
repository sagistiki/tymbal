# House

Tempo 118 to 128 BPM, usually 124. Swing 54 percent.
Master to -13.5 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `house.py`: House, 124 BPM, F minor, 4-bar intro + 8 bars.

## Rhythm

- Four on the floor. Clap on beats 2 and 4. Open hat on every off-beat.
- Closed hats or shaker on sixteenths with a little swing (53 to 56 percent) and uneven velocity: the shuffle is the feel.
- The bass avoids the kick: it plays on the off-beats and the sixteenths around them, and bounces by octaves.

## Harmony

- Seventh chords, minor or major: i7, iv7, bVImaj7, bVII6 or the same in a major key. Two to four chords, each for a bar or two.
- Stabs are chord hits on off-beats and syncopations, short and repeated.

## Melody

- The chord stab rhythm is the hook: two or three hits a bar on off-beats, the same every bar, with one change at the end of every fourth bar.
- A lead, if any, is a short riff of three or four notes.

## Sound

- Round kick with a soft click; bright, tight clap; hollow organ or piano-like stabs; warm pad high-passed at 200 Hz.
- Sidechain everything musical to the kick so the track breathes with it.

## Mix

- Kick loudest; bass 3 dB under; clap and stabs about 4 dB under the kick; open hat just under the clap.
- Leave the region below 60 Hz to the kick alone.

## Avoid

- Half-time snares, 808 slides, trap hat rolls; a bass note on every kick.
- Too many chords; long melodies.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_house` | -14.5 |  |
| `clap` | `clap_house` | -16 |  |
| `hat` | `hat_trap` | -22.5 | humanised |
| `open_hat` | `hat_house_open` | -20.5 |  |
| `shaker` | `hat_shaker` | -25 | humanised |
| `rim` | `snare_rim_v2` | -24 |  |
| `conga` | `perc_conga` | -23 |  |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `bass` | `bass_house_organ`, `bass_sub_moog`, `bass_fm_slap` | -18.5 | mono line; ducks 6 dB under `kick` | none |
| `keys` | `keys_house_organ`, `keys_80s_poly`, `keys_fm_epiano_v2` | -16 | chords / poly; ducks 4 dB under `kick` | `peak` (f0 2500.0, q 0.8, gain_db 3.0), `room` (mix 0.15) |
| `pad` | `pad_80s_juno`, `pad_sub_strings` | -24 | chords / poly; ducks 6 dB under `kick` | `highpass` (fc 200.0, order 2) |
| `lead` | `keys_modern_pluck`, `lead_analog_soft`, `keys_modal_vibes` | -19.5 | chords / poly; ducks 3 dB under `kick` | none |

## Buses and targets

- `drums` bus: `compress` (threshold -15, ratio 2.5, attack 0.02, release 0.12, makeup 1.5)
- energy targets (percent): sub 12 to 58, bass 18 to 58, mid 8 to 42, presence 1 to 14, air 0.8 to 14

## A typical form

intro (16 bars) → groove (16 bars) → break (8 bars) → groove (32 bars) → outro (16 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("house")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
