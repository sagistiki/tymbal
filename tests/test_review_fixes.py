"""Fixes from the whole-branch review of the engine: each test reproduces one finding."""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from tymbal import audition, drums as D, fx, measure as M, presets, synths as S
from tymbal.core import SR, mtof, osc_saw
from tymbal.presets import store
from conftest import PATCH


def test_rumble_follows_the_level_of_what_it_is_fed():
    kick = np.vstack([D.kick("techno"), np.zeros((SR, 2))])
    rel = lambda g: M.tail_db(fx.rumble(kick * g), 0.7, 1.2)        # tail relative to that render's own peak
    assert abs(rel(1.0) - rel(0.25)) < 1.0 and abs(rel(1.0) - rel(0.01)) < 1.0
    assert np.abs(fx.rumble(np.zeros((SR, 2)))).max() == 0.0


def _write(tmp_path, base_id, **changes):
    f = next(Path(store.DATA).glob(f"*/{base_id}.json"))
    d = json.loads(f.read_text(encoding="utf-8"))
    d.update(changes)
    out = tmp_path / "broken_one.json"
    out.write_text(json.dumps(d), encoding="utf-8")
    return out


@pytest.mark.parametrize("base,changes,word", [
    ("fx_pingpong", {"chain": [["delay", {"feedbak": 0.5}]]}, "feedbak"),          # misspelt effect argument
    ("kick_techno", {"params": {}}, "len"),                                        # kick without its parameters
    ("bass_sub_moog", {"params": {"cutof": 300}}, "cutof"),                        # misspelt synth parameter
    ("keys_ks_nylon_v2", {"params": {"exc": "plck"}}, "plck"),                     # unknown excitation
    ("keys_fm_epiano", {"params": {"ops": [{"ratio": 1, "levl": 1}] * 4, "mod": [], "out": [1, 0, 0, 0]}}, "levl"),
    ("perc_tom", {"params": {"f00": 100}}, "f00"),                                 # misspelt hit argument
])
def test_a_wrong_parameter_is_rejected_at_load_with_the_file_name(tmp_path, base, changes, word):
    with pytest.raises(ValueError) as e:
        store.load_file(_write(tmp_path, base, **changes))
    assert "broken_one.json" in str(e.value) and word in str(e.value)


def test_every_shipped_preset_still_loads():
    assert len(presets.find(status=None)) >= 83


def test_full_resonance_state_variable_filter_stays_bounded():
    sub = S.sub_note(dict(PATCH["sub"], filt="svf", res=1.0, cutoff=220.0, env_amt=0.0, keytrack=0.0))(220.0, 1.0, 1.0, 0)
    wt = S.wt_note(dict(PATCH["wt"], res=1.0, cutoff=220.0, env_amt=0.0, keytrack=0.0))(220.0, 1.0, 1.0, 0)
    assert np.abs(sub).max() < 8.0 and np.abs(wt).max() < 8.0


def test_delay_at_high_feedback_tuned_to_the_note_stays_bounded():
    x = np.stack([osc_saw(np.full(2 * SR, 110.0), 0.0)] * 2, axis=1) * 0.5
    y = fx.delay(x, 1 / 110.0 * 4, feedback=0.95, lowpass=18000, highpass=20, mix=0.5)
    assert np.isfinite(y).all() and np.abs(y).max() < 8.0


def test_the_lock_notices_level_and_pitch_changes():
    p = presets.get("lead_fm_brass")
    quiet = replace(p, id="tmp_quiet", params={**p.params, "gain": p.params.get("gain", 0.5) * 0.25})
    assert M.fingerprint_distance(audition.lock(quiet), audition.lock(p)) > 0.5
    b = presets.get("bass_fm")
    sharp = replace(b, id="tmp_sharp", params={**b.params, "ops": [dict(o, cents=o.get("cents", 0) + 15) for o in b.params["ops"]]})
    assert M.fingerprint_distance(audition.lock(sharp), audition.lock(b)) > 0.5
    assert M.fingerprint_distance(audition.lock(p), audition.lock(p)) == 0.0
