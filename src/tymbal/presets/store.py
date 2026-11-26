"""Preset store: one JSON file per preset under data/<kind>/<id>.json.

A preset is a sound source (engine parameters), an insert chain, and an approval status set in a
listening round. The library that ships is read-only; find() returns approved presets by default.
"""
import inspect
import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from .. import drums, fx, synths
from ..core import SR, mtof, note_seconds, secs, to_stereo
from . import macros

DATA = Path(__file__).parent / "data"
SYNTH_KINDS = ("sub", "fm", "wt", "ks", "modal", "acoustic")
KINDS = SYNTH_KINDS + tuple(drums.HITS) + ("bass808", "impact", "riser", "fx")
ROLES = ("bass", "keys", "pad", "lead", "cine", "kick", "snare", "hat", "perc", "fx")
STATUSES = ("approved", "pending", "rejected")
_REQUIRED = ("id", "kind", "role", "title", "params", "chain", "status")

_SYNTH_KEYS = {
    "sub": set(synths.SUB_DEFAULT),
    "wt": set(synths.WT_DEFAULT),
    "ks": set(synths.KS_DEFAULT),
    "modal": set(synths.MODAL_DEFAULT) | {"modes"},
    "acoustic": set(synths.ACOUSTIC_DEFAULT),
    "fm": {"ops", "mod", "out", "keyscale", "stereo_cents", "width", "gain", "vib", "vib_rate", "vib_delay",
           "phase_rand", "vel_amp"},
}
_FM_OP_KEYS = {"ratio", "level", "a", "d", "s", "r", "vel", "fixed", "cents"}
_DICT_HITS = {"kick": set(drums.KICKS["boom_bap"]), "snare": set(drums.SNARES["boom_bap"])}
_OPTIONAL = {"snare": {"n_split"}}


def _arg_names(fn, skip):
    return {n for n in inspect.signature(fn).parameters if n not in skip}


def _check_params(kind, params, bad):
    """Reject a misspelt or missing parameter here, where the file name is known, not later at render time."""
    if kind in _SYNTH_KEYS:
        for k in params:
            if k not in _SYNTH_KEYS[kind]:
                raise bad(f"unknown parameter '{k}' for a '{kind}' preset")
        if kind == "ks" and params.get("exc", "noise") not in ("noise", "pluck"):
            raise bad(f"exc must be 'noise' or 'pluck', not '{params['exc']}'")
        if kind == "modal" and not params.get("modes"):
            raise bad("a modal preset needs 'modes'")
        if kind == "fm":
            ops = params.get("ops")
            if not (isinstance(ops, list) and len(ops) == 4 and all(isinstance(o, dict) for o in ops)):
                raise bad("an fm preset needs 'ops': a list of 4 operator objects")
            for o in ops:
                for k in o:
                    if k not in _FM_OP_KEYS:
                        raise bad(f"unknown operator field '{k}'")
                if "ratio" not in o or "level" not in o:
                    raise bad("every fm operator needs 'ratio' and 'level'")
            if len(params.get("out", ())) != 4:
                raise bad("an fm preset needs 'out': 4 carrier levels")
    elif kind in _DICT_HITS:
        allowed = _DICT_HITS[kind] | _OPTIONAL.get(kind, set())
        missing = sorted(_DICT_HITS[kind] - set(params))
        if missing:
            raise bad(f"a {kind} preset is missing parameter(s): {', '.join(missing)}")
        for k in params:
            if k not in allowed:
                raise bad(f"unknown parameter '{k}' for a '{kind}' preset")
    elif kind != "fx":
        fn = getattr(drums, kind)
        allowed = _arg_names(fn, {"vel", "seed", "notes", "total"})
        for k in params:
            if k not in allowed:
                raise bad(f"unknown parameter '{k}' for a '{kind}' preset")


