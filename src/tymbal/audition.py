"""Audition clips: every preset of a role plays the same fixed phrase, level-matched, for listening rounds.

A preset's `audition` dict picks the phrase and its options:
  phrase   bass | keys | stabs | pad | lead | notes | hits | single | riser_then_impact | bass808 | fx
  mode     "line" plays the phrase monophonically with `glide`; default is polyphonic
  room     mix of the small room added after the chain (melodic clips)
  target   loudness target in LUFS (default -18)
"""
import numpy as np

from . import drums, fx, synths
from .core import SR, db, mtof, n2m, place, secs, to_stereo
from .measure import cents, f0, fingerprint, level, lufs, width
from .presets import store
from .presets.macros import with_macros

S16 = 0.15                      # a sixteenth at 100 BPM
_BASS = [(0, 2, "F1", 1.0), (3, 1, "F1", .7), (6, 2, "Ab1", .9), (8, 1, "F1", .8), (10, 1, "F2", .95),
         (11, 1, "Eb2", .7), (12, 2, "F1", 1.0), (14, 2, "C2", .8), (16, 3, "F1", 1.0), (19, 1, "F1", .7),
         (22, 2, "Bb1", .9), (24, 2, "C2", .85), (26, 1, "Eb2", .8), (27, 1, "F2", 1.0), (28, 2, "Ab1", .9),
         (30, 2, "G1", .8)]
BASS_LEN = 32 * S16 + 0.6
_BASS808 = [(0, .55, 29, 1), (.9, .25, 29, .8), (1.2, .55, 32, .95), (1.8, .5, 29, 1, True),
            (2.4, .8, 29, 1), (3.3, .25, 36, .85), (3.6, .5, 34, .9), (4.2, .5, 31, .9, True)]
_ARP = ["F3", "Ab3", "C4", "Eb4", "G4", "Eb4", "C4", "Ab3", "Db3", "F3", "Ab3", "C4", "F4", "C4", "Ab3", "F3"]
_ARPV = [.95, .6, .75, .6, .9, .6, .7, .55]
KEYS_LEN = 8.2
PAD_LEN = 9.6
_LEAD = [("C5", .75), ("Eb5", .5), ("F5", 1.25), ("Eb5", .5), ("C5", .5), ("Bb4", 1.0), ("Ab4", .5), ("Bb4", .5),
         ("C5", 2.0), ("G4", .5), ("Ab4", .5), ("F4", 2.5)]
LEAD_LEN = 7.6
_STABS = [["F3", "Ab3", "C4", "Eb4"], ["Db3", "F3", "Ab3", "C4"], ["Ab3", "C4", "Eb4", "G4"], ["Eb3", "G3", "Bb3", "D4"]]
PATTERNS = {
    "kick": [(0, 1), (.6, .75), (1.2, 1), (1.8, .85), (2.1, .6), (2.4, 1)],
    "kick_long": [(0, 1), (1.5, .8)],
    "snare": [(0, 1), (.6, .35), (.9, .7), (1.2, 1), (1.8, .5), (1.95, .65), (2.1, .8), (2.4, 1)],
    "clap": [(0, 1), (.9, .7), (1.8, .5), (2.1, .8), (2.4, 1)],
    "clap_big": [(0, 1), (1.2, .9), (2.4, 1)],
    "hat": [(i * .15, v) for i, v in enumerate([.9, .4, .65, .4, .9, .4, .65, .5, .9, .4, .65, .4, .9, .55, .75, .6])],
    "perc": [(0, 1), (.3, .6), (.6, .9), (.9, .5), (1.2, 1), (1.5, .6), (1.65, .7), (1.8, .9), (2.4, 1)],
    "taiko": [(0, 1), (0.75, .55), (1.0, .8), (1.5, .6), (1.75, .7), (2.0, 1)],
}


def chord(names, t, dur, vel, strum=0.012):
    return [(t + i * strum, dur, n2m(nm), vel * (1.0 - 0.04 * i)) for i, nm in enumerate(names)]


def bass_notes(octave=0, gate=0.88, slides=()):
    out = []
    for i, (s, d, nm, v) in enumerate(_BASS):
        nt = (s * S16, d * S16 * (1.02 if (i + 1) in slides else gate), n2m(nm) + 12 * octave, v)
        out.append(nt + (True,) if i in slides else nt)
    return out


def keys_notes(dur=0.45):
    j = np.random.default_rng(7).normal(0, 0.003, len(_ARP)).clip(-0.012, 0.012)
    nt = [(max(0, i * 0.3 + j[i]), dur, n2m(nm), _ARPV[i % 8]) for i, nm in enumerate(_ARP)]
    return nt + chord(["F3", "C4", "Eb4", "G4", "Ab4"], 4.8, 1.7, 0.8, strum=0.018)


def pad_notes():
    return chord(["F2", "C3", "Ab3", "Eb4", "G4"], 0.0, 3.6, 0.8, 0.0) + \
        chord(["Db2", "Ab2", "F3", "C4", "Eb4"], 3.6, 3.6, 0.8, 0.0)


