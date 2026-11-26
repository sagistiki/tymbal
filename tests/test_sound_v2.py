"""0.2 sound: note values in preset chains, new effects, wavefolding oscillator, FM drums, motion measure."""
import numpy as np
import pytest

from tymbal import fx
from tymbal import measure as M
from tymbal.core import SR, secs
from tymbal.presets import store


def sine(f, seconds, amp=0.5):
    t = np.arange(secs(seconds)) / SR
    x = amp * np.sin(2 * np.pi * f * t)
    return np.stack([x, x], axis=1)


def saw(f, seconds, amp=0.4):
    t = np.arange(secs(seconds)) / SR
    x = amp * (2.0 * ((f * t) % 1.0) - 1.0)
    return np.stack([x, x], axis=1)


def pink(seconds, amp=0.2, seed=3):
    rng = np.random.default_rng(seed)
    n = secs(seconds)
    spec = np.fft.rfft(rng.standard_normal(n))
    spec /= np.sqrt(np.maximum(np.arange(len(spec)), 1))
    x = np.fft.irfft(spec, n)
    x = amp * x / np.abs(x).max()
    return np.stack([x, np.roll(x, 37)], axis=1)


def sweep(f0, f1, seconds, amp=0.4):
    t = np.arange(secs(seconds)) / SR
    f = f0 * (f1 / f0) ** (t / seconds)
    x = amp * np.sin(2 * np.pi * np.cumsum(f) / SR)
    return np.stack([x, x], axis=1)


def fx_preset(chain):
    return store.from_dict({"id": "t", "kind": "fx", "role": "fx", "title": "t", "status": "pending", "params": {},
                            "chain": chain})


# ------------------------------------------------------------------ Task 1: note values in preset chains
def test_a_preset_chain_may_use_note_values_and_follows_the_tempo():
    p = fx_preset([["delay", {"time_l": "1/4", "feedback": 0.0, "mix": 1.0, "highpass": 20.0, "lowpass": 20000.0}]])
    click = np.zeros((SR, 2))
    click[0] = 1.0

    def first_echo(bpm):
        y = store.apply_chain(p, click, bpm=bpm)
        return int(np.argmax(np.abs(y[100:, 0]))) + 100
    assert abs(first_echo(120) - SR * 0.5) < 50 and abs(first_echo(100) - SR * 0.6) < 50
    assert np.array_equal(store.apply_chain(p, click), store.apply_chain(p, click, bpm=120))    # default is 120


def test_a_bad_note_value_in_a_preset_chain_is_refused_at_load():
    with pytest.raises(ValueError, match="1/8x"):
        fx_preset([["delay", {"time_l": "1/8x"}]])
    with pytest.raises(ValueError, match="mix"):
        fx_preset([["delay", {"mix": "lots"}]])


def test_a_session_track_plays_its_preset_chain_at_the_session_tempo():
    from tymbal.session import Session
    echo = [["delay", {"time_l": "1/4", "feedback": 0.0, "mix": 1.0, "highpass": 20.0, "lowpass": 20000.0}]]
    s = Session(bpm=100)
    s.section("a", 1)
    tr = s.track("rim", {"kind": "rim", "params": {}, "chain": echo}, level=-20)
    tr.hits([(0, 1.0)], bars=[0])
    x = s.render().stems["rim"]
    env = np.abs(x[:, 0])
    assert env[int(0.58 * SR):int(0.62 * SR)].max() > 0.2 * env[:int(0.05 * SR)].max()      # echo one beat at 100 BPM


# ------------------------------------------------------------------ Task 2: distortion and dynamics
def test_fold_adds_upper_harmonics_and_no_dc():
    x = sine(110, 1.0, 0.5)
    y = fx.fold(x, drive_db=12)
    assert y.shape == x.shape
    assert M.band_db(y, 2000, 12000) - M.band_db(x, 2000, 12000) > 20 and abs(y.mean()) < 1e-3


