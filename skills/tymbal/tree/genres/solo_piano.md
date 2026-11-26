# Solo piano

Tempo 60 to 90 BPM, usually 72. Swing 50 percent (straight).
Master to -18 LUFS, no bus compressor.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `solo_piano.py`: Solo piano, neo-classical style. A repeating left-hand arpeggio carries the harmony while a slow melody rises to its peak in the third phrase; velocity, not volume, shapes it.
- `solo_piano_lullaby.py`: Solo piano, lullaby. A simple tune in three over one bass note and a soft chord per bar, played gently (velocity 0.4 to 0.6); the repeat is lower and darker, like falling asleep.
- `solo_piano_nocturne.py`: Solo piano, a slow nocturne in a major key. Wide left-hand spreads (root, fifth, tenth) give the sound room; the melody's peak is late, so the last two bars can settle.

## Styles

Open one with `genres.get("solo_piano", style=...)`. Each changes the tempo, some sounds and adds rules:

- `neo_classical` (66 BPM): Repeating left-hand arpeggios (Einaudi-style), the melody in long notes above them.
- `lullaby` (62 BPM): A simple tune in a high register, in 3/4 feel, very soft (velocity 0.4 to 0.6).

## Rhythm

- Rubato in feel: humanize_notes on every part, a little longer notes at phrase ends.
- Left hand on the beats (or arpeggios in eighths), right hand free.

## Harmony

- Diatonic with colour: add9, sus2, maj7; a borrowed iv in a major key for the turn; the bass moves in steps.
- End phrases on a suspension that resolves a beat later; end the piece on the tonic with an added ninth.

## Melody

- One phrase of two bars, answered (moves.answer) and repeated with a change; the top note rises to a peak in the third phrase.
- Double the melody an octave lower in the left hand for the climax only.

## Sound

- One piano, one room. Velocity is the expression: 0.45 to 0.9 inside a phrase.
- Use the piano's depth macro for a darker left hand and its bright macro for a soft top.

## Mix

- Quiet master (-18 LUFS), no glue compressor; let the dynamics breathe.
- Pan nothing: one instrument, one place; the piano's own width is enough.

## Avoid

- Every note at the same velocity.
- Block chords on every beat for the whole piece.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `piano` | `piano` | -16 | chords / poly | `room` (mix 0.18) |
| `piano_low` | `piano` | -18 | chords / poly | `room` (mix 0.18) |

## Buses and targets

- energy targets (percent): sub 0 to 45, bass 8 to 65, mid 15 to 80, presence 0 to 25, air 0 to 15

## A typical form

a (8 bars) → b (8 bars) → a (8 bars) → coda (4 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("solo_piano")
session = s = pack.session(bars=2, seed=1)
pack.part(s, "piano").at(0, [(0, 8, "C4", 0.7), (8, 8, "E4", 0.6)], repeat=2)
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
