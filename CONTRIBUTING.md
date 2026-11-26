# Contributing

Thanks for wanting to add to Tymbal. Three rules shape every contribution.

## 1. Every sound is code

No samples, no impulse responses, no downloaded models, no reference recordings. If a sound is modelled on a
real instrument or machine, work from written documentation and cite it in the preset's `source` field.

## 2. A person's ear decides

A new or changed sound is `pending` until a person has heard it in a listening room and marked it good
(`skills/tymbal/tree/deliver/listening-room.md`). Pull requests may add pending presets; they join the
approved library after a maintainer has listened.

An approved sound must not change. Each one carries a fingerprint, and `tests/test_fingerprints.py` fails if
a code change alters it. When you add an engine parameter, its default must reproduce today's output exactly.
To improve an approved sound, add a new preset `<id>_v2` with `supersedes` set.

## 3. Tests first

```bash
pip install -e ".[dev]"
python -m pytest -q
```

Write the failing test before the code. For a sound fix, state the complaint as a measurement
(`tymbal.measure`) and assert that it moves the right way. Every example in the skill pages is executed by
`tests/test_skill_docs.py`; mark runnable blocks with `# runs` on their first line.

After changing a genre pack or the library, regenerate the pages that mirror them:

```bash
python scripts/build_skills.py
```

## Where things live

| Path | What |
|---|---|
| `src/tymbal/core.py`, `synths/`, `drums.py`, `fx/` | the sound engine |
| `src/tymbal/presets/data/` | the library, one JSON file per sound |
| `src/tymbal/session.py`, `compose.py` | tracks, patterns, sections, mix and master |
| `src/tymbal/genres/data/` | genre packs: kit, groove, palette, mix targets, writing rules |
| `src/tymbal/measure.py` | loudness, peaks, the mix report, descriptive metrics |
| `src/tymbal/video.py`, `deliver.py`, `listening/` | picture sync, previews, listening rooms |
| `skills/tymbal/` | the skill tree an agent reads |
| `skills/tymbal/examples/` | one session per genre pack; they ship with the skill |
