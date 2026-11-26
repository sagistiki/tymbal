"""Listening round 3: Sagi heard every pending sound and approved them all in one message."""
import json
from pathlib import Path

from tymbal import presets

RECORD = json.loads((Path(__file__).resolve().parent.parent / "docs" / "listening" / "round-03.json").read_text(encoding="utf-8"))


def test_every_round_three_sound_is_approved_and_locked():
    ids = {c["id"] for c in RECORD["clips"] if c["kind"] == "sound"}
    assert len(ids) == 49
    for pid in ids:
        p = presets.get(pid)
        assert p.status == "approved" and p.round == 3 and p.fingerprint is not None and len(p.fingerprint) == 43, pid


def test_nothing_from_round_three_or_before_is_still_waiting():
    assert [p.id for p in presets.find(status="pending") if p.round <= 3] == []


def test_the_record_says_how_the_approval_was_given():
    assert RECORD["round"] == 3 and RECORD["rated_by"] == "Sagi" and "in one message" in RECORD["note"]
    assert {c["rating"] for c in RECORD["clips"]} == {"good"}
