"""Sound families: a preset with macros.

A macro moves several parameters and effect arguments together, between two ends. 0.5 is the preset as
written; each macro adds its own offset from there (or multiplies, for targets marked "log"), so macros
combine. Every macro name comes from a fixed vocabulary tied to a measurement, so a test can prove that
"bright" makes a sound brighter by a set amount, whatever family it belongs to.
"""
import copy
import dataclasses
import inspect

import numpy as np

from .. import drums, fx, synths
from .. import measure as M

def length(x, drop_db=40.0):
    """Seconds from the attack (the first moment within 3 dB of the loudest) until the sound has fallen
    drop_db under its loudest for good. Unlike M.decay_time, a flat, clipped sustain counts in full."""
    e = M.envelope(x)
    top = e.max()
    if top <= 0:
        return 0.0
    start = int(np.argmax(e >= top * 10 ** (-3.0 / 20.0)))
    above = np.nonzero(e[start:] > top * 10 ** (-drop_db / 20.0))[0]
    return float(above[-1] / M.SR) if len(above) else 0.0


VOCABULARY = {    # name: (Hebrew name, measurement, "ratio" or "delta", the least change from 0 to 1)
    "bright": ("בהירות", M.centroid, "ratio", 1.3),
    "dirt": ("לכלוך", lambda x: M.band_db(x, 2000, 8000) - M.band_db(x, 20, 500), "delta", 4.0),
    "width": ("רוחב", M.width, "delta", 0.15),
    "motion": ("תנועה", M.motion, "ratio", 1.5),
    "length": ("אורך", length, "ratio", 1.5),
    "punch": ("מכה", M.onset_share, "ratio", 1.3),
    "depth": ("עומק", lambda x: M.band_db(x, 20, 100) - M.band_db(x, 100, 2000), "delta", 4.0),
    "pitch": ("גובה", M.f0, "ratio", 1.2),
}

_HZ = {"cutoff", "f0", "freq", "fc", "bp", "hp", "hpf", "slap_lp", "lowpass", "highpass", "f_end", "tone"}
_UNIT = {"mix", "spread", "amount", "res", "soft", "damp", "vel_env", "vel_amp", "keytrack", "pw"}
_SIGNED = {"body.2",                                       # a body resonance's gain in dB
           "semis", "osc2_semi", "cents", "osc2_cents", "gain_db", "bias", "fold_bias", "offset", "shift", "feedback"}
_TIMES = {"attack", "release", "decay", "hold", "len", "length", "time", "drop_time", "noise_decay", "sync_decay",
          "glide", "aa", "ad", "ar", "fa", "fd", "fr", "pa", "pd", "pr", "d", "r", "a"}
_ENGINE_DEFAULTS = {"sub": synths.SUB_DEFAULT, "wt": synths.WT_DEFAULT, "ks": synths.KS_DEFAULT,
                    "modal": synths.MODAL_DEFAULT, "acoustic": synths.ACOUSTIC_DEFAULT}


def _clamp(name, v):
    if name in _HZ or name.endswith("_hz"):
        return float(np.clip(v, 20.0, 20000.0))
    if name == "res":
        return float(np.clip(v, 0.0, 0.94))
    if name in _UNIT:
        return float(np.clip(v, 0.0, 1.0))
    if name in ("level",) or name.endswith("_lv"):
        return float(np.clip(v, 0.0, 4.0))
    if name in _SIGNED:
        return float(v)
    if name == "ratio" or name.endswith("_ratio"):
        return float(max(v, 1.0))                     # a compressor ratio under 1 divides by zero or expands
    if name in _TIMES or name.endswith(("_tau", "tau", "_decay")):
        return float(max(v, 1e-4))                    # a time of 0 is a division by zero in every envelope
    return float(max(v, 0.0))


def _default(kind, name):
    """The value an engine or a drum voice uses for a parameter the preset does not set."""
    if kind in _ENGINE_DEFAULTS and name in _ENGINE_DEFAULTS[kind]:
        return _ENGINE_DEFAULTS[kind][name]
    fn = getattr(drums, kind, None)
    if callable(fn):
        par = inspect.signature(fn).parameters.get(name)
        if par is not None and par.default is not inspect.Parameter.empty:
            return par.default
    return None


