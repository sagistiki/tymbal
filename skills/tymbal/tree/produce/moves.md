# Moves: so a track does not sit still

A move is one small decision a producer makes every few bars. Use at least two in every piece; most good
tracks change something every 4 or 8 bars. All of them live in `tymbal.moves`.

| Move | What it does | Use it |
|---|---|---|
| `vary(pattern, amount, seed, keep=(0,))` | the same drum bar with a few hits moved, dropped or added as ghosts | a list of varied bars for `pack.drums`: `[moves.vary(p, 0.3, seed=b) for b in range(4)]` |
| `halftime(pattern)`, `double(pattern)` | the bar at half or double speed | half-time drops (dubstep, trap), double-time lifts |
| `fill(track, bar, kind)` | `roll`, `stutter`, `triplet` or `flam` in the bar's last beat | the end of every 4th or 8th bar, into a new section |
| `breath(session, bar, steps, spare)` | silence for a few sixteenths before `bar`, every track but `spare` | before a drop or a chorus: the held breath |
| `riser_into(session, bar, preset, seconds)` | a riser that ends exactly on `bar` | into a drop, with an impact on the bar |
| `sweep(track, start, time, f_from, f_to)` | a low-pass opening (or closing) over time | builds, intros, endings; on a pad, a bus or a whole bounce |
| `answer(call, scale, move, end_on)` | the call's rhythm, its pitches moved along the scale | call and response; the second half of every melody |

Other ways to move: `track.gain([...])` for a layer that creeps in, macros on a family sound changed between
sections (`s.track("bass2", "reese", macros={"dirt": 0.9})` for the second drop), a bounce of the drums chopped
in a new order (`tree/session.md`), and simply taking one layer out for 4 bars.

```python
# runs
from tymbal import genres, moves
from tymbal.compose import scale

pack = genres.get("techno", style="hypnotic")
session = s = pack.session(bars=None, bpm=128, seed=2, name="moves")
s.section("a", 4)
s.section("b", 4)
pack.drums(s, {"kick": ["x...x...x...x..."]}, bars=range(8))
pack.drums(s, {"hat": [moves.vary("..x...x...x...x.", 0.3, seed=b) for b in range(4)]}, bars=range(8))
pack.drums(s, {"clap": ["....x.......x..."]}, bars=range(4, 8))
moves.fill(s.tracks["clap"], 7, kind="roll")

call = [(0, 2, "A3", 0.9), (3, 2, "C4", 0.8), (6, 4, "E4", 0.9)]
stab = pack.part(s, "stab")
for bar in range(0, 8, 2):
    stab.at(bar, call)
    stab.at(bar + 1, moves.answer(call, scale("A3", "minor"), move=-1, end_on="A3"))
moves.sweep(stab, start=0.0, time=s.at(4), f_from=400.0, f_to=8000.0)
moves.breath(s, 4, steps=1)
print(s.render().report["problems"])
```
