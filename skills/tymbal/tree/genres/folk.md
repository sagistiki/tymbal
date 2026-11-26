# Acoustic folk

Tempo 80 to 120 BPM, usually 100. Swing 50 percent (straight).
Master to -16 LUFS.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `folk.py`: Acoustic folk, strummed. Down strums on the beats and lighter up strums between them, each strum spread across the strings; the chorus only adds the tambourine and a two-note flute answer.
- `folk_fingerpicked.py`: Acoustic folk, fingerpicked. The thumb alternates between two bass strings on every beat while the fingers pick off-beat treble notes, so one guitar sounds like two parts.
- `folk_waltz.py`: Acoustic folk waltz. Bass on one, chord on two and three, the clarinet's tune answers itself; the last phrase comes after a beat of silence.

## Styles

Open one with `genres.get("folk", style=...)`. Each changes the tempo, some sounds and adds rules:

- `fingerpicked` (88 BPM): Travis picking: thumb on the bass strings on every beat, fingers on the off-beats; no strumming.
- `strummed` (108 BPM): Full strums, chorus louder and with tambourine.

## Rhythm

- Strummed: down strums on the beats, up on the off-beats, accents on 2 and 4; strum chords with strum=0.12 to 0.2 steps.
- Cajon bass tone on 1 and 3, slap on 2 and 4; tambourine on the off-beats in the chorus only.

## Harmony

- Major keys and open chords (G, C, D, Em, Am); I-V-vi-IV or I-IV-V; capo sounds = transpose the whole thing.
- A capo is a transposition: keep the open-chord shapes and move the key with the pitches.

## Melody

- A singable line in a narrow range; flute or clarinet answers the verse.
- Keep the tune inside an octave and a half; the last line comes back to the tonic.

## Sound

- Guitars, upright bass and hand percussion in one room; nothing electronic.
- Fingerpicked parts on nylon, strummed parts on steel; upright bass plays roots and fifths.

## Mix

- Guitar in front, cajon behind it; master around -16 LUFS.
- Upright bass a little under the guitar; flute or clarinet only where the voice would rest.
- High-pass the guitars around 120 Hz when the upright bass plays; the body boom of two instruments piles up below 250 Hz.

## Avoid

- Quantised, equal-velocity strums.
- Effects you would notice.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `cajon` | `cajon` | -17 | humanised |
| `slap` | `cajon` | -19 | humanised |
| `tambourine` | `tambourine` | -24 | humanised |
| `shaker` | `hat_shaker` | -26 | humanised |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `guitar` | `guitar_steel`, `guitar_nylon` | -15.5 | chords / poly | `highpass` (fc 120.0, order 2), `room` (mix 0.15) |
| `picked` | `guitar_nylon`, `guitar_steel` | -17 | chords / poly | `highpass` (fc 120.0, order 2), `room` (mix 0.15) |
| `bass` | `bass_upright` | -19.5 | chords / poly | none |
| `lead` | `flute`, `clarinet` | -20 | chords / poly | `room` (mix 0.2) |
| `pad` | `strings_section` | -24 | chords / poly | `hall` (mix 0.25) |

## Buses and targets

- energy targets (percent): sub 0 to 45, bass 8 to 80, mid 10 to 80, presence 0 to 25, air 0 to 15

## A typical form

intro (4 bars) → verse (8 bars) → chorus (8 bars) → verse (8 bars) → chorus (8 bars) → outro (4 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("folk")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"cajon": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
