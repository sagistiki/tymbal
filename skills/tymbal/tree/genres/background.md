# Background for presentations and podcasts

Tempo 84 to 116 BPM, usually 100. Swing 50 percent (straight).
Master to -18 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `background.py`: Background bed for a presentation or podcast: D major, 100 BPM, 8 bars, nothing that competes with a voice.

## Rhythm

- Light and steady: an eighth-note ostinato on a soft pluck or mallet carries the pulse. Drums, if any, are a shaker, a rim click and a soft kick on 1 and 3.
- No fills, no drops, nothing that makes a listener look up from the speaker.

## Harmony

- Major key or a gentle minor. Four chords that loop without a strong cadence: I, V over its third, vi7, IVadd9.
- Keep voicings in the middle register; no thick low chords.

## Melody

- No lead melody under speech. The ostinato pattern is the only tune, and it changes one note per bar at most.
- If there is a pause in the speech (a title card, a transition), a three-note phrase may answer it.

## Sound

- Soft attacks, warm sustains: marimba, kalimba, nylon string, warm pad, round bass.
- Dip the mix 2 to 3 dB around 3 kHz, where speech is understood.

## Mix

- Quiet master, about -18 LUFS: it is a bed. Under a voice it is turned down further by ducking.
- Pad and pluck carry it; bass is felt more than heard; percussion barely there.

## Avoid

- Anything dramatic: risers, impacts, loud snares, sudden stops, big dynamic swings.
- Bright leads and busy bass in the speech range.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_soft_acoustic_v2` | -21 |  |
| `rim` | `snare_rim_v2` | -26 |  |
| `shaker` | `hat_shaker` | -27 | humanised |
| `hat` | `hat_closed_v2` | -30 | humanised |
| `clap` | `clap_808` | -27 |  |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `keys` | `keys_modal_marimba`, `keys_modal_kalimba`, `keys_ks_nylon_v2`, `keys_fm_epiano_v2` | -17.5 | chords / poly | `delay` (time_l 1/8, time_r 1/8d, feedback 0.25, lowpass 3500, mix 0.18), `room` (mix 0.2) |
| `pad` | `pad_sub_strings`, `pad_80s_juno`, `pad_wt_evolving` | -23 | chords / poly | `highpass` (fc 160.0, order 2), `hall` (mix 0.25) |
| `bass` | `bass_sub_moog`, `bass_ks_muted_v2` | -25 | mono line, glide 0.01 s | `lowpass` (fc 700, order 2) |
| `lead` | `keys_modal_vibes`, `keys_modal_kalimba` | -23 | chords / poly | `hall` (mix 0.25) |

## Buses and targets

- master: `peak` (f0 3000.0, q 0.7, gain_db -1.5)
- energy targets (percent): sub 0.5 to 30, bass 18 to 62, mid 18 to 68, presence 0.15 to 12, air 0.05 to 8

## A typical form

intro (4 bars) → bed (16 bars) → lift (8 bars) → bed (16 bars) → out (4 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("background")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
