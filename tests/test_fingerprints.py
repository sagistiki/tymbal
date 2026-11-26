# tests/test_fingerprints.py
"""A sound Sagi has listened to must not change: approved presets, and the round-1 versions kept for comparison."""
import pytest
from tymbal import presets, audition, measure as M

LOCKED = [p for p in presets.find(status=None) if p.fingerprint is not None]


def test_every_approved_preset_is_locked():
    assert all(p.fingerprint is not None for p in presets.find(include_replaced=True))


def test_every_round_one_preset_is_locked():
    assert sum(1 for p in LOCKED if p.round == 1) == 60


@pytest.mark.parametrize("p", LOCKED, ids=lambda p: p.id)
def test_locked_sound_has_not_changed(p):
    assert len(p.fingerprint) == 43 and M.fingerprint_distance(audition.lock(p), p.fingerprint) <= 0.5