def lead_notes(legato=(1, 2, 4, 7, 8, 10)):
    out, t = [], 0.0
    for i, (nm, b) in enumerate(_LEAD):
        d = b * 0.6
        nt = (t, d * (1.0 if (i + 1) in legato else 0.92), n2m(nm), 0.85 + 0.1 * (i % 3 == 0))
        out.append(nt + (True,) if i in legato else nt)
        t += d
    return out


def trim(x, floor_db=-72.0, pad=0.2):
    """Cut trailing silence and fade the last 30 ms."""
    a = np.max(np.abs(x), axis=1)
    idx = np.nonzero(a > db(floor_db) * max(1e-9, a.max()))[0]
    end = min(len(x), (idx[-1] if len(idx) else 0) + secs(pad))
    y = x[:end].copy()
    n = min(len(y), secs(0.03))
    y[-n:] *= np.linspace(1, 0, n)[:, None]
    return y


def to_lufs(x, target):
    x = to_stereo(x)
    return x * db(target - lufs(x))


def hits(fn, pattern, total, vary=None):
    """Place fn(vel, seed, **params) on a pattern of (time, velocity). vary cycles a parameter per hit."""
    buf = np.zeros((secs(total), 2))
    for k, (t, v) in enumerate(pattern):
        over = {name: vals[k % len(vals)] for name, vals in (vary or {}).items()}
        place(buf, fn(v, k, **over), t)
    return buf


# ------------------------------------------------------------------ phrase renderers
def _phrase_notes(a):
    ph = a["phrase"]
    if ph == "bass":
        return bass_notes(a.get("octave", 0), a.get("gate", 0.88), tuple(a.get("slides", ()))), BASS_LEN
    if ph == "keys":
        nt = keys_notes(a.get("dur", 0.45))
        tr, vs = a.get("transpose", 0), a.get("vel", 1.0)
        return [(t, d, m + tr, v * vs) for t, d, m, v in nt], KEYS_LEN + a.get("extra", 0)
    if ph == "pad":
        return pad_notes(), PAD_LEN
    if ph == "lead":
        return lead_notes(), LEAD_LEN
    if ph == "stabs":
        out = []
        for bar, names in enumerate(_STABS):
            for at, dur, vel in ((0.0, 0.25, 0.9), (0.9, 0.25, 0.75), (1.5, 0.8, 0.85)):
                out += chord(names, bar * 2.4 + at, dur, vel, strum=0.0)
        return out, 4 * 2.4 + 0.8
    if ph == "notes":
        return [(t, d, n2m(nm), v) for t, d, nm, v in a["notes"]], a["total"]
    raise ValueError(f"unknown audition phrase '{ph}'")


def _synth_track(p, notes, total, a):
    if a.get("mode") == "line":
        line = {"sub": synths.sub_line, "fm": synths.fm_line, "wt": synths.wt_line}[p.kind]
        return line(p.params, notes, total, glide=a.get("glide", 0.0))
    return synths.play_poly(store.build(p), notes, total)


def beat(bars=2):
    """Two bars of the round-1 boom-bap drums, dry: the source for the drum-bus effects."""
    s = 60.0 / 90.0 / 4
    total = bars * 16 * s
    sw = 0.16 * s
    rng = np.random.default_rng(3)
    T = lambda bar, step, late=0.0: (bar * 16 + step) * s + (sw if step % 2 else 0.0) + late
    N = secs(total)
    kick_b, snare_b, hat_b = np.zeros((N, 2)), np.zeros((N, 2)), np.zeros((N, 2))
    KP = [[(0, 1), (7, .8), (10, .95)], [(0, 1), (6, .65), (7, .9), (10, .9)],
          [(0, 1), (7, .8), (10, .95)], [(0, 1), (3, .7), (7, .85), (10, .9), (14, .6)]]
    GH = [[], [(15, .22)], [(9, .2)], [(9, .18), (15, .3)]]
    k = 0
    for b in range(bars):
        for st, v in KP[b % 4]:
            place(kick_b, drums.kick("boom_bap", v, k), T(b, st)); k += 1
        for st, v in [(4, 1.0), (12, .95)] + GH[b % 4]:
            place(snare_b, drums.snare("boom_bap", v, k), T(b, st, 0.009)); k += 1
        hv = [.8, .45, .7, .5, .8, .45, .7, .55]
        for i in range(8):
            st = i * 2
            if b % 4 == 3 and st == 14:
                place(hat_b, drums.hat_open(.7, k, decay=0.12), T(b, st, rng.normal(0, .004)))
            else:
                place(hat_b, drums.hat_closed(hv[i] * rng.uniform(.9, 1.05), k), T(b, st, rng.normal(0, .004)))
            k += 1
        if b % 2 == 1:
            place(hat_b, drums.hat_closed(.3, k), T(b, 13, rng.normal(0, .004))); k += 1
    snare_b = fx.plate(snare_b, decay=0.4, mix=0.1, tail=0.0)[:N]
    from .core import butter
    return to_lufs(kick_b, -16) + to_lufs(snare_b, -14.5) + fx.widen(to_lufs(butter(hat_b, 12000, "low", 2), -21.5), 0.2)


