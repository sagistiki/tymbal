<p align="center">
  <a href="https://sagistiki.github.io/tymbal/"><img src="docs/brand/banner.png" alt="Tymbal: a synth studio for coding agents. Your agent on the machines. Code that clicks." width="100%"></a>
</p>

<p align="center">
  <a href="https://sagistiki.github.io/tymbal/#listen"><b>Listen to the examples</b></a> ·
  <a href="#install">Install</a> ·
  <a href="#before-and-after">Before and after</a> ·
  <a href="#how-it-works">How it works</a>
</p>

<p align="center">
  <a href="https://github.com/sagistiki/tymbal/actions/workflows/tests.yml"><img src="https://github.com/sagistiki/tymbal/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/licence-MIT-5B3DF5" alt="MIT licence">
  <img src="https://img.shields.io/badge/samples-0-FF5340" alt="0 samples">
</p>

# Tymbal

Tymbal gives your coding agent a synth studio. Ask for a beat, a soundtrack or a bed under your video, and
the agent picks the synths, writes every note, measures the mix and plays the result back in the chat.

Every sound is code. There are no samples, no audio model and nothing to download: six synth engines, a drum
machine and 41 effects, 137 sounds approved by ear, written in Python, with a tree of skills that teaches an agent how to use them.

```text
You:    I made a 30-second advert. Make dramatic background music for it.
Agent:  Here is a 30-second dramatic bed: E minor, 100 BPM, a quiet ticking opening, drums and strings in
        at 0:10, a driving build from 0:14, and the big hit at 0:24 that rings out under your last six
        seconds. It measures -15.3 LUFS with a true peak of -1.3 dBTP and the report shows no problems.
        I have not listened to it, so your ear is the judge.        ▶ advert_drama.mp3
```

## Before and after

The same sentence was sent to the same model twice. The first time it had nothing but Python: no skill, no
hints, one go. The second time it had Tymbal. Nothing was edited afterwards, and both programs are in this
repository so you can read and run them.

