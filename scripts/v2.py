"""Dev helper: write a round-2 version of a preset. v2(old_id, params=..., chain=..., audition=..., **fields)."""
from dataclasses import replace

from tymbal import presets


def v2(old_id, params=None, chain=None, audition=None, replace_params=False, **fields):
    old = presets.get(old_id)
    p = dict(old.params) if not replace_params else {}
    p.update(params or {})
    new = replace(old, id=old_id + "_v2", params=p, chain=tuple(tuple(c) for c in chain) if chain is not None else old.chain,
                  audition={**old.audition, **(audition or {})}, status="pending", round=2, note="", supersedes=old_id,
                  fingerprint=None, **fields)
    presets.save(new)
    return new
