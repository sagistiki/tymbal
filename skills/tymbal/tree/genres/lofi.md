# Lo-fi

Tempo 68 to 88 BPM, usually 78. Swing 60 percent.
Master to -16 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `lofi.py`: Lo-fi, 78 BPM, Ab major, 8 bars, with a vinyl-crackle track written on the spot.

## Rhythm

- Slow and lazy: 68 to 88 BPM, swing about 60 percent, the snare 15 ms late, the kick sometimes a touch early.
- Simple boom-bap skeleton with soft sounds; hats quiet and uneven, or a shaker instead.
- Nothing lands exactly on the grid: humanise timing and velocity on every drum.

## Harmony

- Major-seventh and minor-ninth chords in a descending or circular loop: IVmaj9, iii7, ii9, V13 is the classic.
- Four bars, repeated. Close voicings in the middle register, rolled slightly from bottom to top.

## Melody

- Sparse and half-remembered: three or four notes from the major pentatonic, with long gaps. Many bars have no melody.
- The chords are the hook; the melody only decorates.

## Sound

- Everything passes through tape: wow and flutter on the keys, saturation on the drums, the top rolled off above 10 kHz.
- Add a quiet bed of vinyl crackle and hiss, written as its own track.
- Soft, dull drums: low-passed kick, papery snare or a rim click.

## Mix

- Quieter master than other styles: about -16 LUFS, with dynamics left in. Keys are the loudest musical element, drums just under.
- Bass round and low-passed, ducking gently under the kick.

## Avoid

- Bright hats, crisp snares, tight timing, wide stereo supersaws, big reverbs.
- Busy melodies; a loud master.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_lofi` | -17 | humanised |
| `snare` | `snare_lofi` | -17.5 | 16 ms late; humanised |
| `rim` | `snare_rim_v2` | -24 | 12 ms late |
| `hat` | `hat_closed_v2` | -27 | humanised; tuned: decay 0.02 |
| `shaker` | `hat_shaker` | -28 | humanised |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `keys` | `keys_lofi_ep`, `keys_fm_epiano_v2`, `keys_ks_nylon_v2` | -17 | chords / poly | `room` (mix 0.15) |
| `bass` | `bass_sub_moog`, `bass_analog_deep` | -19.5 | mono line, glide 0.02 s; ducks 3 dB under `kick` | `lowpass` (fc 900, order 2) |
| `pad` | `pad_wt_evolving`, `pad_80s_juno` | -28 | chords / poly | `lowpass` (fc 2200, order 2) |
| `lead` | `keys_modal_kalimba`, `keys_modal_vibes`, `keys_ks_nylon_v2` | -22 | chords / poly | `tape` (wow 0.3, flutter 0.1, drive_db 3.0, lowpass 5000.0), `room` (mix 0.2) |

## Buses and targets

- `drums` bus: `tape` (wow 0.12, flutter 0.04, drive_db 4.0, lowpass 7500.0)
- master: `lowpass` (fc 11000.0, order 2)
- energy targets (percent): sub 4 to 42, bass 22 to 66, mid 12 to 55, presence 0.3 to 10, air 0.02 to 6

## A typical form

intro (4 bars) → a (8 bars) → b (8 bars) → a (8 bars) → outro (4 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("lofi")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
