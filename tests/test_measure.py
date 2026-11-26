import numpy as np
from tymbal.core import SR
from tymbal import measure as M

t = np.arange(2 * SR) / SR
sine = lambda f, a=0.1: np.stack([a * np.sin(2 * np.pi * f * t)] * 2, axis=1)

def test_lufs_of_stereo_1k_sine():            # -20 dBFS peak sine in both channels reads -20 LUFS
    assert abs(M.lufs(sine(997.0)) - (-20.0)) < 0.3

def test_level_hits_target_and_ceiling():
    click = np.zeros((SR, 2)); click[100:110] = 1.0; click[5000:] += sine(200.0, 0.01)[: SR - 5000]
    y = M.level(click, -18.0)
    assert M.true_peak_db(y) <= -1.0 + 0.05
    assert abs(M.lufs(M.level(sine(300.0), -18.0)) + 18.0) < 0.2

def test_band_db_and_centroid():
    assert M.band_db(sine(100.0), 60, 250) > -0.1 and M.band_db(sine(100.0), 2000, 6000) < -60
    assert abs(M.centroid(sine(1000.0)) - 1000.0) < 20

def test_decay_and_release_time():
    x = np.exp(-t / 0.1) * np.sin(2 * np.pi * 200 * t)     # 40 dB takes 0.1 * ln(100) = 0.46 s
    assert abs(M.decay_time(x, 40.0) - 0.46) < 0.05
    g = np.where(t < 1.0, 1.0, np.exp(-(t - 1.0) / 0.05)) * np.sin(2 * np.pi * 200 * t)
    assert abs(M.release_time(g, 1.0, 40.0) - 0.23) < 0.04

def test_env_bumps_counts_a_second_swell():
    smooth_decay = np.exp(-t / 0.3) * np.sin(2 * np.pi * 300 * t)
    bumpy = smooth_decay * (1 + 0.8 * np.exp(-((t - 0.5) / 0.05) ** 2))
    assert M.env_bumps(smooth_decay) == 0 and M.env_bumps(bumpy) == 1

def test_f0_and_cents():
    assert abs(M.cents(M.f0(sine(220.0)), 220.0)) < 1.0
    assert abs(M.cents(446.0, 440.0) - 23.45) < 0.1

def test_width_and_fingerprint():
    assert M.width(sine(200.0)) < 1e-6
    a, b = M.fingerprint(sine(200.0)), M.fingerprint(sine(200.0) * 0.5)
    assert len(a) == 40 and M.fingerprint_distance(a, b) < 0.15      # level-independent
    assert M.fingerprint_distance(a, M.fingerprint(sine(2000.0))) > 20
