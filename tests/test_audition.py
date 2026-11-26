"""Every preset can be auditioned, and the clip lands on its loudness target."""
import numpy as np
import pytest

from tymbal import audition, measure as M, presets


def test_stabs_phrase_is_four_bars_of_chords():
    notes, total = audition._phrase_notes({"phrase": "stabs"})
    assert total == pytest.approx(10.4) and len(notes) == 4 * 3 * 4          # 4 bars, 3 hits, 4-note chords
    assert min(n[0] for n in notes) == 0.0 and all(len(n) == 4 for n in notes)


@pytest.mark.parametrize("p", [p for p in presets.find(status=None) if p.round >= 3], ids=lambda p: p.id)
def test_new_preset_auditions_at_its_target(p):
    x = audition.clip(p)
    assert np.isfinite(x).all() and len(x) > 4800
    assert abs(M.lufs(x) - p.audition.get("target", -18.0)) < 0.8 and M.true_peak_db(x) <= -0.9
