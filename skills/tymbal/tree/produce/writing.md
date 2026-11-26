# Writing: rhythm, harmony, melody, form

Use the genre page first when one exists. This page is what holds across styles, and what to do without a pack.

## Start from the brief

- **Where is the energy supposed to be?** A bed under a voice is flat on purpose. A sting is one gesture. A
  trailer is one long rise to a hit. A beat is a loop that must not bore. Decide the shape before the notes.
- **Length decides the form.** Under 10 s: one idea and an ending. 15 to 30 s: opening, build, payoff, tail.
  A loop: 4 or 8 bars that return to bar 1 without a seam (`loop=True`).
- **Tempo and key.** Pick the tempo from the style or from the picture (`deliver/video.md`). Minor for tension,
  weight and cool; major for warmth and ease. Keep bass roots between E1 and E2 so the low end is audible and
  controlled; a root below about 40 Hz disappears on most speakers.

## Rhythm

- A groove is a kick pattern, a backbeat and a subdivision. Decide which of the three carries the interest and
  keep the other two simple.
- Velocity is rhythm. Accents on some hits and ghost notes on others make a pattern move; equal velocities
  sound like a machine. Use `X`, `x` and `o` in `steps()` and `humanize()` on hats and percussion.
- Timing is feel: a snare 8 to 15 ms late is laid back, hats with swing shuffle, a bass slightly behind the
  kick sounds heavy. Keep the kick on the grid.
- Change something every 2 or 4 bars: one extra kick, a missing hat, a fill. Never the same bar eight times.
- Silence is the strongest fill. Drop the drums for the last beat before a section starts.

## Harmony

- Few chords. One or two for club music, four for songs. Change chords on bar lines unless the style says otherwise.
- Voice chords in the middle (C3 to C5), leave the root to the bass, and move each note as little as possible
  from one chord to the next: use `inversion=` in `chord()` so the top note stays near where it was.
- Sevenths and ninths sound warm and jazzy, bare fifths hard and open, sus chords unresolved, added ninths bright.
- Tension before a new section: the dominant (V, major even in a minor key), or simply removing the bass.

## Melody

- One motif of three to seven notes. State it, repeat it, change its ending, repeat it higher. That is a tune.
- Mostly steps, one leap, and after a leap move back the other way. End phrases on a chord tone, held.
- Leave gaps so that something else can answer: call and response between two sounds is more interesting
  than one sound playing all the time.
- Keep the melody in a register nothing else occupies, and out of 2 to 4 kHz if a voice will speak over it.

## Form and build

- Build by adding and removing layers, not by turning everything up. Order of entry matters: the thing that
  enters last is what the listener notices.
- Mark a section change with at least two events at once: a new layer plus a crash or impact, or a drop-out
  plus a riser before it.
- Automate volume for the large shape: `track.gain()` to bring a part in, `session.gain()` for the whole arc.
  An opening that is 6 dB under the climax leaves room for the climax.
- End on purpose: a held final chord with a tail, a hard stop on a beat, or a loop point. Never just the end of the buffer.

## Before you render, check

- Does every track have a reason to exist? Mute in your head; if nothing is lost, delete it.
- Is there a moment with nothing but one or two elements? There should be.
- Is the bass playing a different rhythm from the kick, or the same rhythm on purpose?
- Could someone hum the motif after one hearing?

To keep a track moving, use the moves in `moves.md`: fills, a breath before a drop, risers, sweeps, varied
patterns and call and answer.
