# Designing a sound

Do this when no approved preset fits. Start from the nearest preset and change it with `params=`; build from
nothing only when the sound is of a different kind. A new sound is unheard: say so when you deliver, and
offer a listening room (`deliver/listening-room.md`) if the person wants to keep it.

## Which engine

| You want | Engine | `kind` |
|---|---|---|
| Analog-style bass, lead, pad, brass, pluck; anything with a filter sweep | subtractive | `sub` |
| Electric piano, bell, glass, hard digital bass, organ | FM | `fm` |
| Evolving or vocal pads, formant leads, growling bass, glassy plucks | wavetable | `wt` |
| Acoustic instruments that should sound played: piano, guitars, upright bass, strings, flute, clarinet | acoustic | `acoustic` |
| Plucked strings: guitar, harp, pluck bass | plucked string | `ks` |
| Struck bars and bells: marimba, vibraphone, kalimba, big bells | modal | `modal` |

## Using a patch

```python
# runs
from tymbal.session import Session
patch = {"kind": "sub",
         "params": {"osc1": "saw", "osc2": "pulse", "osc2_lv": 0.6, "unison": 2, "detune": 10,
                    "cutoff": 500, "res": 0.3, "env_amt": 3.5, "fd": 0.2, "fs": 0.1, "ad": 0.5, "as_": 0.2, "ar": 0.3},
         "chain": [["chorus", {"mix": 0.25}]]}
s = Session(bpm=110); s.section("a", 1)
s.track("pluck", patch, level=-18).at(0, [(0, 2, "A3", 0.9), (4, 2, "C4", 0.8), (8, 4, "E4", 0.9)])
assert s.render().report["problems"] == []
```

Or retune a library sound for one track: `s.track("bass", "bass_sub_moog", params={"cutoff": 260, "res": 0.4})`.

A misspelt parameter is an error, not a silent no-op.

## Subtractive (`sub`)

Two oscillators plus sub and noise, into a filter with its own envelope, into an amplifier envelope.

| Parameter | Meaning |
|---|---|
| `osc1`, `osc2` | `saw`, `pulse`, `tri`, `sine`. `osc1_lv`, `osc2_lv`: levels. `osc2_semi`, `osc2_cents`: detune of the second |
| `pw`, `pwm`, `pwm_rate` | pulse width (0.5 is square), how far it moves, how fast |
| `sub_lv`, `sub_wave` | a `sine` or `pulse` one octave down. Keep it low on bass notes under F1 |
| `noise_lv` | white noise in the mix |
| `unison`, `detune`, `spread` | voices per note, their spread in cents, their stereo width. 1 voice is mono and tight; 5 to 7 at 20 to 30 cents is a supersaw |
| `filt` | `ladder` (4-pole, fat, with `drive`), `svf` (2-pole, clean), `bp` (band-pass) |
| `cutoff`, `res` | filter frequency in Hz at middle C, resonance 0 to 1 |
| `env_amt` | how many octaves the filter envelope opens the filter |
| `keytrack` | how much the cutoff follows the pitch: 0 none, 1 fully |
| `fa`, `fd`, `fs`, `fr` | filter envelope: attack, decay (seconds), sustain (0 to 1), release |
| `aa`, `ad`, `as_`, `ar` | amplifier envelope, the same four |
| `vel_env`, `vel_amp` | how much velocity opens the filter and raises the level |
| `lfo_rate`, `lfo_cut` | slow filter movement: rate in Hz, depth in octaves |
| `vib`, `vib_rate`, `vib_delay` | vibrato in semitones, its rate, and how long before it starts |
| `drift` | slow random pitch drift in cents; 2 to 5 sounds analog, 0 sounds digital |
| `sync`, `sync_env`, `sync_decay` | hard sync: oscillator 1 becomes a synced saw `sync` semitones up, swept down from `sync_env` more at note start |
| `hpf` | a static high-pass in Hz after the filter: thins a pad so it leaves room for the bass |

Recipes: **bass** cutoff 150 to 300, `env_amt` 3, `fd` 0.15 to 0.3, low `fs`, `sub_lv` 0.5. **Pluck** `as_=0`,
`fd` 0.15 to 0.25, `env_amt` 4 to 5. **Pad** `aa` and `fa` 0.5 to 1.5, `ar` 1.5, unison 3 to 7. **Lead** play
it as a line with `glide`, `vib` 0.15, `res` 0.3. **Brass** `fa` 0.05 to 0.08 so the filter swells in.
**Acid** one saw, `res` 0.85, `env_amt` 3.5, `fd` 0.2, `fs=0`, slides and accents in the notes.

## FM (`fm`)

Four sine operators. An operator either sounds (a carrier) or bends another operator's phase (a modulator).