**[Play all four pairs side by side on the site](https://sagistiki.github.io/tymbal/#listen)**

| Request | Before: the agent alone | After: with Tymbal |
|---|---|---|
| "I made a 30-second advert. Make dramatic background music for it." | [mp3](docs/before-after/advert/without/music.mp3) · [411 lines](docs/before-after/advert/without/make_music.py) | [mp3](docs/before-after/advert/with/advert_drama.mp3) · [81 lines](docs/before-after/advert/with/advert_drama.py) |
| "Make me a hip-hop beat, boom-bap style, about 20 seconds." | [mp3](docs/before-after/boom-bap/without/beat.mp3) · [249 lines](docs/before-after/boom-bap/without/make_beat.py) | [mp3](docs/before-after/boom-bap/with/gm_boom_bap.mp3) · [69 lines](docs/before-after/boom-bap/with/gm_boom_bap.py) |
| "I have a 25-second product demo video with a voice-over. Make calm lo-fi music to sit under it." | [mp3](docs/before-after/lofi-bed/without/lofi.mp3) · [241 lines](docs/before-after/lofi-bed/without/make_lofi.py) | [mp3](docs/before-after/lofi-bed/with/demo_bed.mp3) · [68 lines](docs/before-after/lofi-bed/with/demo_bed.py) |
| "Make me a dark techno track, about 30 seconds, for the intro of my DJ set." | [mp3](docs/before-after/techno/without/techno.mp3) · [421 lines](docs/before-after/techno/without/make_techno.py) | [mp3](docs/before-after/techno/with/dark_intro.mp3) · [58 lines](docs/before-after/techno/with/dark_intro.py) |

What changes with Tymbal, apart from what you hear:

- **The sounds have been heard.** Alone, the agent invents every instrument from scratch each time and nobody
  has listened to any of them. With Tymbal it chooses from a library in which every sound was approved by a
  person in a listening room.
- **The track is a short file you can read.** About 70 lines of notes, patterns and sections, not 400 lines
  of signal processing. "Make the snare later" is a one-word change.
- **The mix is measured against the style.** Each genre has loudness and spectrum targets. Alone, the same
  model delivered a beat at -9.9 LUFS and a techno intro at -8.2 LUFS; with Tymbal both land on their target.
- **The agent knows the style's rules.** Where the kick goes in boom-bap, why a trap melody needs space, how
  to write a bed that stays out of a voice's way.

## Install

**Claude Code**

```text
/plugin marketplace add sagistiki/tymbal
/plugin install tymbal@tymbal
```

**Other agents** (Codex, Antigravity, Grok, Gemini CLI, Cursor, and anything that reads the open Agent Skills format)

```bash
npx skills add sagistiki/tymbal
```

or copy the folder `skills/tymbal` into your agent's skills folder.

**Python only**, with no agent at all

```bash
pip install "git+https://github.com/sagistiki/tymbal.git"
python -m tymbal presets --role bass
```

Tymbal needs Python 3.10 or newer, and `ffmpeg` for mp3 and video. The skill installs the Python package the
first time it runs.

Tymbal was built and tested with Claude Code. The skill tree is plain Markdown and the engine is a plain
Python package, so nothing in it depends on one agent. If you try it in another agent, please
[open an issue](https://github.com/sagistiki/tymbal/issues) and say how it went.

## What to ask for

- "Make me a boom-bap beat, 90 BPM, dusty, 8 bars that loop."
- "Here is my 30-second advert. Score it: something dramatic, with a hit on the logo."
- "Background music for a 5-slide deck, 6 seconds a slide, calm."
- "A dark techno intro for my set, 30 seconds."
- "Design me an 80s brass stab and let me compare three versions."

## How it works

An agent cannot hear, so Tymbal makes it measure.

1. **Brief.** The agent reads the length, mood and use from your message.
2. **Style.** It reads the page for that genre: rhythm, harmony, melody, sound and mix rules, and what to avoid.
3. **Sounds.** `python -m tymbal presets --role bass --genre trap` lists sounds a person has approved, with a
   sentence on each one's character. If nothing fits it designs a new sound and tells you it is unheard.
4. **Session.** It writes the track as a short Python file: tracks, patterns, sections.
5. **Render.** `python -m tymbal render my_track.py --out out/my_track` writes an mp3, a wav, stems, a report
   and a spectrogram. Only the tracks that changed are rebuilt on the next run.
6. **Report.** Loudness, true peak, limiter work, the energy in five bands against the genre's targets, and a
   list of problems in plain words. The agent fixes them and renders again. It also looks at the spectrogram.
7. **Preview.** The mp3 arrives in the conversation as something you can press play on, with what was
   measured and what is still unheard.

<p align="center"><img src="site/assets/spectrogram.png" alt="Spectrogram of the boom-bap example: a vertical stripe for each drum hit and a warm band of bass along the bottom" width="92%"></p>

A track is a short file. This sketch is five tracks:

```python
from tymbal import genres

pack = genres.get("boom_bap")                      # kit, groove, sounds, mix targets
session = s = pack.session(bars=8, seed=4, name="beat")

pack.drums(s, {"kick":  ["x......x..x.....", "x.....x...x....."],
               "snare": ["....x.......x..."],
               "hat":   ["x.x.x.x.x.x.x.x."]}, bars=range(8))

pack.part(s, "bass").at(0, [(0, 3, "F1", 1.0), (7, 2, "F1", 0.85), (10, 3, "Ab1", 0.9)], repeat=8)
pack.part(s, "keys").at(0, [(0, 6, n, 0.7) for n in ("Ab3", "C4", "Eb4", "G4")], repeat=8)
```

and this is what the agent reads back after rendering it:

```text
$ python -m tymbal render beat.py --out out/beat
rendered: bass, hat, keys, kick, snare
beat: 21.3 s, -14.2 LUFS, true peak -1.3 dBTP, limiter -5.3 dB
energy: sub 35%  bass 50%  mid 9%  presence 3%  air 3%
PROBLEMS:
  - mid holds 8.8% of the energy, outside the target of 10-42%
```

The middle is thin and the limiter is working hard, so the agent lowers the bass, lifts the keys, and renders
again. Only the tracks it touched are rebuilt.

## What is inside

| | |
|---|---|
| **Synth engines** | subtractive (ladder filter, unison, hard sync), FM (four operators, free routing), wavetable (formants, vowels, spectral combs), plucked string, modal (bars and bells), acoustic (piano, guitars, strings, winds) |
| **Drum machine** | kicks, snares, claps, hats, rims, shakers, cowbell, toms, congas, 808, taiko, FM drums, risers, impacts: all synthesized and tunable |
| **Effects** | plate, room, hall, cathedral, gated reverb, rumble, delay, chorus, ensemble, phaser, flanger, comb, tape, tremolo, saturation, wavefolder, multiband drive, clipper, bit crusher, ring modulator, frequency shifter, formant filter, filter sweep, EQ, compressor, OTT, sidechain, pump, gate, stutter, tape stop, true-peak limiter |
| **Families** | one approved sound with 3 or 4 knobs (`bright`, `dirt`, `width`, `motion`, `length`, `punch`, `depth`, `pitch`): reese, wobble, growl, hoover, supersaw, hard kicks, DnB drums and more |
| **Resampling** | bounce tracks to a clip, then slice, chop, reverse, pitch and stutter it |
| **Styles** | boom-bap, trap, lo-fi, techno (hypnotic, acid, industrial), house, synthwave, cinematic, background, hard techno, drum and bass, dubstep, phonk, solo piano, folk, ambient, jazz and bossa nova |
| **Moves** | groove variation, half and double time, fills, a breath before the drop, risers, filter sweeps, call and answer |
| **Session** | tracks, patterns, sections, swing, buses, automation, seamless loops, per-track cache, mastering to a loudness target |
| **Video** | scene-cut detection, tempo fitted to the cuts, hits on the picture, music under the original sound, slide decks |
| **Measurement** | BS.1770 loudness, true peak, band energy, stereo width, decay times, a plain-word mix report, a spectrogram |

## The skill tree

One trunk the agent always reads, and branches it opens only when the task needs them.

```text
skills/tymbal/
├── SKILL.md                    the loop, and what always holds
├── examples/                   one full track per style, to start from
└── tree/
    ├── session.md              the whole API on one page
    ├── genres/                 one page per style
    ├── produce/                writing.md · mix.md
    ├── sound/                  design.md · drums.md · fx.md · library.md
    └── deliver/                preview.md · video.md · listening-room.md
```

The runnable examples in these pages and the eight example tracks are executed by the test suite, so the pages
cannot drift far from the engine.

## A person's ear decides

No sound joins the library because a number looked right. A new sound is `pending` until a person has heard
it in a listening room: a page of level-matched clips, each marked good, so-so or no, with a note. Only
"good" is approved, and an approved sound is then locked by a fingerprint so that later code changes cannot
alter it. You can run a listening room for your own sounds and keep them in your project; see
`skills/tymbal/tree/deliver/listening-room.md`.

## Development

```bash
git clone https://github.com/sagistiki/tymbal.git
cd tymbal
pip install -e ".[dev]"
python -m pytest -q
```

The eight example tracks live in `skills/tymbal/examples/`; `python -m tymbal render skills/tymbal/examples/boom_bap.py`
writes one into `out/boom_bap/`. See
[CONTRIBUTING.md](CONTRIBUTING.md) for the three rules: every sound is code, a person's ear decides, tests first.

## Name

A tymbal is the ribbed membrane a cicada buckles to make its sound: in, out, in, out, a few hundred times a
second. Four ribs, one buckles.

## Licence

MIT. Made by Sagi Stiki.
