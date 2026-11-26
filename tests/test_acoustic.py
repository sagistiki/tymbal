"""The acoustic engine: partials set by physics rules, played like an instrument."""
import numpy as np
import pytest

from tymbal import measure as M
from tymbal.core import SR, mtof, secs
from tymbal.synths import acoustic_note


def note(model, midi=57, dur=1.0, vel=0.8, seed=0, **p):
    return acoustic_note({"model": model, **p})(float(mtof(midi)), dur, vel, seed)


def spectrum(x):
    m = x.mean(axis=1)
    mag = np.abs(np.fft.rfft(m * np.hanning(len(m))))
    return mag, np.fft.rfftfreq(len(m), 1.0 / SR)


def peak_near(x, f, span):
    mag, freqs = spectrum(x)
    band = (freqs > f - span) & (freqs < f + span)
    return float(freqs[band][np.argmax(mag[band])])


def test_struck_partials_are_stretched_by_inharmonicity():
    B = 0.0006
    x = note("struck", midi=45, dur=1.5, inharm=B, humanize=0.0, strings=1)
    want = 10 * 110.0 * np.sqrt(1 + B * 100)
    assert abs(peak_near(x[:secs(1.0)], want, 60) - want) / want < 0.01


def level_matched_centroid(x):
    return M.centroid(x / (np.sqrt(np.mean(x ** 2)) + 1e-12))


@pytest.mark.parametrize("model", ["struck", "plucked", "bowed", "blown"])
def test_velocity_brightens_not_only_louder(model):
    soft = note(model, vel=0.3, humanize=0.0)
    hard = note(model, vel=1.0, humanize=0.0)
    if model in ("struck", "plucked"):              # a hit's brightness is in its first moments; the tail is the fundamental
        soft, hard = soft[:secs(0.3)], hard[:secs(0.3)]
    assert level_matched_centroid(hard) >= 1.3 * level_matched_centroid(soft) if model in ("struck", "plucked") \
        else level_matched_centroid(hard) >= 1.1 * level_matched_centroid(soft)


@pytest.mark.parametrize("model", ["struck", "plucked"])
def test_lower_notes_ring_longer(model):
    low, high = note(model, midi=36, dur=6.0, humanize=0.0), note(model, midi=72, dur=6.0, humanize=0.0)
    assert M.decay_time(low) >= 1.5 * M.decay_time(high)


def test_plucked_has_a_double_decay():
    x = note("plucked", midi=52, dur=3.0, humanize=0.0, polar=0.5)
    env = 20 * np.log10(M.envelope(x) + 1e-12)
    early = (env[secs(0.02)] - env[secs(0.3)]) / 0.28
    late = (env[secs(1.0)] - env[secs(2.0)]) / 1.0
    assert early > 1.5 * late


@pytest.mark.parametrize("model", ["bowed", "blown"])
def test_bowed_and_blown_hold_then_release(model):
    x = note(model, dur=2.0, humanize=0.0)
    env = 20 * np.log10(M.envelope(x) + 1e-12)
    held = env[secs(0.5):secs(1.5)]
    assert held.max() - held.min() < 3.0
    assert env[secs(2.3)] < held.mean() - 30


@pytest.mark.parametrize("model", ["bowed", "blown"])
def test_vibrato_comes_in_late(model):
    x = note(model, midi=69, dur=2.0, humanize=0.0, vib=0.4, vib_delay=0.4)
    def spread(a, b):
        seg = x[secs(a):secs(b)]
        k = secs(0.05)
        f = [M.f0(seg[i:i + k * 2], hint=440) for i in range(0, len(seg) - 2 * k, k)]
        return np.ptp(f)
    assert spread(0.0, 0.25) < spread(1.0, 1.5)


@pytest.mark.parametrize("model", ["struck", "plucked", "bowed", "blown"])
def test_extreme_notes_stay_clean(model):
    for midi in (21, 108):
        x = note(model, midi=midi, dur=1.0)
        mag, freqs = spectrum(x)
        assert np.isfinite(x).all() and np.abs(x).max() < 1.5
        assert mag[freqs > 0.45 * SR].sum() < 1e-3 * mag.sum()


@pytest.mark.parametrize("model", ["struck", "plucked", "bowed", "blown"])
def test_velocity_zero_is_silent_and_finite(model):
    x = note(model, vel=0.0)
    assert np.isfinite(x).all() and np.abs(x).max() < 1e-9


def test_two_notes_differ_but_renders_repeat():
    a, b = note("struck", seed=0), note("struck", seed=1)
    assert not np.allclose(a[: min(len(a), len(b))], b[: min(len(a), len(b))])
    assert np.array_equal(a, note("struck", seed=0))


@pytest.mark.parametrize("model", ["struck", "plucked", "bowed", "blown"])
def test_a_long_note_ends_without_a_click(model):
    x = note(model, midi=40, dur=8.0)
    assert 20 * np.log10(np.abs(x[-secs(0.005):]).max() + 1e-12) < -50