```python
"params": {
  "ops": [{"ratio": 1.0, "level": 1.0, "d": 3.0, "s": 0.0, "r": 0.3, "vel": 0.3},     # 0: carrier
          {"ratio": 1.0, "level": 1.5, "d": 1.4, "s": 0.08, "r": 0.3, "vel": 0.85},   # 1: modulator of 0
          {"ratio": 1.0, "level": 0.55, "d": 1.8, "s": 0.0, "r": 0.3, "cents": 4},    # 2: second carrier, slightly sharp
          {"ratio": 14.0, "level": 0.9, "d": 0.11, "s": 0.0, "r": 0.1, "vel": 0.9}],  # 3: modulator of 2
  "mod": [[1, 0, 1.0], [3, 2, 1.0]],      # [from, to, amount]; from == to is feedback
  "out": [1, 0, 1, 0]}                     # which operators are heard, and how loud
```

- `ratio`: the operator's frequency as a multiple of the note. Whole numbers are harmonic (1:1 warm, 1:2 hollow,
  1:14 a tine); fractions like 3.5 or 7.07 are bells and metal.
- A modulator's `level` is the modulation index: under 1 mellow, 2 to 3 bright, above 4 harsh. Its envelope
  shapes brightness over time: a fast decay (`d` 0.05 to 0.2) is a pluck or a knock; a slow attack is brass.
- `vel`: how much velocity scales that operator. High on modulators makes hard notes brighter.
- `cents` detunes an operator in proportion to pitch. Avoid `fixed` (Hz): it drifts out of tune on low notes.
- `keyscale`: how much modulation falls on higher notes (0.3 to 0.5 keeps the top from getting harsh).
- `stereo_cents` and `width`: keep `stereo_cents` at 3 or under or the sound reads as out of tune.

## Wavetable (`wt`)

A table of waveforms scanned by `pos` (0 to 1), then a filter and an amplifier.

| Parameter | Meaning |
|---|---|
| `table` | `formant` (a moving resonant peak), `vowel` (u, o, a, e, i), `morph` (sine to hollow to saw), `digital` (glassy comb) |
| `pos`, `pos_env`, `pos_lfo`, `pos_rate` | where in the table; how far an envelope or an LFO moves it; LFO rate in Hz |
| `pa`, `pd`, `ps`, `pr` | the position envelope |
| `unison`, `detune`, `spread` | as in `sub`. For short plucks use `unison: 1`: detuned voices beat inside a short note and distort its envelope |
| `cutoff`, `res`, `env_amt`, `fa` to `fr`, `aa` to `ar` | filter and amplifier as in `sub` |
| `sub_lv`, `sub_oct` | a sine layer: `sub_oct` -1 an octave under, 0 on the note (use 0 for basses) |

## Plucked string (`ks`)

| Parameter | Meaning |
|---|---|
| `exc` | `pluck` (the string pulled to a point and released: warm) or `noise` (a noise burst: bright, thin) |
| `pick` | where it is plucked, 0.1 near the bridge (bright) to 0.5 in the middle (hollow, round) |
| `hard`, `pluck_noise` | how hard the attack is, and how much finger noise rides on it |
| `bright` | how slowly the high harmonics die: 0.2 dull, 0.5 bright |
| `t60`, `ring` | decay time in seconds at C3, and the longest a note may ring |
| `pair_cents` | a second string a few cents sharp: slow beating, like a real course of strings |
| `sub_lv` | a sine under the string for bass weight |
| `damp_on_release`, `release` | stop the string when the note ends (bass, muted guitar) |
| `body` | `[frequency, q, gain_db]` resonances of the instrument's body |

## Modal (`modal`)

`modes` is a list of `[ratio, level, decay_seconds]`: the partials of the struck object.

- Marimba 1 : 3.93 : 9.6, short. Vibraphone 1 : 4 : 10, long, with `trem`. Kalimba 1 : 6.27 : 17.5.
- A church bell: 0.5, 1, 1.2, 1.5, 2, 2.5, 3, 4 with long decays on the low partials; `attack` 0.01 so it
  swells instead of clicking, `beat_hz` 0.4 for the slow beating, `thump: 0`.
- `thump`, `thump_fc`: the mallet's knock. `hard`: how much brighter hard hits are. `fade`: fade at the very
  end, long for sounds that are still ringing when they are cut.

## Acoustic (`acoustic`)

Real instruments as sums of partials, each placed by the physics of its family. For anything that should sound
played by a person: piano, guitars, upright bass, strings, winds. Start from the families (`piano`,
`guitar_nylon`, `guitar_steel`, `bass_upright`, `strings_section`, `cello`, `flute`, `clarinet`).