def _check_chain_args(name, args, bad):
    allowed = _arg_names(fx.FX[name], {"x", "key"})
    for k, v in args.items():
        if k not in allowed:
            raise bad(f"effect '{name}' has no argument '{k}'")
        if isinstance(v, str) and k.startswith("time"):
            try:
                note_seconds(v, 120.0)
            except ValueError as e:
                raise bad(f"effect '{name}': {e}") from None
        elif isinstance(v, str) and not isinstance(inspect.signature(fx.FX[name]).parameters[k].default, str):
            raise bad(f"effect '{name}': '{k}' must be a number, not '{v}'")


@dataclass(frozen=True)
class Preset:
    id: str
    kind: str
    role: str
    title: str
    params: dict
    chain: tuple = ()
    status: str = "pending"
    character: str = ""
    genres: tuple = ()
    round: int = 0
    note: str = ""
    supersedes: str | None = None
    source: str = ""
    fingerprint: tuple | None = None
    title_he: str = ""
    character_he: str = ""
    audition: dict = field(default_factory=dict)
    macros: dict = field(default_factory=dict)              # a family: macro name -> {target: [low, high(, "log")]}
    macro_fingerprints: dict = field(default_factory=dict)  # point name ("dirt=1") -> locked fingerprint


def load_file(path):
    """Read and validate one preset file. Errors name the file."""
    path = Path(path)
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"{path.name}: not valid JSON ({e})") from None
    return from_dict(d, path.name)


def from_dict(d, name="<inline>"):
    """Validate a preset given as a dict (a file's content, or a patch written inline in a session)."""
    def bad(msg):
        return ValueError(f"{name}: {msg}")

    if not isinstance(d, dict):
        raise bad("a preset must be a JSON object")
    for key in _REQUIRED:
        if key not in d:
            raise bad(f"missing field '{key}'")
    if d["kind"] not in KINDS:
        raise bad(f"unknown kind '{d['kind']}'")
    if d["role"] not in ROLES:
        raise bad(f"unknown role '{d['role']}'")
    if d["status"] not in STATUSES:
        raise bad(f"unknown status '{d['status']}'")
    if not isinstance(d["params"], dict):
        raise bad("params must be an object")
    if not isinstance(d["chain"], list):
        raise bad("chain must be a list of [effect name, arguments]")
    chain = []
    for step in d["chain"]:
        if not (isinstance(step, list) and len(step) == 2 and isinstance(step[1], dict)):
            raise bad("each chain step must be [effect name, arguments object]")
        if not isinstance(step[0], str) or step[0] not in fx.FX:
            raise bad(f"unknown effect '{step[0]}' in chain")
        _check_chain_args(step[0], step[1], bad)
        chain.append((step[0], step[1]))
    _check_params(d["kind"], d["params"], bad)
    macros.check(d, bad)
    unknown = set(d) - set(Preset.__dataclass_fields__)
    if unknown:
        raise bad(f"unknown field(s): {', '.join(sorted(unknown))}")
    d = dict(d, chain=tuple(chain), genres=tuple(d.get("genres", ())))
    if d.get("fingerprint") is not None:
        d["fingerprint"] = tuple(d["fingerprint"])
    if d.get("macro_fingerprints"):
        d["macro_fingerprints"] = {k: tuple(v) for k, v in d["macro_fingerprints"].items()}
    return Preset(**d)


_cache = None


def user_dir():
    """Where a user's own presets live: $TYMBAL_PRESETS, else ./tymbal-presets when that folder exists."""
    env = os.environ.get("TYMBAL_PRESETS")
    if env:
        return Path(env)
    local = Path.cwd() / "tymbal-presets"
    return local if local.is_dir() else None


def reload():
    """Forget what was read from disk (after the user folder changes)."""
    global _cache
    _cache = None


def _all():
    global _cache
    if _cache is None:
        _cache = {}
        for f in sorted(DATA.glob("*/*.json")):
            p = load_file(f)
            _cache[p.id] = p
        u = user_dir()
        if u is not None:
            for f in sorted(u.glob("*/*.json")):
                p = load_file(f)
                if p.id in _cache:
                    raise ValueError(f"{f.name}: a user preset cannot reuse the library id '{p.id}'")
                _cache[p.id] = p
    return _cache


