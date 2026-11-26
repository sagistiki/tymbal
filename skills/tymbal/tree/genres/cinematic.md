# Cinematic

Tempo 60 to 140 BPM, usually 120. Swing 50 percent (straight).
Master to -15 LUFS, no bus compressor.
Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):
- `cinematic.py`: Dramatic music for a 30-second advert: D minor, 120 BPM, one build to a hit at 0:24.

## Rhythm

- The piece is one long crescendo to a hit, then a ring-out. Decide where the hit is first (for a 30 second spot: around 0:24) and write backwards from it.
- Start with a ticking pulse in eighths. Drums enter a third of the way in, on bar lines only; double their density in the last third; end with a sixteenth roll into the hit.
- Just before the hit, everything stops for about a sixteenth: the silence makes the hit.

## Harmony

- Minor key. A slow loop like i, bVI, bIII, bVII, then iv and a major V in the last two bars to pull into the final i.
- Hold a low root as a drone underneath; change it only with the chords.

## Melody

- A motif of three or four long notes, stated quietly at the start and carried by louder instruments each time it returns.
- In the drive section the motion comes from a sixteenth-note ostinato on chord tones, not from the melody.

## Sound

- Layers arrive in order: drone and pulse; motif; strings; drums; ostinato; brass blasts; riser; impact.
- Use a riser into the hit and an impact with a bell or a low brass blast on it. The riser is 4 seconds long (params={"length": seconds} changes it): start it that long before the hit with hit_at().
- Big hall on everything that sustains; keep the pulse and ostinato dry enough to stay rhythmic.

## Mix

- Automate the whole mix: the opening sits 6 dB below the climax. Without that the limiter flattens the build.
- Target about -15 LUFS with no bus compressor; watch the limiter figure in the report and keep it under 4 dB, or the brass and drums will crackle.

## Avoid

- A steady beat from the first bar; staying at one loudness; a melody busy enough to compete with a voice-over.
- Stacking distortion: the brass blast is already saturated, do not drive the master as well.

## The kit

| Drum | Sound | Level (LUFS) | Notes |
|---|---|---|---|
| `taiko` | `cine_taiko_v2` | -16 | tuned: f0 58.0 |
| `taiko_high` | `cine_taiko_v2` | -18 | tuned: f0 78.0 |
| `impact` | `cine_impact` | -14.5 |  |
| `riser` | `cine_riser` | -21 |  |

## Sounds by role

The first sound is the default; the others are alternatives that suit the style.
A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.

| Role | Sounds | Level (LUFS) | Played as | Effects |
|---|---|---|---|---|
| `bass` | `cine_drone`, `bass_sub_moog` | -23.5 | mono line, glide 0.12 s | none |
| `braam` | `cine_braam` | -17.5 | chords / poly | none |
| `strings` | `pad_sub_strings`, `pad_80s_ob`, `pad_sub_supersaw` | -18.5 | chords / poly | `hall` (mix 0.3) |
| `pad` | `pad_wt_evolving`, `pad_modern_air` | -26 | chords / poly | `hall` (mix 0.35) |
| `keys` | `keys_fm_epiano_v2`, `keys_modal_vibes` | -21 | chords / poly | `lowpass` (fc 3200, order 2), `hall` (mix 0.4) |
| `pulse` | `keys_modal_marimba`, `bass_ks_muted_v2`, `keys_sub_pluck_v2` | -23.5 | chords / poly | `delay` (time_l 1/8d, time_r 1/8d, feedback 0.35, lowpass 3000, pingpong True, mix 0.3), `room` (mix 0.2) |
| `spiccato` | `keys_spiccato`, `keys_sub_pluck_v2` | -19.5 | chords / poly | `room` (mix 0.15), `hall` (mix 0.15) |
| `bell` | `cine_bell_v2`, `keys_fm_bell_v2` | -20 | chords / poly | none |
| `lead` | `pad_sub_supersaw`, `lead_wt_formant` | -22.5 | chords / poly | `hall` (mix 0.35) |

## Buses and targets

- master: `highshelf` (f0 6500.0, q 0.7, gain_db 2.0)
- energy targets (percent): sub 8 to 48, bass 15 to 52, mid 12 to 58, presence 0.4 to 12, air 0.05 to 8

## A typical form

quiet (4 bars) → build (4 bars) → drive (4 bars) → hit (3 bars)

## Starting point

```python
# runs
from tymbal import genres

pack = genres.get("cinematic")
session = s = pack.session(bars=2, seed=1)
pack.drums(s, {"taiko": ["x.......x......."]}, bars=range(2))
for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for
    print(problem)
```
