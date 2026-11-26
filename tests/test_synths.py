import numpy as np, pytest
from tymbal.core import SR, mtof
from tymbal import synths as S, measure as M
from conftest import PATCH

ENG = list(PATCH)          # "sub", "fm", "wt", "ks", "modal"

@pytest.mark.parametrize("eng", ENG)
@pytest.mark.parametrize("midi", [45, 69])
def test_engine_is_in_tune(eng, midi):
    x = S.ENGINES[eng](PATCH[eng])(float(mtof(midi)), 1.0, 0.9, 0)
    assert abs(M.cents(M.f0(x[SR // 10: SR], float(mtof(midi))), float(mtof(midi)))) <= 3.0

@pytest.mark.parametrize("eng", ENG)
def test_engine_is_finite_deterministic_and_ends_silent(eng):
    v = S.ENGINES[eng](PATCH[eng])
    a, b = v(220.0, 0.5, 0.8, 3), v(220.0, 0.5, 0.8, 3)
    assert np.isfinite(a).all() and np.array_equal(a, b)
    assert np.abs(a[-64:]).max() < 0.01 * np.abs(a).max()
    assert abs(a.mean()) < 2e-3

@pytest.mark.parametrize("eng", ENG)
def test_five_millisecond_note_does_not_click(eng):         # Review Focus 1
    x = S.ENGINES[eng](PATCH[eng])(440.0, 0.005, 1.0, 0)
    assert np.isfinite(x).all() and np.abs(x[-32:]).max() < 0.02

def test_fm_at_c8_does_not_alias_below_the_fundamental():   # Review Focus 2
    f = float(mtof(108))
    x = S.fm_note(PATCH["fm"])(f, 0.5, 1.0, 0).mean(axis=1)
    w = np.abs(np.fft.rfft(x * np.hanning(len(x)))); fr = np.fft.rfftfreq(len(x), 1 / SR)
    assert 20 * np.log10(w[(fr > 60) & (fr < f * 0.9)].max() / w.max()) < -50.0

def test_glide_starts_on_the_first_note():                  # regression: chirp from 1 Hz
    f, gate, vel = S.line_arrays([(0.0, 0.5, 60, 1.0), (0.5, 0.5, 67, 1.0, True)], 1.2, glide=0.05)
    assert abs(f[0] - float(mtof(60))) < 0.01 and gate[int(0.5 * SR)] == 1.0

def test_ladder_self_oscillation_patch_stays_bounded():     # Review Focus 3
    p = dict(PATCH["sub"], res=1.0, drive=1.0, cutoff=600)
    x = S.sub_note(p)(110.0, 1.0, 1.0, 0)
    assert np.isfinite(x).all() and np.abs(x).max() < 8.0
