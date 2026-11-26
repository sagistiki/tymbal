# Music to picture: video, adverts, slides

The picture decides three things before you write a note: the exact length, the tempo, and where the hits go.

**No file yet?** If the person only describes the video ("a 30-second advert"), do not wait for it. Take the
length they gave, skip to step 3 with `seconds=` set exactly, and put the last hit about four fifths of the way
through (0:24 of 0:30). Say in your message that the hit time is an assumption and that with the file you will
fit the tempo and the hits to the real cuts.

## 1. Read the video

```bash
python -m tymbal video advert.mp4 --bpm 90 140
```

This prints the length, frame rate, whether there is a soundtrack and how loud it is, the times of the scene
cuts, and a fitted tempo: a BPM at which the piece is a whole number of bars and the cuts fall as close to
beats as they can, with the nearest bar and step for every cut.

In Python: `video.probe(path)`, `video.cuts(path, threshold=0.3)` (lower the threshold for soft cuts; raise it
if it finds too many), `video.fit_tempo(seconds, cuts, bpm_range=(90, 140))`.

If the genre needs a tempo the fit does not give, keep the genre's tempo, set `seconds=` exactly, and place
hits by time with `track.notes()` and `track.hit_at()` instead of by bar.

## 2. Decide what the cuts mean

Not every cut is a musical event. Choose the two to four that matter: the reveal, the logo, the title, the
last frame. Those get an event: an impact, a chord change, a new layer, a drop-out before them. The rest only
need to not fight the music: with a fitted tempo they already sit on beats.

## 3. Write to the timeline

```python
# runs
from tymbal import genres, video

fit = video.fit_tempo(30.0, [8.0, 16.0, 24.0], bpm_range=(100, 130))        # -> 120 BPM, 15 bars, cuts on bar lines
pack = genres.get("cinematic")
session = s = pack.session(seconds=30.0, bpm=fit["bpm"], name="advert")
for name, bars in (("open", 4), ("build", 4), ("drive", 4), ("hit", 3)):
    s.section(name, bars)
logo = fit["hits"][-1]                                                       # the cut at 0:24
pack.drums(s, {"impact": ["x..............."]}, bars=[logo["bar"]])
pack.drums(s, {"riser": ["x..............."]}, bars=[logo["bar"]])
s.tracks["riser"].clear().hit_at(logo["at"] - 4.0)                          # a riser is 4 s long and ends on the hit
pack.part(s, "strings").notes([(logo["at"], 4.0, n, 0.9) for n in ("D3", "A3", "D4", "F4")])
report = s.render().report
assert report["seconds"] == 30.0                                             # exactly the length of the picture
print(report["problems"])                                                    # an unfinished sketch: read what it lacks
```

Rules that matter most with picture:

- **The last hit comes before the end.** In a 30-second spot land the final event around 0:24 to 0:26 and let
  it ring; the last seconds usually carry a logo and a voice.
- **Leave room for the voice.** If there is or will be speech, write a bed: no lead melody, nothing busy
  between 2 and 4 kHz, a quiet master (`pack.session(..., target_lufs=-18)`). A dark bed can fall under a
  pack's presence target: let a shaker or a rim carry a little top instead of opening the chords.
- **A breath before a hit**: drop everything for a sixteenth before it.
- **Exact length.** `seconds=` gives a file of exactly that length with a short fade at the very end.

## 4. Put it on the picture and deliver

```python
from tymbal import video
out = video.mux("advert.mp4", "out/advert/advert.wav", "out/advert/advert_with_music.mp4",
                keep_original=True, duck_db=8.0)       # keep the video's own sound; music ducks under it
```

`keep_original=False` replaces the soundtrack. Then send the mp4 (`deliver/preview.md`), and say which cuts you
scored and at what times, so the person can check them against the picture.

## Slides and presentations

A deck is a video whose cuts you know in advance.

```python
from tymbal import video
durations = [6.0, 8.0, 8.0, 5.0]                                   # seconds per slide
sections = video.sections_from_slides(durations)                   # (name, start, end) per slide
clip = video.slideshow(["s1.png", "s2.png", "s3.png", "s4.png"], durations, "deck.mp4")   # if they want a video
```

Use the `background` pack. Give each slide a small change (a layer in or out, a chord change), not an event.
If only a total length is known, write a loop (`loop=True`) of 8 or 16 bars that can repeat under any length.
