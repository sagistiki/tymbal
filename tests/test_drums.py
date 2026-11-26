import numpy as np, pytest
from tymbal.core import SR
from tymbal import drums as D, measure as M

ALL = ([lambda v, s, k=k: D.kick(k, v, s) for k in D.KICKS] + [lambda v, s, k=k: D.snare(k, v, s) for k in D.SNARES] +
       [D.rim, D.clap, D.hat_closed, D.hat_open, D.shaker, D.cowbell, D.tom, D.conga, D.taiko])

@pytest.mark.parametrize("fn", ALL)
def test_hit_is_finite_stereo_deterministic_and_ends_silent(fn):
    a, b = fn(1.0, 2), fn(1.0, 2)
    assert a.ndim == 2 and a.shape[1] == 2 and np.isfinite(a).all() and np.array_equal(a, b)
    assert np.abs(a[-16:]).max() < 0.01 and abs(a.mean()) < 5e-3

def test_velocity_changes_level():
    assert np.abs(D.snare("808", 0.3, 0)).max() < np.abs(D.snare("808", 1.0, 0)).max()

def test_kick_fundamentals():
    for name, lo, hi in (("808_long", 40, 55), ("techno", 42, 58), ("boom_bap", 48, 66)):
        x = D.kick(name)[int(0.08 * SR):, 0]
        assert lo <= M.f0(x) <= hi

def test_808_bass_follows_pitch_and_slides():
    x = D.bass808([(0, 0.8, 29, 1.0), (1.0, 0.8, 36, 1.0)], 2.0)
    assert abs(M.cents(M.f0(x[int(0.3 * SR): int(0.7 * SR)]), 43.65)) < 15
    assert abs(M.cents(M.f0(x[int(1.3 * SR): int(1.7 * SR)]), 65.41)) < 15

def test_impact_and_riser_shapes():
    assert D.impact().shape[1] == 2 and abs(len(D.riser(4.0)) - 4 * SR) <= 1
    r = D.riser(4.0); assert np.abs(r[: SR // 2]).max() < 0.2 * np.abs(r).max()