def _locate(p, path):
    """(container, key, current value, parameter name) for a target path; container is None if unknown."""
    parts = path.split(".")
    if parts[0] == "chain" and len(parts) == 3 and parts[1].isdigit():
        i, arg = int(parts[1]), parts[2]
        if i >= len(p["chain"]):
            return None, arg, None, arg
        name, args = p["chain"][i]
        if arg in args:
            return args, arg, args[arg], arg
        par = inspect.signature(fx.FX[name]).parameters.get(arg)
        if par is None or par.default is inspect.Parameter.empty:
            return None, arg, None, arg
        return args, arg, par.default, arg
    if len(parts) > 1:                   # into a list or object parameter: "ops.1.level", "modes.0.2"
        node = p["params"]
        try:
            for part in parts[:-1]:
                node = node[int(part)] if isinstance(node, list) else node[part]
            key = int(parts[-1]) if isinstance(node, list) else parts[-1]
            name = f"{parts[0]}.{parts[-1]}" if isinstance(node, list) else str(key)    # "body.2": a list column
            return node, key, node[key], name
        except (KeyError, IndexError, ValueError, TypeError):
            return None, parts[-1], None, parts[-1]
    if len(parts) == 1:
        params = p["params"]
        value = params[path] if path in params else _default(p["kind"], path)
        return (params if value is not None else None), path, value, path
    return None, path, None, path


def check(d, bad):
    """Validate the macros of a preset dict (a file's content). Raises bad(message)."""
    macros = d.get("macros") or {}
    if not macros:
        return
    unknown = sorted(set(macros) - set(VOCABULARY))
    if unknown:
        raise bad(f"unknown macro '{unknown[0]}'; a macro is one of: {', '.join(VOCABULARY)}")
    if not 3 <= len(macros) <= 4:
        raise bad(f"a family has 3 or 4 macros, not {len(macros)}")
    probe = {"kind": d["kind"], "params": copy.deepcopy(d["params"]), "chain": [list(c) for c in d["chain"]]}
    for name, targets in macros.items():
        if not isinstance(targets, dict) or not targets:
            raise bad(f"macro '{name}' needs at least one target")
        for path, rng in targets.items():
            box, _, value, _ = _locate(probe, path)
            if box is None or not isinstance(value, (int, float)) or isinstance(value, bool):
                raise bad(f"macro '{name}': '{path}' is not a number this sound has")
            if not (isinstance(rng, list) and len(rng) in (2, 3) and all(isinstance(v, (int, float)) for v in rng[:2])):
                raise bad(f"macro '{name}': '{path}' needs [low, high] or [low, high, \"log\"]")
            if len(rng) == 3 and (rng[2] != "log" or min(rng[0], rng[1]) <= 0):
                raise bad(f"macro '{name}': a \"log\" target needs two ends above 0 (got {rng})")


def with_macros(p, values):
    """The preset with its macros set: {"dirt": 0.8, "bright": 0.2}. Unset macros stay at 0.5 (as written)."""
    values = dict(values or {})
    if not values:
        return p
    if not p.macros:
        raise ValueError(f"'{p.id}' has no macros; only a family has (it lists them under 'macros')")
    for name, v in values.items():
        if name not in p.macros:
            raise ValueError(f"'{p.id}' has no macro '{name}'; it has: {', '.join(p.macros)}")
        if not 0.0 <= float(v) <= 1.0:
            raise ValueError(f"macro '{name}' of '{p.id}' goes from 0 to 1, not {v}")
    if all(float(v) == 0.5 for v in values.values()):
        return p
    d = {"kind": p.kind, "params": copy.deepcopy(p.params), "chain": [[n, dict(a)] for n, a in p.chain]}
    moves = {}
    for name, v in values.items():
        m = float(v)
        for path, rng in p.macros[name].items():
            lo, hi = float(rng[0]), float(rng[1])
            if len(rng) == 3:
                moves.setdefault(path, [0.0, 1.0])[1] *= (lo * (hi / lo) ** m) / (lo * (hi / lo) ** 0.5)
            else:
                moves.setdefault(path, [0.0, 1.0])[0] += (lo + (hi - lo) * m) - (lo + (hi - lo) * 0.5)
    for path, (add, mul) in moves.items():
        box, key, value, pname = _locate(d, path)
        new = _clamp(pname, value * mul + add)
        box[key] = int(round(new)) if isinstance(value, int) and not isinstance(value, bool) else new
    return dataclasses.replace(p, params=d["params"], chain=tuple((n, a) for n, a in d["chain"]))


def macro_points(p):
    """The points a person listens to before a family is approved: the centre, then each macro low and high."""
    pts = [("centre", {})]
    for name in p.macros:
        pts += [(f"{name}=0", {name: 0.0}), (f"{name}=1", {name: 1.0})]
    return pts
