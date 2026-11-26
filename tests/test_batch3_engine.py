"""Engine features added for the 80s / modern / analog preset batch."""
import numpy as np
import pytest

from tymbal import drums as D
from tymbal import fx, measure as M, presets, synths as S
from tymbal.core import SR, osc_saw, osc_sync
from conftest import PATCH

t = np.arange(SR) / SR


def test_hard_sync_keeps_the_master_pitch_and_changes_the_tone():
    master = np.full(SR, 110.0)
    plain, synced = osc_saw(master, 0.0), osc_sync(master, master * 2.7)
    assert np.isfinite(synced).all() and np.abs(synced).max() <= 1.2
    assert abs(M.cents(M.f0(synced, 110.0), 110.0)) < 3.0
    assert M.centroid(synced) > 1.5 * M.centroid(plain)             # energy moves up toward the slave's pitch


def test_sub_voice_sync_and_highpass_are_off_by_default_and_work_when_set():
    base = dict(PATCH["sub"])
    a = S.sub_note(base)(220.0, 0.5, 0.9, 0)
    assert np.array_equal(a, S.sub_note(dict(base, sync=0.0, hpf=0.0))(220.0, 0.5, 0.9, 0))
    hp = S.sub_note(dict(base, hpf=600.0))(110.0, 0.5, 0.9, 0)
    lo = S.sub_note(base)(110.0, 0.5, 0.9, 0)
    assert M.band_db(hp, 60, 250) < M.band_db(lo, 60, 250) - 6.0
    sy = S.sub_note(dict(base, sync=9.0, cutoff=6000, env_amt=0.0))(220.0, 0.5, 0.9, 0)
    assert abs(M.cents(M.f0(sy[SR // 10:], 220.0), 220.0)) < 5.0


def test_gated_reverb_cuts_its_own_tail():
    hit = D.snare("808")
    x = np.vstack([hit, np.zeros((SR, 2))])
    open_tail = fx.plate(x, decay=0.75, mix=0.5)
    gated = fx.gated_reverb(x, decay=0.75, hold=0.25, mix=0.5)
    late = slice(int(0.6 * SR), int(0.9 * SR))
    assert np.abs(open_tail[late]).max() > 10 * max(np.abs(gated[late]).max(), 1e-9)
    assert M.tail_db(gated, 0.1, 0.25) > M.tail_db(x, 0.1, 0.25) + 6.0          # loud room while the gate is open


def test_tape_wobbles_pitch_a_little_and_keeps_level():
    x = np.stack([0.3 * np.sin(2 * np.pi * 440 * np.arange(2 * SR) / SR)] * 2, axis=1)
    y = fx.tape(x, wow=0.3, flutter=0.1, drive_db=3.0)
    assert np.isfinite(y).all() and len(y) == len(x)
    assert abs(M.cents(M.f0(y), 440.0)) < 6.0
    assert abs(M.lufs(y) - M.lufs(x)) < 3.0
    assert not np.allclose(y[SR // 2: SR], fx.tape(x, wow=0.0, flutter=0.0, drive_db=3.0)[SR // 2: SR], atol=1e-3)


def test_tremolo_modulates_level_and_autopan_moves_the_image():
    x = np.stack([0.5 * np.sin(2 * np.pi * 300 * t)] * 2, axis=1)
    e = M.envelope(fx.tremolo(x, rate=5.0, depth=0.6))[SR // 4:]
    assert 20 * np.log10(e.max() / e.min()) > 5.0
    assert M.width(fx.tremolo(x, rate=2.0, depth=0.0, pan=0.8)) > 0.05


def test_blip_is_a_short_tuned_click():
    a = D.blip(1.0, 0, f0=2500.0, decay=0.03)
    assert np.array_equal(a, D.blip(1.0, 0, f0=2500.0, decay=0.03)) and len(a) < 0.3 * SR
    assert abs(M.f0(a) - 2500.0) < 60.0 and "blip" in D.HITS


@pytest.mark.parametrize("p", presets.find(status=None), ids=lambda p: p.id)
def test_every_preset_in_the_store_probes_cleanly(p):
    x = presets.probe(p)
    assert x.ndim == 2 and np.isfinite(x).all() and 0.01 < np.abs(x).max() < 8.0 and abs(x.mean()) < 5e-3
