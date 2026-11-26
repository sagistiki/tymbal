import numpy as np
from tymbal.core import SR, osc_saw
from tymbal import fx, measure as M

def impulse(n=SR // 10):
    x = np.zeros((n, 2)); x[10] = 1.0; return x

def rt60(h):
    e = np.cumsum((h[:, 0] ** 2)[::-1])[::-1]; e = 10 * np.log10(e / e[0] + 1e-12)
    return (np.argmax(e < -35) - np.argmax(e < -5)) / SR * 2

def test_fdn_decay_tracks_rt60():
    for target in (0.6, 2.0):
        assert abs(rt60(fx.fdn_reverb(impulse(), rt60=target, mix=1.0)) / target - 1.0) < 0.3

def test_plate_is_decorrelated_and_decays():
    h = fx.plate(impulse(), decay=0.6, mix=1.0)
    assert abs(np.corrcoef(h[:, 0], h[:, 1])[0, 1]) < 0.3 and np.abs(h[-SR // 10:]).max() < 1e-3

def test_delay_first_echo_lands_on_time():
    h = fx.delay(impulse(), 0.25, 0.25, feedback=0.0, lowpass=18000, highpass=20, mix=1.0)
    echo = np.argmax(np.abs(h[100:, 0])) + 100
    assert abs(echo - (10 + 0.25 * SR)) <= 2

def test_limiter_never_passes_its_ceiling():
    x = np.random.default_rng(0).standard_normal((SR, 2)) * 2.0
    assert np.abs(fx.limit(x, -1.0)).max() <= 10 ** (-1.0 / 20) + 1e-9

def test_compressor_static_curve():          # 12 dB over threshold at 4:1 leaves 3 dB over
    x = np.full((SR, 2), 10 ** (-6 / 20))
    y = fx.compress(x, threshold=-18.0, ratio=4.0, attack=0.001, release=0.05, knee=0.0)
    assert abs(20 * np.log10(y[-1, 0]) - (-15.0)) < 0.3

def test_tube_saturation_leaves_no_dc_step():   # regression: mean subtraction clicked at buffer end
    x = np.zeros(SR); x[:SR // 2] = osc_saw(np.full(SR // 2, 110.0), 0.0)
    y = fx.saturate(x, 14.0, "tube")
    assert np.abs(y[-SR // 8:]).max() < 1e-3

def test_extreme_settings_stay_bounded():       # Review Focus 3
    x = np.stack([osc_saw(np.full(SR, 110.0), 0.0)] * 2, axis=1) * 0.5
    for y in (fx.delay(x, 0.1, feedback=0.95, mix=0.5), fx.plate(x, decay=0.95, mix=0.5),
              fx.fdn_reverb(x, rt60=12.0, mix=0.5)):
        assert np.isfinite(y).all() and np.abs(y).max() < 8.0

def test_registry_lists_every_effect():
    assert {"plate", "room", "hall", "cathedral", "fdn_reverb", "delay", "chorus", "ensemble", "phaser", "widen",
            "growl", "saturate", "bitcrush", "compress", "duck", "limit", "master"} <= set(fx.FX)


def test_true_peak_limiting_catches_what_sample_peaks_miss():
    t = np.arange(SR) / SR
    # a sine at a quarter of the sample rate, phased so every sample falls short of the real crest
    x = np.stack([np.sin(2 * np.pi * (SR / 4) * t + np.pi / 4)] * 2, axis=1) * 1.2
    plain, tp = fx.limit(x, -1.0), fx.limit(x, -1.0, true_peak=True)
    assert M.true_peak_db(plain) > -0.5                       # the ordinary limiter lets the real peak through
    assert M.true_peak_db(tp) <= -0.9
