# Effects

An effect chain is a list of `(name, arguments)` pairs, run in order. Chains go on a track (`fx=`), a bus
(`s.bus`), the master (`s.master`), or inside a preset.

## Order

Source, then tone (filter, EQ), then drive (saturation), then movement (chorus, phaser, tremolo), then echo
(delay), then space (reverb). Dynamics (compressor) usually on a bus. Break the order on purpose only:
saturation after reverb is the techno rumble; a gate after reverb is the 80s snare.

## Space

| Effect | Arguments (defaults) | Use |
|---|---|---|
| `room` | `mix=0.18` | short, tight; drums, plucks, anything that should stay close |
| `plate` | `decay=0.6, damping=0.35, predelay=0.012, size=1.0, mix=0.25, lowcut=180, highcut=9000` | dense and bright; snares, claps, vocals-like leads |
| `hall` | `mix=0.28` | 2.6 s; pads, strings, cinematic |
| `cathedral` | `mix=0.35` | 6.5 s, dark; bells, impacts, endings |
| `fdn_reverb` | `rt60=1.6, size_ms=22, damping=0.3, predelay=0.01, mix=0.25, lowcut=150, highcut=10000` | any space you need to specify |
| `gated_reverb` | `decay=0.75, hold=0.25, mix=0.5` | big plate cut by a gate: 80s snare and toms |
| `rumble` | `rt60=1.1, drive_db=12, lowpass=180, level_db=-9` | the kick's own reverb, squashed, distorted, low-passed: techno |

## Echo

`delay` (in a session, times can be note values that follow the tempo: `"1/8d"`, `"1/4"`, `"1/8t"`): `time_l=0.375, time_r=None, feedback=0.4, lowpass=5000, highpass=200, pingpong=False, drive=0.0, wow=0.0, mix=0.3`

Times are in seconds: compute them from the tempo. A dotted eighth is `3 * session.step`, a quarter is
`session.beat`. `pingpong=True` bounces left and right. `drive` and `wow` make it a tape echo.

## Movement

| Effect | Arguments | Use |
|---|---|---|
| `chorus` | `rate=0.6, depth_ms=3.0, mix=0.5` | width and shimmer on pads and keys |
| `ensemble` | `mix=0.55` | string-machine triple chorus |
| `phaser` | `rate=0.3, fmin=300, fmax=2400, stages=6, feedback=0.5, mix=0.5` | slow sweep on pads, clav, 70s keys |
| `tremolo` | `rate=5.0, depth=0.5, pan=0.0` | volume pulse; `pan=0.8, depth=0` is an auto-pan |
| `tape` | `wow=0.25, flutter=0.1, drive_db=4.0, lowpass=9000` | pitch wobble, saturation, dull top: lo-fi |
| `widen` | `amount=0.3` | more side signal; check the report's width afterwards |
| `growl` | `rate=27, depth=0.28, decay=1.2` | fast flutter that dies away: braams |

## Tone

| Effect | Arguments | Use |
|---|---|---|
| `lowpass` | `fc=8000, order=2` | push something back, remove fizz |
| `highpass` | `fc=80, order=1` | clear the low end for kick and bass |
| `peak` | `f0=1000, q=1.0, gain_db=0.0` | a bell boost or cut |
| `lowshelf`, `highshelf` | `f0, q=0.7, gain_db` | tilt lows or highs |

## Drive

| Effect | Arguments | Use |
|---|---|---|
| `saturate` | `drive_db=6.0, kind="tanh", mix=1.0` | `tanh` hard and even, `tube` warm and asymmetric, `tape` soft with less top, `clip`, `fold` |
| `bitcrush` | `bits=12, rate=26040` | lower resolution and sample rate |
| `sp1200` | `drive_db=6.0, bits=12, rate=26040, lowpass=11000, mix=0.4` | tape plus a parallel 12-bit copy: old sampler drums |

## Dynamics

| Effect | Arguments | Use |
|---|---|---|
| `compress` | `threshold=-18, ratio=4.0, attack=0.01, release=0.12, knee=6.0, makeup=0.0, mix=1.0` | bus glue (ratio 2 to 3, attack 20 ms) or smash (ratio 8, attack 1 ms, `mix=0.4`) |
| `duck` | `depth_db=9.0, attack=0.004, release=0.18` | sidechain; on a track use `duck=("kick", dB)` instead |
| `gate` | `threshold_db=-30, hold=0.2, release=0.03` | cut tails |
| `limit` | `ceiling_db=-1.0` | the master already does this |

## Recipes

- **Dub stab**: `saturate` 8 dB, `highpass` 250, `delay` dotted eighth ping-pong feedback 0.5, `hall` 0.15.
- **Wide pad**: `highpass` 180, `chorus` 0.3, `hall` 0.3.
- **Dusty keys**: `lowpass` 5000, `saturate` tape 5 dB, `room` 0.18.
- **Lo-fi anything**: `tape` wow 0.3, `lowpass` 4000.
- **Drum bus, punchy**: `compress` threshold -16, ratio 3, attack 0.02, release 0.12, makeup 2.5.
- **Lead that sits back**: `delay` quarter note mix 0.2, `plate` mix 0.2, no chorus.
