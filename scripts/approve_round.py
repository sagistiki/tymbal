"""Approve a listening round: every family in it becomes approved and each listening point is locked.

    python scripts/approve_round.py 5 "note about how Sagi approved it" [family ...]

Writes docs/listening/round-NN.json (every point rated good) and saves the presets with their locks.
Run it only after the person has approved the round.
"""
import dataclasses
import json
import sys
from datetime import date
from pathlib import Path

from tymbal import audition
from tymbal.presets import macro_points, store

ROOT = Path(__file__).resolve().parent.parent


def approve(rnd, note, ids=None):
    fams = [p for p in store.find(status=None) if p.round == rnd and p.status == "pending" and (not ids or p.id in ids)]
    clips = []
    for p in sorted(fams, key=lambda q: q.id):
        locks = audition.lock_points(p)
        q = dataclasses.replace(p, status="approved", fingerprint=list(audition.lock(p)),
                                macro_fingerprints={k: list(v) for k, v in locks.items()})
        store.save(q)
        for name, _ in macro_points(p):
            clips.append({"id": f"{p.id}__{name.replace('=', '_')}", "family": p.id, "point": name,
                          "rating": "good", "note": ""})
    rec = {"round": rnd, "date": date.today().isoformat(), "rated_by": "Sagi", "note": note, "clips": clips}
    out = ROOT / "docs" / "listening" / f"round-{rnd:02d}.json"
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return [p.id for p in fams]


if __name__ == "__main__":
    print(approve(int(sys.argv[1]), sys.argv[2], sys.argv[3:] or None))
