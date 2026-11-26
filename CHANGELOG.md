# Changelog

## 0.2.0

Harder sounds and natural ones, knobs on them, and music that does not sit still.

- Sound families: one approved sound with 3 or 4 macros (`bright`, `dirt`, `width`, `motion`, `length`, `punch`,
  `depth`, `pitch`). Each macro is tied to a measurement; a person approved its centre and both ends.
  `s.track(..., macros={"dirt": 0.8})`.
- Sixteen aggressive families: hard kick, DnB kick and snare, metal hats, phonk cowbell, reese, wobble, growl,
  phonk 808, acid, supersaw, hoover, rave stab, dark pad, noise atmosphere, hard riser.
- Thirteen new effects: filter sweep, wavefolder, multiband drive, clipper, OTT, formant (talking) filter, flanger, comb, ring
  modulator, frequency shifter, pump, stutter, tape stop.
- A wavefolder inside the subtractive oscillator, and a two-operator FM drum voice.
- Resampling: `s.bounce(...)` renders tracks into a clip to slice, chop, reverse, pitch and stutter. The material
  is always synthesised here.
- Effect times as note values that follow the tempo (`"1/8d"`), in sessions and inside presets.
- `measure.motion`: how much a sound moves over time.
- An acoustic engine: struck, plucked, bowed and blown instruments as sums of partials placed by their physics,
  with velocity that opens the tone, players who drift, air in the winds and a room around the piano.
- Twelve acoustic families: piano, nylon and steel guitar, upright bass, string section, cello, flute, clarinet,
  brushes, cajón, frame drum, tambourine.
- Moves (`tymbal.moves`): vary a groove bar to bar, half time, double time, fills, a breath before the drop,
  risers that land on the bar, filter sweeps, call and answer.
- Sub-styles inside a genre (`genres.get("techno", style="acid")`) and default knobs for each part.
- Eight new genres: hard techno, drum and bass, dubstep, phonk, solo piano, folk, ambient, jazz and bossa nova.
- 32 worked examples (from 8), each with its key, tempo, form, the moves it uses and why it works.
- The arena: two whole tracks for one brief, level-matched and blind, the listener picks one.
- 137 approved sounds (from 109).

## 0.1.0

First release.

- Five synth engines (subtractive, FM, wavetable, plucked string, modal), a synthesized drum machine, and effects:
  plate and FDN reverbs, gated reverb, rumble, delay, chorus, ensemble, phaser, tape, tremolo, saturation,
  bit reduction, EQ, compressor, sidechain, gate, true-peak limiter.
- A library of presets, each approved by ear in a listening room and locked by fingerprint.
- Sessions: tracks, patterns, sections, per-track cache, mixing by loudness budget, ducking, automation, master.
- A mix report in plain words and a spectrogram image, for agents that cannot hear.
- Eight genre packs with example tracks: boom-bap, trap, lo-fi, techno, house, synthwave, cinematic, background.
- Music to picture: scene-cut detection, tempo fitting, muxing, slide decks.
- A skill tree for coding agents; its runnable examples are executed by the test suite.
- Four before/after pairs: the same request run by an agent with and without the skill, both programs included.
- A landing page for GitHub Pages (`site/`), built from the examples by `scripts/build_site.py`.