def test_multiband_drive_is_transparent_at_zero_and_drives_only_the_chosen_band():
    x = pink(1.0)
    assert abs(M.lufs(fx.multiband_drive(x, low_db=0, mid_db=0, high_db=0)) - M.lufs(x)) < 0.5
    src = sine(60, 1, 0.8) + sine(1000, 1, 0.1)
    y = fx.multiband_drive(src, low_db=0, mid_db=18, high_db=0)
    assert M.band_db(y, 2500, 8000) > M.band_db(src, 2500, 8000) + 15
    assert abs(M.band_db(y, 40, 80) - M.band_db(src, 40, 80)) < 3        # the low band is left alone


def test_clipper_holds_its_ceiling():
    y = fx.clipper(sine(200, 1, 0.9), drive_db=12, ceiling_db=-3)
    assert M.true_peak_db(y) < -2.5 and y.shape == (SR, 2)


def test_ott_brings_quiet_and_loud_parts_together():
    x = np.vstack([sine(300, 0.5, 0.9), sine(300, 0.5, 0.02)])
    y = fx.ott(x, amount=1.0)
    gap = lambda s: M.lufs(s[: SR // 2]) - M.lufs(s[SR // 2:])
    assert gap(y) < gap(x) - 10 and np.isfinite(y).all()


# ------------------------------------------------------------------ Task 3: movement and time
def test_motion_is_zero_for_a_steady_tone_and_large_for_a_sweep():
    assert M.motion(sine(440, 1, .5)) < 30 and M.motion(sweep(200, 4000, 1.0)) > 500
    assert M.motion(np.zeros((SR, 2))) == 0.0


def test_formant_moves_the_spectrum_over_time():
    src = saw(110, 2.0)
    y = fx.formant(src, vowels="ai", time=1.0)
    assert y.shape == src.shape and M.motion(y) > 1.5 * M.motion(src) + 50


def test_ringmod_and_freqshift_move_a_tone():
    assert abs(M.f0(fx.freqshift(sine(440, 1, .5), shift=60), hint=500) - 500) < 5
    y = fx.ringmod(sine(440, 1, .5), freq=100)
    assert M.band_db(y, 330, 350) > M.band_db(y, 430, 450) + 20      # 440 +- 100, the original is gone


def test_pump_dips_at_the_start_of_each_period():
    y = fx.pump(np.full((SR * 2, 2), 0.3), time=0.5, depth_db=12)
    rms = lambda a, b: 20 * np.log10(np.sqrt(np.mean(y[secs(a):secs(b), 0] ** 2)))
    for start in (0.0, 0.5, 1.0, 1.5):
        assert rms(start, start + 0.02) < rms(start + 0.4, start + 0.48) - 8


def test_stutter_and_tapestop_change_length_as_documented():
    x = saw(110, 1.0)
    st = fx.stutter(x, at=0.2, time=0.1, repeats=4)
    assert len(st) == len(x) + secs(0.3)
    assert np.allclose(st[secs(0.2):secs(0.3)], st[secs(0.3):secs(0.4)])
    y = fx.tapestop(x, at=0.5, time=0.25)
    assert np.abs(y[secs(0.8):]).max() < 1e-4 and len(y) == len(x) and np.allclose(y[:secs(0.5)], x[:secs(0.5)])


def test_flanger_and_comb_colour_a_noise():
    n = pink(1.0)
    assert abs(M.centroid(fx.comb(n, freq=500, feedback=0.9, mix=1.0)) - M.centroid(n)) > 200
    f = fx.flanger(n, time=2.0)
    assert np.isfinite(f).all() and f.shape == n.shape
    steady = saw(110, 2.0)
    assert M.motion(fx.flanger(steady, time=1.0, mix=0.7)) > M.motion(steady) + 30      # the sweep moves a steady tone


def test_the_new_effects_take_note_values_in_a_session():
    from tymbal.session import Session
    s = Session(bpm=100)
    s.section("a", 1)
    s.track("pad", "pad_sub_strings", fx=[("pump", {"time": "1/4"}), ("formant", {"time": "1/2"})])
    assert s.tracks["pad"].fx[0][1]["time"] == pytest.approx(0.6)


# ------------------------------------------------------------------ Task 4: wavefolding oscillator, FM drums
def _with(p, **params):
    import dataclasses
    return dataclasses.replace(p, params={**p.params, **params})


def test_oscillator_fold_zero_changes_nothing_and_fold_adds_harmonics():
    from tymbal import presets
    base = presets.get("bass_sub_moog")
    assert np.array_equal(store.probe(base), store.probe(_with(base, fold=0.0, fold_bias=0.0)))
    # a sine through an open filter: a saw already has every harmonic, and the fold sits before the filter
    open_ = _with(base, osc1="sine", osc2_lv=0.0, sub_lv=0.0, cutoff=9000.0, env_amt=0.0)
    folded = store.probe(_with(open_, fold=6.0))
    assert M.band_db(folded, 1000, 6000) > M.band_db(store.probe(open_), 1000, 6000) + 6
    assert np.isfinite(store.probe(_with(base, fold=3.0, fold_bias=0.4))).all()


def test_fmdrum_is_a_pitched_falling_hit_and_silent_at_zero_velocity():
    from tymbal import drums
    x = drums.fmdrum(f0=50, drop=24)
    assert 40 < M.f0(x[secs(0.08):secs(0.3)], hint=50) < 65 and M.decay_time(x) < 0.8
    assert np.abs(drums.fmdrum(vel=0.0)).max() < 1e-6
    bright = drums.fmdrum(f0=50, index=8.0)
    assert M.centroid(bright[:secs(0.05)]) > M.centroid(x[:secs(0.05)])


def test_fmdrum_is_a_preset_kind():
    p = store.from_dict({"id": "fmk", "kind": "fmdrum", "role": "kick", "title": "fm kick", "status": "pending",
                         "params": {"f0": 48.0, "index": 4.0}, "chain": []})
    assert np.isfinite(store.probe(p)).all()
    with pytest.raises(ValueError, match="f00"):
        store.from_dict({"id": "fmk", "kind": "fmdrum", "role": "kick", "title": "x", "status": "pending",
                         "params": {"f00": 48.0}, "chain": []})


def test_multiband_drive_keeps_each_band_at_its_level():
    src = sine(60, 1, 0.5) + sine(1000, 1, 0.2)
    for drive in (12, 30):
        y = fx.multiband_drive(src, low_db=0, mid_db=drive, high_db=drive)
        assert abs(M.lufs(y) - M.lufs(src)) < 1.5, drive          # timbre changes, level stays


def test_length_is_measured_from_the_attack_not_from_the_loudest_moment():
    from tymbal.presets import VOCABULARY
    length = VOCABULARY["length"][1]
    t = np.arange(secs(1.5)) / SR
    flat = np.where(t < 1.0, 1.0, np.exp(-(t - 1.0) / 0.05)) * np.sin(2 * np.pi * 55 * t) * 0.5
    flat[secs(0.9)] = 0.501                                        # a clipped plateau whose peak sample comes late
    assert length(np.stack([flat, flat], axis=1)) > 1.0


def test_multiband_drive_leaves_no_dc_on_a_lopsided_wave():
    t = np.arange(SR) / SR
    lop = 0.6 * np.maximum(np.sin(2 * np.pi * 220 * t), -0.2) + 0.2 * np.sin(2 * np.pi * 330 * t)
    lop = np.stack([lop - lop.mean()] * 2, axis=1)
    y = fx.multiband_drive(lop, mid_db=24, high_db=12)
    assert abs(y[secs(0.1):].mean()) < 1e-3
