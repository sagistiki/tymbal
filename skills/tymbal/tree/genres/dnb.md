# Drum and bass

Tempo 170 to 176 BPM, usually 174. Swing 50 percent (straight).
Master to -14 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `dnb.py`: Drum and bass, liquid style. The two-step stays fixed while ghosts move around it; the chords change every two bars so the bass can sing over them.
- `dnb_jungle.py`: Drum and bass, jungle style. The break is ours, synthesised and then cut up the way jungle producers cut records: re-ordered every bar, the snare slice pitched up 5 and 7 semitones at the end of each phrase.
- `dnb_neuro.py`: Drum and bass, neuro style. Tight dry drums chopped from their own bounce, and a growl that changes its vowel and rhythm every half bar so it talks.

## Styles

Open one with `genres.get("dnb", style=...)`. Each changes the tempo, some sounds and adds rules:

- `liquid` (174 BPM): Lush: maj7 and m9 chords on Rhodes or piano, a string pad, one chord per two bars. Soft round bass, the reese only in the second drop.
- `neuro` (174 BPM): Talking, distorted bass that changes every half bar; drums dry and tight. Pads and chords: neuro is drums and bass.
- `jungle` (165 BPM): Chopped breaks lead: bounce a kick-snare-hat bar and re-order its slices every bar, with rolls and pitched snares. A deep sine sub, dub-style delays on a stab.

## Rhythm

- The two-step: kick on 1 and on the and-of-3 (step 10), snare on 2 and 4 (steps 4 and 12). Everything else is ghosts and hats.
- Ghost snares and a second kick move around every bar or two; chop a bounced break (s.bounce + chops) for the jungle feel.
- The snare is the loudest drum: cracking, high, with body.

## Harmony

- Minor keys; in liquid, ninths and major sevenths over slow chord changes (one chord per two bars).
- In neuro and jungle, harmony is one root; the bass's filter and the chopped break carry the changes.

## Melody

- Sparse: a pad, a few piano or Rhodes notes, a vocal-like formant lead. The bass carries the hook.
- Let the hook breathe: two bars of riff, two bars of space.

## Sound

- Reese bass: two detuned saws beating, a clean sine sub under it, mid-range moved by a filter or phaser.
- Bounce the drums and chop them: re-ordered slices, a snare slice pitched up for the end of a phrase.

## Mix

- Bass ducks under the kick; the snare sits above everything at 2 and 4.
- Pads high-passed above 200 Hz so the sub is alone below.
- Chopped breaks are peaky: master around -14 LUFS, or the limiter flattens every snare.

## Avoid

- Four on the floor.
- A busy chord part fighting the reese in the mids.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_dnb` | -14 |  |
| `snare` | `snare_dnb` | -13.5 |  |
| `hat` | `hat_closed_v2` | -24 | humanised |
| `ride` | `hat_open` | -26 | tuned: decay 0.18 |
| `shaker` | `hat_shaker` | -27 | humanised |
| `impact` | `cine_impact` | -19 |  |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `bass` | `reese`, `bass_sub_moog`, `growl` | -16.5 | mono line, glide 0.03 s; ducks 5 dB under `kick` | none |
| `sub` | `bass_sub_moog` | -19 | mono line | none |
| `pad` | `pad_dark`, `strings_section`, `pad_sub_strings` | -24 | chords / poly | `hall` (mix 0.3) |
| `keys` | `keys_fm_epiano_v2`, `piano` | -21 | chords / poly | `hall` (mix 0.25) |
| `lead` | `lead_wt_formant`, `flute` | -22 | chords / poly | `delay` (time_l 1/8d, time_r 1/4, feedback 0.35, mix 0.25) |

## Buses and targets

- `drums` bus: `compress` (threshold -15, ratio 3.5, attack 0.005, release 0.08, makeup 2.0)
- energy targets (percent): sub 3 to 60, bass 10 to 60, mid 8 to 60, presence 0.3 to 20, air 0.05 to 15

## A typical form

intro (16 bars) → drop (32 bars) → break (16 bars) → drop (32 bars) → outro (16 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("dnb")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