| `model` | What it is | The parameters that matter |
|---|---|---|
| `struck` | a piano string | `inharm` (stretched partials, 1e-4 to 1e-3), `strings` and `detune_cents` (a course beating slowly), `prompt` (share of the fast first decay), `thump`, `release` (the damper) |
| `plucked` | guitar, bass, harp | `position` (where the string is plucked: near 0 is bright and thin), `polar` (the second, slower decay), `pick_noise`, `body` (resonances: guitars near 100, 200, 400 Hz) |
| `bowed` | violin family | `players` (more than 1 is a section), `vib`, `vib_delay`, `vib_rate`, `attack`, `bow_noise`, `body` (formants near 280, 450, 2500 Hz) |
| `blown` | flute to clarinet | `odd` (1 is a clarinet's closed pipe), `breath`, `chiff`, `attack`, vibrato as bowed |

Shared: `bright` and `vel_bright` (velocity opens the spectrum: play soft notes soft, not just quiet),
`t60` and `t60_track` (low notes ring longer), `hf_damp` (upper partials die first), `humanize` (no two notes
are identical), `width`, `gain`.

What keeps them from sounding electronic (each one came from a listener's note):

| Parameter | What it adds | Where |
|---|---|---|
| `air` | noise inside the low harmonics plus a drifting breathy band between them. A flute without it is a sine | blown 0.6 to 0.9; bowed 0.2 to 0.3 (rosin) |
| `jitter` | each player's own slow wander in pitch (a few cents) and level. Machine-steady is the giveaway | held notes 0.4 to 0.6 |
| `pan_pitch` | low notes left, high notes right, the way a piano sounds from the bench | piano 0.4 to 0.6 |

- A piano needs a room of its own: the `piano` family carries an `fdn_reverb` (about 3 s, 25 % wet, low cut
  140 Hz so the bass stays clear). Dry, it sounds boxed in.
- Strings should be soft on top: little energy above 4 kHz (`bright` 0.25 to 0.3, a cut near 6 kHz), a slow
  `attack` (0.3 s or more) and quiet `bow_noise`. Eight loose players beat six tight ones.

Playing them so they sound played:

- Vary velocity: 0.55 to 0.9 in a phrase, accents on the strong beats. Use `compose.humanize_notes`.
- Strum guitar chords: `chord_notes(..., strum=0.15)` (steps between strings), down strums low to high.
- Let notes overlap a little on piano and strings (`length` a step longer than the gap); release before
  the next chord on guitar unless it should ring.
- Vibrato comes late: leave `vib_delay` at 0.25 s or more; short notes get none.
- Put them in one `room` (`mix` 0.12 to 0.2) on a shared bus so they sound like one place.

## Check a new sound before you use it

Render one note alone and read the numbers:

```python
# runs
import numpy as np
from tymbal import measure as M, synths
from tymbal.core import mtof

x = synths.sub_note({"osc1": "saw", "cutoff": 800, "env_amt": 2.0})(float(mtof(57)), 1.0, 0.9, 0)
assert abs(M.cents(M.f0(x, 220.0), 220.0)) < 10            # in tune
assert np.abs(x).max() < 2.0 and abs(x.mean()) < 0.005      # sane level, no DC
print(round(M.decay_time(x), 2), "s decay;", round(M.centroid(x)), "Hz centroid;", round(M.width(x), 2), "width")
```

`M.band_db(x, lo, hi)`, `M.decay_time`, `M.release_time`, `M.centroid`, `M.crest_db`, `M.width`, `M.onset_share`,
`M.motion` and `M.env_bumps` turn a description into a number: "too thin" is little energy from 80 to 300 Hz, "too
sharp" is too much above 5 kHz, "sounds like a hit, not a bell" is a large `onset_share` and a short decay.

## Families

A family is a preset with a `macros` field: each macro moves several parameters and effect arguments
together, from its low end (0) to its high end (1), as an offset from the preset as written (0.5).

```json
"macros": {
  "bright": {"cutoff": [400, 6000, "log"]},
  "dirt":   {"chain.0.mid_db": [0, 36], "drive": [0, 1]},
  "width":  {"spread": [0, 1], "detune": [2, 25]}
}
```

- A target is a parameter (`"cutoff"`), an FM operator field (`"ops.1.level"`) or an effect argument
  (`"chain.0.mid_db"`). `"log"` moves it by ratios (frequencies, times).
- Several macros may move one target: their offsets add up. Results are kept in range (cutoffs 20 Hz to
  20 kHz, resonance under the filter's bound, levels and mixes 0 to 1).
- Names come from one list, each tied to a measurement that must move by a set amount from 0 to 1:

| Macro | Measured as | Least change |
|---|---|---|
| `bright` | spectral centroid | x 1.3 |
| `dirt` | energy 2 to 8 kHz minus 20 to 500 Hz | + 4 dB |
| `width` | stereo width | + 0.15 |
| `motion` | how much the centroid moves over time (`M.motion`) | x 1.5 |
| `length` | decay time | x 1.5 |
| `punch` | share of the energy in the first 30 ms | x 1.3 |
| `depth` | energy 20 to 100 Hz minus 100 to 2000 Hz | + 4 dB |
| `pitch` | fundamental | x 1.2 |

A person approves a family by listening to its centre and each macro at 0 and at 1
(`audition.lock_points(p)` pins all of them). A macro end they reject gets a narrower range.

## Keeping a sound

```python
from tymbal.presets import Preset, save
save(Preset(id="my_pluck", kind="sub", role="keys", title="My pluck", character="One sentence on what it is for.",
            params=patch["params"], chain=tuple(map(tuple, patch["chain"])), status="pending"), user=True)
```

`user=True` writes to the folder in `$TYMBAL_PRESETS`, or `./tymbal-presets`. It is `pending` until a person
has listened to it and said yes; `python -m tymbal presets` lists approved sounds only.
