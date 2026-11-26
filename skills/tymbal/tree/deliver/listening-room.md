# The listening room

You cannot hear, so a person decides what is good. A listening room is a page of level-matched clips where
they mark each one good, so-so or no and write a note. Sounds marked good become `approved` and join the
library; the rest are fixed or dropped.

Use it when you have designed sounds worth keeping, when the person wants to choose between versions, or when
they say something sounds wrong and you want to show a fix next to the original.

## Build one

```python
from tymbal import audition, listening, presets

clips = []
for pid in ("my_pluck", "my_pluck_v2"):
    p = presets.get(pid)
    clips.append({"id": p.id, "section": p.role, "title": p.title, "engine": p.kind, "desc": p.character,
                  "audio": audition.clip(p)})                      # the role's fixed phrase, level-matched
page = listening.build(clips, "out/listen", "Plucks, round 1", [{"id": "keys", "title": "Keys", "note": ""}])
```

- Every sound of a role plays the same phrase, at the same loudness, so only the sound differs.
- To compare two versions in one row, give the clip `"alt": other_audio` and `"labels": ["new", "old"]`: the
  page shows a switch that keeps the playback position. Add `"prev_note"` to show what they said last time.
- The page is a local file; marks are kept in the browser and exported with its download button as
  `ratings.json`. In Claude's apps you can publish it as an artifact with a database so you can read the marks yourself.

## Turn marks into statuses

```python
from dataclasses import replace
from tymbal import audition, presets

p = presets.get("my_pluck_v2")
presets.save(replace(p, status="approved", note="", fingerprint=audition.lock(p)), user=True)
```

- good: `approved`, with a fingerprint so later changes to the code cannot alter it unnoticed.
- so-so: stays `pending`. Change it in the direction of the note, as a new preset `<id>_v2` with
  `supersedes=<id>`, and show both next time. Move a little: "more distortion" on a sound they liked means a few dB.
- no: `rejected`. Keep the file as a record; it is never offered again.

## Turning a note into a change

State the note as a measurement, change the sound, and check the number moved before you ask them to listen again.

| They say | Measure | Usual fix |
|---|---|---|
| thin | energy from 80 to 300 Hz (`M.band_db`) | lower filter brightness, add a sub or body resonance, softer attack |
| sharp, harsh | energy above 5 kHz | lower `bright` or the modulation index; a high-shelf cut |
| too long | `M.decay_time` | shorter decay and release |
| weak | level under the note, stereo width | sub oscillator, unison, drive |
| sounds like a hit | `M.onset_share`, decay time | longer partial decays, a slower attack, less knock |
| the envelope is odd | level over time around note-off | one voice instead of detuned unison; equal decay and release |
| out of tune | `M.f0` of left and right separately | stereo detune under 3 cents; detune in cents, not Hz |
| too clean | energy from 150 Hz to 1 kHz, crest factor | saturation, bit reduction, a mid boost |
