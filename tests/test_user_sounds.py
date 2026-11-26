"""Sounds a user (or the agent) makes: inline patches in a session, and a user preset folder beside the library."""
import json

import numpy as np
import pytest

from tymbal import measure as M, presets
from tymbal.core import SR
from tymbal.presets import Preset, store
from tymbal.session import Session

PATCH = {"kind": "sub", "params": {"osc1": "saw", "cutoff": 900, "env_amt": 3.0, "fd": 0.2, "fs": 0.0, "ad": 0.4, "as_": 0.0},
         "chain": [["room", {"mix": 0.1}]]}


def test_a_session_track_can_be_an_inline_patch():
    s = Session(bpm=120)
    s.section("a", 1)
    s.track("pluck", PATCH, level=-18).at(0, [(0, 2, "A3", 0.9), (4, 2, "E4", 0.9)])
    r = s.render()
    assert r.report["problems"] == [] and abs(M.cents(M.f0(r.stems["pluck"][: SR // 4], 220.0), 220.0)) < 10


def test_an_inline_patch_is_checked_like_a_preset():
    s = Session(bpm=120)
    with pytest.raises(ValueError, match="cutof"):
        s.track("bad", {"kind": "sub", "params": {"cutof": 100}})
    with pytest.raises(ValueError, match="kind"):
        s.track("bad", {"kind": "nope", "params": {}})


def test_user_presets_live_beside_the_library_and_never_inside_it(tmp_path, monkeypatch):
    monkeypatch.setenv("TYMBAL_PRESETS", str(tmp_path))
    store.reload()
    mine = Preset(id="my_pluck", kind="sub", role="keys", title="My pluck", params=PATCH["params"], status="pending")
    path = presets.save(mine, user=True)
    assert path.parent.parent == tmp_path and json.loads(path.read_text(encoding="utf-8"))["id"] == "my_pluck"
    assert presets.get("my_pluck").title == "My pluck" and "my_pluck" not in {p.id for p in presets.find()}   # pending: not offered
    assert not list(store.DATA.glob("*/my_pluck.json"))
    monkeypatch.delenv("TYMBAL_PRESETS")
    store.reload()
    with pytest.raises(KeyError):
        presets.get("my_pluck")


def test_a_user_preset_cannot_shadow_a_library_sound(tmp_path, monkeypatch):
    monkeypatch.setenv("TYMBAL_PRESETS", str(tmp_path))
    store.reload()
    with pytest.raises(ValueError, match="bass_sub_moog"):
        presets.save(Preset(id="bass_sub_moog", kind="sub", role="bass", title="x", params={}), user=True)
    monkeypatch.delenv("TYMBAL_PRESETS")
    store.reload()
