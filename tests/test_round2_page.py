import json, subprocess, sys
from pathlib import Path

def test_round2_page_has_one_row_per_fix():
    root = Path(__file__).parents[1]
    subprocess.run([sys.executable, str(root / "scripts/round2.py")], check=True)
    man = json.loads((root / "out/round-02/manifest.json").read_text(encoding="utf-8"))
    assert len(man) == 23 and all(c["id"].endswith("_v2") and c["labels"] == ["גרסה 2", "גרסה 1"] for c in man)
    assert all((root / "out/round-02/audio" / f"{c['id']}_alt.mp3").exists() for c in man)
    notes = {c["id"]: c["prev_note"] for c in man}
    assert notes["snare_boom_bap_v2"] == "יותר חד וקצר נדרש" and notes["keys_fm_bell_v2"] == ""
