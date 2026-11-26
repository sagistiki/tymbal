import numpy as np
from tymbal.core import SR, n2m, mtof, osc_saw, osc_pulse, env_gate, smooth, svf, ladder

def spectrum_peak_hz(x):
    w = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    return np.argmax(w) * SR / len(x)

def test_note_helpers():
    assert n2m("A4") == 69 and n2m("C4") == 60 and n2m("Bb3") == 58 and n2m("F#2") == 42
    assert abs(float(mtof(69)) - 440.0) < 1e-9

def test_saw_is_in_tune_and_has_no_dc():
    x = osc_saw(np.full(SR, 440.0), 0.0)
    assert abs(spectrum_peak_hz(x) - 440.0) < 1.0
    assert abs(x.mean()) < 1e-3

def test_saw_aliases_stay_out_of_the_band_below_the_note():   # measured on the spike: -66 dB
    x = osc_saw(np.full(SR, 5000.0), 0.0)
    w = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    f = np.fft.rfftfreq(len(x), 1 / SR)
    assert 20 * np.log10(w[f < 4900.0].max() / w.max()) < -55.0

def test_pulse_has_no_dc_at_any_width():
    for pw in (0.1, 0.5, 0.9):
        assert abs(osc_pulse(np.full(SR, 220.0), np.full(SR, pw), 0.0).mean()) < 5e-3

def test_env_gate_retriggers_and_releases():
    g = np.zeros(SR); g[:12000] = 1; g[24000:36000] = 1; g[23997:24000] = 0
    e = env_gate(g, 0.005, 0.1, 0.5, 0.05)
    assert e.max() <= 1.0 and e[11999] > 0.45 and e[23000] < 0.01 and e[24400] > 0.9

def test_smooth_starts_on_first_value():          # regression: glide used to chirp up from 1 Hz
    y = smooth(np.full(1000, 5.0), 0.01)
    assert abs(y[0] - 5.0) < 1e-6

def test_filters_stay_bounded_at_full_resonance():
    x = osc_saw(np.full(SR, 110.0), 0.0)
    fc = np.full(SR, 800.0)
    assert np.isfinite(ladder(x, fc, 1.0, 1.0)).all() and np.abs(ladder(x, fc, 1.0, 1.0)).max() < 8.0
    assert np.isfinite(svf(x, fc, 1.0, 0)).all()
