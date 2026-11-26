---
name: tymbal
description: "Make music and sound with code: synths, drum machines, effects, full tracks, loops, and music fitted to a video or a slide deck. Use when someone asks for music, a beat, a jingle, a soundtrack, background music, a sound effect or a synth sound, or wants a video or presentation scored. Every sound is synthesized; nothing is sampled or downloaded."
---

# Tymbal

A synth studio you drive with Python. You write a short session file, render it, read the measurements, fix
what they show, and hand the person an mp3 they can play in the chat. You cannot hear, so you measure.

## Before the first render

```bash
python -c "import tymbal" 2>/dev/null || pip install "git+https://github.com/sagistiki/tymbal.git"
ffmpeg -version >/dev/null 2>&1 || echo "ffmpeg is missing: mp3 and video need it"
```

If ffmpeg is missing, tell the person and ask them to install it; do not work around it.

## The loop

1. **Read the brief.** Length in seconds, mood, style, where it will be used, whether there is a picture or a
   voice over it. If the length or the style is open and matters, decide and say what you decided.
2. **Choose a genre pack**, if one fits: `tree/genres/` has one page per pack. A pack gives you the kit, the
   groove, the sounds, the mix targets and the writing rules of a style. Read its page before writing a note.
   No pack fits: write from `tree/produce/writing.md` and say in your reply that this style has no pack.
3. **Choose sounds.** `python -m tymbal presets --role bass --genre trap` lists sounds a person has listened
   to and approved, with a sentence on their character. Use those. Nothing fits: design a sound
   (`tree/sound/design.md`) and tell the person it is new and unheard.
4. **Write the session file.** `tree/session.md` is the whole API on one page. Start from the pack's example:
   `examples/<pack>.py`, next to this file.
5. **Render.** `python -m tymbal render my_track.py --out out/my_track`
6. **Read the report and look at `spectrogram.png`.** The command prints loudness, true peak, the limiter's
   work, the energy split over five bands, and a list of problems in words. Exit code 2 means there are
   problems: fix each one (`tree/produce/mix.md`) and render again. Only changed tracks are re-rendered.
7. **Deliver.** Send the mp3 into the conversation so the person gets a player (`tree/deliver/preview.md`).
   Do this after every render you want them to judge, not only at the end. Never leave audio in a folder
   without a preview.

For music to a video or slides, start at `tree/deliver/video.md`: the picture decides the tempo and the form.

## What always holds

- Every sound is made by code. Never download or load a sample, a loop or a model.
- You have not listened to anything. Say what you measured, not how it sounds. "The report shows no problems
  and the snare sits 1 dB over the kick" is a claim you can make; "it sounds punchy" is not.
- The person's ear is the judge. A sound becomes part of the library only after a person approves it in a
  listening room (`tree/deliver/listening-room.md`).
- One motif, repeated and varied, beats many ideas. Leave space. Read the genre's "avoid" list twice.
- If a render shows a problem you cannot fix, say so plainly with the number.

## The tree

| Branch | Read it when |
|---|---|
| `tree/session.md` | writing or changing any session file |
| `tree/genres/<pack>.md` | the request is in that style: boom_bap, trap, lofi, techno, house, synthwave, cinematic, background |
| `tree/produce/writing.md` | there is no pack, or you need rhythm, harmony, melody and form in general |
| `tree/produce/mix.md` | setting levels, reading the report, fixing its problems, mastering |
| `tree/sound/library.md` | you want the full list of approved sounds by role |
| `tree/sound/design.md` | no approved sound fits and you will build one: which engine, which parameters |
| `tree/sound/drums.md` | building or tuning drum sounds and kits |
| `tree/sound/fx.md` | choosing and ordering effects; every effect and its arguments |
| `tree/deliver/preview.md` | handing audio or video to the person |
| `tree/deliver/video.md` | scoring a video, an advert or a slide deck |
| `tree/deliver/listening-room.md` | comparing sounds side by side for a person to approve or reject |
