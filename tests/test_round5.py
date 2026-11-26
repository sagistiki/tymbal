"""Listening round 5: Sagi approved the 12 acoustic families after his notes were applied."""
import json
from pathlib import Path

import pytest

from tymbal import audition
from tymbal import measure as M
from tymbal.presets import macro_points, store, with_macros

RECORD = json.loads((Path(__file__).resolve().parent.parent / "docs" / "listening" / "round-05.json").read_text(encoding="utf-8"))
FAMILIES = sorted({c["family"] for c in RECORD["clips"]})


def test_the_record_holds_sixteen_families_and_how_they_were_approved():
    assert len(FAMILIES) == 12 and RECORD["rated_by"] == "Sagi" and "כל השאר אני מאשר" in RECORD["note"]
    assert {c["rating"] for c in RECORD["clips"]} == {"good"}


@pytest.mark.parametrize("fid", FAMILIES)
def test_every_family_is_approved_and_every_point_is_locked(fid):
    p = store.get(fid)
    assert p.status == "approved" and p.round == 5 and p.fingerprint is not None
    assert list(p.macro_fingerprints) == [name for name, _ in macro_points(p)]


@pytest.mark.parametrize("fid", FAMILIES)
def test_no_point_of_an_approved_family_has_changed(fid):
    p = store.get(fid)
    for name, values in macro_points(p):
        assert M.fingerprint_distance(audition.lock(with_macros(p, values)), p.macro_fingerprints[name]) <= 0.5, name
