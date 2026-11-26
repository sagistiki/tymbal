# tests/test_presets.py
import json, numpy as np, pytest
from pathlib import Path
from tymbal import presets
from tymbal.presets import store

R1 = {c["id"]: c for c in json.loads((Path(__file__).parents[1] / "docs/listening/round-01.json").read_text(encoding="utf-8"))["clips"] if c["section"] != "ctx"}

def test_library_matches_round_one():
    everything = {p.id: p for p in presets.find(status=None)}
    assert set(R1) <= set(everything) and len(R1) == 60
    # "good" stays approved for good; "mid" and unmarked were pending until a later round settled them
    want = {"good": {"approved"}, "mid": {"pending", "rejected"}, "": {"pending", "rejected"}, "bad": {"rejected"}}
    for cid, c in R1.items():
        assert everything[cid].status in want[c["rating"]] and everything[cid].note == c["note"]
    assert len([p for p in presets.find(status="approved", include_replaced=True) if p.round == 1]) == 44   # 45 "good" minus ctx_dramatic


def test_find_hides_a_version_replaced_by_an_approved_fix():
    ids = {p.id for p in presets.find()}
    assert "hat_closed_v2" in ids and "hat_closed" not in ids           # v2 approved in round 2 replaces v1
    assert "bass_wt_reese" in ids and "bass_wt_reese_v2" not in ids     # Sagi: keep version 1
    assert "hat_closed" in {p.id for p in presets.find(include_replaced=True)}

def test_find_defaults_to_approved():
    assert all(p.status == "approved" for p in presets.find())
    assert "keys_ks_harp" not in {p.id for p in presets.find(role="keys")}

@pytest.mark.parametrize("pid", sorted(R1))
def test_every_preset_probes_cleanly(pid):
    x = presets.probe(pid)
    assert x.ndim == 2 and np.isfinite(x).all() and 0.01 < np.abs(x).max() < 8.0

@pytest.mark.parametrize("broken,word", [({"kind": "nope"}, "kind"), ({"chain": [["nofx", {}]]}, "nofx"),
                                           ({"params": None}, "params")])
def test_bad_preset_file_is_rejected_at_load(tmp_path, broken, word):     # Review Focus 5
    good = json.loads((Path(store.DATA) / "sub" / "bass_sub_moog.json").read_text(encoding="utf-8"))
    f = tmp_path / "broken_one.json"; f.write_text(json.dumps({**good, **broken}))
    with pytest.raises(ValueError) as e:
        store.load_file(f)
    assert "broken_one.json" in str(e.value) and word in str(e.value)