def get(preset_id):
    try:
        return _all()[preset_id]
    except KeyError:
        raise KeyError(f"no preset named '{preset_id}'") from None


def find(kind=None, role=None, status="approved", include_replaced=False):
    """Presets matching the filters. status=None returns every status.

    An approved preset that a newer approved version supersedes is left out unless include_replaced is set
    (or status is None): the library offers one current version of each sound.
    """
    everything = _all().values()
    replaced = set() if include_replaced or status is None else {
        p.supersedes for p in everything if p.supersedes and p.status == "approved"}
    return [p for p in everything
            if (kind is None or p.kind == kind) and (role is None or p.role == role)
            and (status is None or p.status == status) and p.id not in replaced]


def save(p, user=False):
    """Write a preset. user=True writes to the user's own folder, which survives updates of the library."""
    global _cache
    d = asdict(p)
    d["chain"] = [[n, a] for n, a in p.chain]
    d["genres"] = list(p.genres)
    d["fingerprint"] = list(p.fingerprint) if p.fingerprint is not None else None
    d["macro_fingerprints"] = {k: list(v) for k, v in p.macro_fingerprints.items()}
    if not d["macros"]:
        del d["macros"], d["macro_fingerprints"]
    if user:
        base = user_dir() or Path.cwd() / "tymbal-presets"
        if list(DATA.glob(f"*/{p.id}.json")):
            raise ValueError(f"'{p.id}' is a library sound; give your version another id")
        from_dict(json.loads(json.dumps(d)), f"{p.id}.json")
    else:
        base = DATA
    path = base / p.kind / f"{p.id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    _cache = None
    return path


def _resolve(p):
    return get(p) if isinstance(p, str) else p


def _timed(args, bpm):
    """Chain arguments with note values ("1/8d") turned into seconds at this tempo."""
    return {k: note_seconds(v, bpm) if isinstance(v, str) and k.startswith("time") else v for k, v in args.items()}


def apply_chain(p, x, key=None, bpm=120.0):
    """Run a track through the preset's insert chain. key feeds sidechain steps (defaults to the track).
    bpm turns note values in the chain into seconds; outside a session it is 120."""
    p = _resolve(p)
    x = to_stereo(x)
    for name, args in ((n, _timed(a, bpm)) for n, a in p.chain):
        if name == "duck":
            x = fx.duck(x, x if key is None else key, **args)
        else:
            x = fx.FX[name](x, **args)
    return x


def build(p):
    """The preset's raw sound source (the caller applies the chain to the finished track).

    synth kinds -> voice(freq_hz, dur_s, vel, seed); drum hits -> hit(vel=1.0, seed=0);
    bass808 -> line(notes, total); impact, riser -> shot(seed=0); fx -> effect(x, key=None).
    """
    p = _resolve(p)
    if p.kind in SYNTH_KINDS:
        return synths.ENGINES[p.kind](p.params)
    if p.kind in drums.HITS:
        return lambda vel=1.0, seed=0, **over: drums.HITS[p.kind](vel=vel, seed=seed, **{**p.params, **over})
    if p.kind == "bass808":
        return lambda notes, total: drums.bass808(notes, total, **p.params)
    if p.kind == "impact":
        return lambda seed=0: drums.impact(seed=seed, **p.params)
    if p.kind == "riser":
        return lambda seed=0: drums.riser(seed=seed, **p.params)
    return lambda x, key=None: apply_chain(p, x, key)


def probe(p):
    """The dry reference render that sound-fix tests measure: one note or one hit, chain applied."""
    p = _resolve(p)
    src = build(p)
    if p.kind in SYNTH_KINDS:
        x = src(float(mtof(33 if p.role == "bass" else 57)), 1.0, 0.9, 0)
    elif p.kind in drums.HITS:
        x = src(1.0, 0)
    elif p.kind == "bass808":
        x = src([(0.0, 1.0, 29, 1.0)], 1.6)
    elif p.kind in ("impact", "riser"):
        x = src(0)
    else:
        return src(probe("keys_sub_pluck"))
    return apply_chain(p, x)
