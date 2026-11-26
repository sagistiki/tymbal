# The drum machine

Every drum is synthesized. Presets cover the usual needs (`python -m tymbal presets --role kick`, and
`snare`, `hat`, `perc`); this page is for tuning them and for building new ones.

## Tuning a preset for one track

```python
# runs
from tymbal.session import Session
s = Session(bpm=120); s.section("a", 1)
s.track("tom_low", "perc_tom", params={"f0": 90.0}).hits([(12, 1.0)], bars=[0])
s.track("tom_high", "perc_tom", params={"f0": 160.0}).hits([(10, 1.0)], bars=[0])
s.track("hat", "hat_closed_v2", params={"decay": 0.05}).hits([(i, 0.7) for i in range(0, 16, 2)], bars=[0])
assert s.render().report["problems"] == []
```

## A new drum as an inline patch

```python
# runs
from tymbal.session import Session
kick = {"kind": "kick", "params": {"len": 0.45, "f_start": 200, "f_end": 50, "p_tau": 0.02, "a_tau": 0.16, "hold": 0.02,
                                    "click": 0.4, "click_fc": 3000, "drive": 6.0, "kind": "tanh", "knock": [110, 1.2, 2.0], "lp": 7000}}
s = Session(bpm=120); s.section("a", 1)
s.track("kick", kick, level=-15).hits([(0, 1.0), (8, 1.0)], bars=[0])
assert s.render().report["problems"] == []
```

## Kick (`kind: "kick"`)

A sine whose pitch falls from `f_start` to `f_end`, a click, then drive.

| Parameter | Does | Range |
|---|---|---|
| `f_end` | the note of the kick | 45 to 55 Hz techno, 50 to 55 house, 55 to 65 hip-hop, 47 for an 808 boom |
| `f_start`, `p_tau` | how far and how fast the pitch drops: the punch | 120 to 260 Hz; 0.015 (tight) to 0.045 (boomy) |
| `a_tau`, `hold`, `len` | length of the body | `a_tau` 0.09 short, 0.19 club, 0.55 long 808; `len` about 3 times `a_tau`, at least 0.35 |
| `click`, `click_fc` | level and brightness of the attack noise | 0.2 soft to 0.9 clicky; 1200 dull to 6000 sharp |
| `drive`, `kind` | saturation in dB and its flavour | 3 clean to 15 dirty; `tanh`, `tube`, `tape` |
| `knock` | `[frequency, q, gain_db]` bell boost for the mid punch, or `null` | 100 to 150 Hz, 2 to 5 dB |
| `lp` | low-pass on the whole kick | 2500 dull to 9000 open |

## Snare (`kind: "snare"`)

Two tuned partials (`modes`: `[frequency, level, decay]` each) with a pitch `drop`, plus filtered noise.

| Parameter | Does |
|---|---|
| `modes` | body: about 180 and 320 Hz fat, 230 and 410 tight. Decays 0.025 to 0.055 s |
| `n_tau`, `n_lv` | length and level of the noise: 0.06 tight, 0.11 loose |
| `n_bp`, `n_hp`, `n_q` | where the noise sits: 2500 fat, 3800 crack, 6000 bright |
| `n_split` | optional two-path noise as in a 909: `{"lp", "hp", "tau_low", "tau_high", "lv_low", "lv_high"}` |
| `drive`, `kind`, `lp`, `len`, `drop` | saturation, flavour, low-pass, total length, pitch drop |

## The others

| Kind | Parameters | Notes |
|---|---|---|
| `hat` | `decay=0.035, tune=1.0, bp=8500, hp=6500, noise_lv=0.25, q=0.2` | `decay` 0.02 tight, 0.03 normal, 0.12 to 0.25 open. Higher `bp` and `hp` are thinner and cleaner |
| `clap` | `fc=1250, q=0.45, tail=0.085, spread=0.7, bright=0.3` | `tail` is the length; `fc` the body |
| `rim` | none | a short woody click; high-pass it to thin it |
| `shaker` | `decay=0.045` | soft-attack noise |
| `tom`, `conga` | `f0, decay, drop` | `drop` 0.2 natural, 1.0 and more electronic |
| `cowbell` | `human=0.0` | above 0 every hit differs slightly |
| `blip` | `f0=2500, decay=0.03, drop=0.0, noise=0.0, drive=0.0` | clave, woodblock; with `drop=14` a laser zap |
| `taiko` | `f0=62, decay=0.9, bend=0.22, slap_lv=1.0, slap_lp=2600` | big membrane drum |
| `brush` | `swish=0.8, tap=0.4, length=0.35, tone=4000` | brushes on a snare: jazz, bossa, quiet beds |
| `cajon` | `f0=85, decay=0.18, slap=0.0, slap_fc=3000` | `slap` 0 the box's bass tone, 1 the edge slap |
| `frame_drum` | `f0=110, decay=0.35, damp=0.3` | circular-membrane modes; `damp` is the hand on the skin |
| `tambourine` | `decay=0.12, jingle=0.8, skin=0.2` | metal jingles and a little skin |
| `fmdrum` | `f0=55, ratio=1.0, index=3.0, index_decay=0.04, decay=0.15, drop=24, drop_time=0.04, noise_lv=0, noise_decay=0.03, drive_db=0` | two-operator FM: tight kicks (ratio 1), toms, metal and bells (ratio 1.41 to 3.5, long `index_decay`); `decay` is the time constant |
| `bass808` | `drive=8.0, a_tau=0.9, glide=0.06, tone=900` | pitched 808: give it notes; a fifth item `True` slides |
| `impact`, `riser` | `f_end, length` and `length, f0` | cinematic one-shots; place a riser so it ends on the hit |

## Building a kit

- Choose the kick first; everything else is tuned around it. Snare body a fourth or fifth above the kick's note works.
- One short element, one long: a tight kick with an open hat, or a long 808 with tiny hats.
- Give each drum its own track so each has its own level, and route them all to `bus="drums"`.
- Process the kit as one thing on the bus: `sp1200` for grit, `compress` for glue. Process single drums only for
  character (plate on the snare, delay on a tom).