# ------------------------------------------------------------------ Task 2: soft percussion, humanised notes
from tymbal import drums, presets
from tymbal import compose as C


def test_cajon_bass_and_slap_differ():
    assert M.centroid(drums.cajon(slap=1.0)) >= 3 * M.centroid(drums.cajon(slap=0.0))


def test_frame_drum_partials_follow_the_membrane():
    x = drums.frame_drum(f0=110.0, damp=0.0, decay=0.6)
    assert abs(peak_near(x, 110 * 1.59, 12) - 110 * 1.59) / (110 * 1.59) < 0.03


def test_brush_swish_is_long_and_soft():
    b = drums.brush()
    assert M.decay_time(b) >= 0.2 and M.onset_share(b) < M.onset_share(store_probe("snare_808"))


def store_probe(pid):
    from tymbal.presets import store
    return store.probe(presets.get(pid))


def test_tambourine_is_metallic_and_bright():
    assert M.centroid(drums.tambourine()) >= 5000


@pytest.mark.parametrize("fn", [drums.brush, drums.cajon, drums.frame_drum, drums.tambourine])
def test_soft_drums_are_silent_at_zero_and_finite(fn):
    assert np.abs(fn(vel=0.0)).max() < 1e-9 and np.isfinite(fn(vel=1.0)).all()


def test_humanize_notes_is_small_and_seeded():
    notes = [(i, 2, 60 + i, 0.8) for i in range(8)]
    a, b = C.humanize_notes(notes, seed=3), C.humanize_notes(notes, seed=3)
    assert a == b and a != notes
    assert all(abs(x[0] - y[0]) <= 0.25 and abs(x[3] - y[3]) <= 0.2 and x[1:3] == y[1:3] for x, y in zip(a, notes))


def test_a_ten_note_chord_does_not_clip_before_the_master():
    from tymbal.synths import play_poly
    voice = acoustic_note({"model": "struck", "inharm": 0.0004, "strings": 3, "detune_cents": 1.2})
    chord = [(0.0, 2.0, m, 1.0) for m in (36, 43, 48, 52, 55, 60, 64, 67, 71, 74)]
    x = play_poly(voice, chord, 3.0)
    assert np.abs(x).max() < 1.0


def test_a_body_resonance_gain_may_be_turned_down_by_a_macro():
    from tymbal.presets.macros import _clamp
    assert _clamp("body.2", -6.0) == -6.0 and _clamp("modes.2", -1.0) >= 0


def test_width_spreads_a_single_note_and_zero_is_mono():
    mono = note("plucked", humanize=0.0, width=0.0)
    wide = note("plucked", humanize=0.0, width=0.8)
    assert M.width(mono) < 0.02 and M.width(wide) > 0.15


# ------------------------------------------------------------------ Task 3: piano and plucked families
def library(pid):
    from tymbal.presets import store
    return store.probe(presets.get(pid))


def test_piano_sounds_like_a_struck_string():
    p = presets.get("piano")
    x = acoustic_note(p.params)(220.0, 6.0, 0.8, 0)
    env = M.envelope(x)
    assert int(np.argmax(env > 0.7 * env.max())) < secs(0.008)              # a hammer: under 8 ms (the envelope follower lags ~3 ms)
    assert 2.0 <= M.decay_time(x) <= 12.0
    want = 12 * 220.0 * np.sqrt(1 + p.params["inharm"] * 144)
    assert abs(peak_near(x[:secs(1.0)], want, 40) - want) / want < 0.01   # the 12th partial is stretched


@pytest.mark.parametrize("pid", ["guitar_nylon", "guitar_steel"])
def test_the_new_guitars_are_not_thin_or_harsh(pid):
    # round 1: the delay-line nylon was "too thin", the harp "too sharp"; the approved fix sets the bar
    ref, x = library("keys_ks_nylon_v2"), library(pid)
    share = lambda s, lo, hi: M.band_db(s, lo, hi) - M.band_db(s, 20, 20000)
    assert share(x, 80, 300) >= share(ref, 80, 300) - 1.0
    assert share(x, 5000, 20000) <= share(ref, 5000, 20000) + 6.0 if pid == "guitar_steel" else \
        share(x, 5000, 20000) <= share(ref, 5000, 20000)


# ------------------------------------------------------------------ Task 4: vibrato moves the timbre too
@pytest.mark.parametrize("model", ["bowed", "blown"])
def test_vibrato_moves_the_timbre_not_only_the_pitch(model):
    still = note(model, midi=57, dur=2.0, humanize=0.0, vib=0.0, bow_noise=0.0, breath=0.0)
    moving = note(model, midi=57, dur=2.0, humanize=0.0, vib=0.5, vib_delay=0.05, bow_noise=0.0, breath=0.0)
    assert M.motion(moving) > 2.0 * M.motion(still) + 10