def _kick_train():
    return hits(lambda v, s: drums.kick("techno", v, s), [(i * 0.4545, 1) for i in range(10)], 5.5)


def fx_source(name):
    """The dry material each effect is auditioned on."""
    if name == "snare":
        return hits(lambda v, s: drums.snare("boom_bap", v, s), [(0, 1), (1.4, .9)], 2.4)
    if name == "pluck":
        return synths.play_poly(store.build("keys_sub_pluck"), keys_notes(0.3)[:8], 3.2)
    if name in ("pad", "sidechain"):
        return synths.play_poly(store.build("pad_sub_supersaw"), pad_notes()[:5], 5.5)
    if name == "bass":
        return synths.sub_line(store.get("bass_sub_moog").params, bass_notes()[:8], 2.9, glide=0.012)
    if name == "beat":
        return beat(2)
    raise ValueError(f"unknown fx source '{name}'")


def _raw(p):
    """(wet, dry or None) before the audition room and level-matching."""
    a = p.audition
    ph = a.get("phrase", "single")
    if ph == "fx":
        src = fx_source(a["source"])
        if a["source"] == "sidechain":
            kt = _kick_train()
            pad = np.vstack([src[:len(kt)], np.zeros((max(0, len(kt) - len(src)), 2))])
            pad = to_lufs(pad, -20)
            return to_lufs(kt, -16) + store.apply_chain(p, pad, key=kt), to_lufs(kt, -16) + pad
        return store.apply_chain(p, src), src
    if ph == "hits":
        pat = a["pattern"]
        pat = PATTERNS[pat] if isinstance(pat, str) else [tuple(h) for h in pat]
        src = store.build(p)
        fill = a.get("fill")
        if fill:        # e.g. the open hat is heard between closed hats
            other, (mod, at) = store.build(fill["preset"]), fill["main_when"]
            fn = lambda v, k, **o: src(v, k, **o) if k % mod == at else other(v * fill.get("vel", 1.0), k)
        else:
            fn = src
        x = hits(fn, pat, a["total"], a.get("vary"))
    elif ph == "bass808":
        x = store.build(p)(_BASS808, BASS_LEN)
    elif ph == "single":
        x = store.build(p)(0)
    elif ph == "riser_then_impact":
        r = store.apply_chain(p, store.build(p)(0))[:secs(p.params.get("length", 4.0))]
        hit = store.get(a.get("then", "cine_impact"))
        return np.vstack([r, store.apply_chain(hit, store.build(hit)(0))]), None
    else:
        notes, total = _phrase_notes(a)
        x = _synth_track(p, notes, total, a)
    return store.apply_chain(p, x), None


def clip(p, macros=None):
    """The level-matched audition clip of a preset; for a family, at the given macro settings."""
    p = store.get(p) if isinstance(p, str) else p
    p = with_macros(p, macros)
    a = p.audition
    wet, _ = _raw(p)
    if a.get("room"):
        wet = fx.room(wet, a["room"])
    return level(trim(to_stereo(wet)), a.get("target", -18.0))


def dry(p):
    """For effect presets: the untreated source, padded to the clip's length and level-matched. Else None."""
    p = store.get(p) if isinstance(p, str) else p
    wet, d = _raw(p)
    if d is None:
        return None
    n = len(trim(to_stereo(wet)))
    d = np.vstack([to_stereo(d), np.zeros((max(0, n - len(d)), 2))])[:n]
    return level(d, p.audition.get("target", -18.0))


def lock_points(p):
    """A family's locks: one per listening point (the centre, then each macro low and high)."""
    from .presets.macros import macro_points
    p = store.get(p) if isinstance(p, str) else p
    return {name: lock(with_macros(p, values)) for name, values in macro_points(p)}


def lock(p):
    """The numbers that pin a sound Sagi has heard: 40 for spectrum and shape of the audition clip, then the
    level of the dry probe in dB, the stereo width of the clip, and the pitch of the probe (synths only)."""
    p = store.get(p) if isinstance(p, str) else p
    c, pr = clip(p), store.probe(p)
    rms_db = 20.0 * np.log10(np.sqrt(np.mean(pr ** 2)) + 1e-12)
    pitch = 0.0
    if p.kind in store.SYNTH_KINDS:
        want = float(mtof(33 if p.role == "bass" else 57))
        pitch = cents(f0(pr, want), want) / 10.0            # 0.5 on the lock scale = 5 cents
    return tuple(fingerprint(c)) + (round(float(rms_db), 2), round(20.0 * width(c), 2), round(float(pitch), 2))
