# Synthwave (80s)

Tempo 84 to 120 BPM, usually 104. Swing 50 percent (straight).
Master to -14 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `synthwave.py`: Synthwave, 104 BPM, A minor, 4-bar intro + 8-bar chorus.

## Rhythm

- Straight and driving: kick on 1 and 3 (or four on the floor), gated snare on 2 and 4, hats in eighths or sixteenths.
- The bass is a sixteenth-note or eighth-note pulse on the root, jumping an octave, tight and unbroken.
- A tom fill of three or four descending electronic toms leads into each new section.

## Harmony

- Minor or major, four chords, one per bar: vi, IV, I, V or i, bVI, bIII, bVII. Triads and add9 chords rather than jazz voicings.
- The pad holds each chord for the whole bar; the brass stab punches it on top.

## Melody

- A singable lead in long notes over the chorus, minor pentatonic with the sixth as a passing note; end phrases on a held note with vibrato.
- Brass stabs answer the lead in the gaps, on the chord's top notes.

## Sound

- Analog poly pad with chorus; pulse bass; brass stab; sync or square lead with echo; gated reverb on snare and toms.
- Everything is a little wide and wet, except the bass and kick, which stay dry and centred.

## Mix

- Snare is as loud as the kick or louder: it is the signature. Lead on top in the chorus. Bass 2 dB under the kick.
- Chorus and hall on the musical parts; keep the gated reverb's cut-off clean by not adding hall to the drums.

## Avoid

- Swing, trap hats, 808 slides, modern supersaw drops, long un-gated snare tails.
- Jazz chords; lo-fi tape wobble.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `kick` | `kick_80s` | -15 |  |
| `snare` | `snare_80s_gated` | -14.5 |  |
| `clap` | `clap_80s` | -20 |  |
| `hat` | `hat_80s_closed` | -23 | humanised |
| `open_hat` | `hat_80s_open` | -22 |  |
| `tom` | `tom_80s` | -17 | tuned: f0 150.0 |
| `tom_low` | `tom_80s` | -17 | tuned: f0 105.0 |
| `tom_high` | `tom_80s` | -17.5 | tuned: f0 205.0 |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `bass` | `bass_80s_arp`, `bass_fm_slap`, `bass_analog_sh` | -17 | mono line; ducks 4 dB under `kick` | none |
| `pad` | `pad_80s_juno`, `pad_80s_ob` | -21 | chords / poly | none |
| `keys` | `keys_80s_brass`, `keys_80s_poly`, `keys_fm_crystal` | -19 | chords / poly | `hall` (mix 0.15) |
| `lead` | `lead_80s_sync`, `lead_80s_square`, `lead_analog_fifth` | -18.5 | mono line, glide 0.04 s | `hall` (mix 0.2) |

## Buses and targets

- energy targets (percent): sub 6 to 48, bass 18 to 58, mid 12 to 55, presence 1.2 to 16, air 0.5 to 14

## A typical form

intro (4 bars) → verse (8 bars) → chorus (8 bars) → verse (8 bars) → chorus (8 bars) → outro (4 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("synthwave")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"kick": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
