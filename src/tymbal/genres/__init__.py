"""Genre packs. A pack knows a style's kit, groove, palette of sounds, mix targets and writing rules.

    pack = genres.get("boom_bap")
    s = pack.session(bars=8)
    pack.drums(s, {"kick": ["x......x..x....."], "snare": ["....x.......x..."]}, bars=range(8))
    pack.part(s, "bass").at(0, [(0, 3, "F1", 1.0)], repeat=8)
"""
import json
from dataclasses import dataclass
from pathlib import Path

from ..compose import humanize, steps
from ..presets import get as get_preset
from ..session import Session

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Pack:
    name: str
    title: str
    bpm: tuple            # (low, typical, high)
    swing: float
    kit: dict             # drum name -> {preset, level, late, humanize, fx}
    palette: dict         # role -> {presets, level, fx, line, glide, duck}
    buses: dict           # bus name -> effect chain
    master: dict          # target_lufs, glue, fx
    targets: dict         # bands: {band: [low %, high %]}
    arrangement: tuple    # (section, bars) pairs: a typical form
    rules: dict           # rhythm, harmony, melody, sound, mix, avoid -> lists of sentences
    style: str | None = None   # the sub-style this pack was opened with
    styles: tuple = ()         # the sub-styles it offers

    def session(self, bars=None, bpm=None, seconds=None, seed=0, name=None, loop=False, cache_dir=None, **settings):
        """A Session at the pack's tempo, swing, buses, master and mix targets. bars adds one section.
        Any other Session setting can be given and wins over the pack's: target_lufs=-18, end_fade=1.0, swing=0.5."""
        opts = dict(bpm=bpm or self.bpm[1], swing=self.swing, seed=seed, name=name or self.name, loop=loop,
                    seconds=seconds, cache_dir=cache_dir, targets=self.targets,
                    target_lufs=self.master["target_lufs"], glue=self.master.get("glue", True))
        opts.update(settings)
        s = Session(**opts)
        for bus, chain in self.buses.items():
            s.bus(bus, fx=[tuple(c) for c in chain])
        s.master(fx=[tuple(c) for c in self.master.get("fx", [])])
        if bars:
            s.section("main", bars)
        return s

    def drums(self, s, patterns, bars, levels=None, presets=None, macros=None):
        """Place kit drums. patterns: drum name -> list of one-bar strings ('x..x'), cycled over `bars`.
        Each drum lands on its own track at the pack's level, lateness and human variation.
        levels changes a drum's loudness for this piece: {"kick": -15.0}; presets swaps its sound:
        {"kick": "kick_soft_acoustic_v2"} (the pack's tuning for the usual sound is then dropped); macros sets a
        family's macros per drum: {"kick": {"dirt": 0.8}}."""
        bars, levels, presets, macros = list(bars), dict(levels or {}), dict(presets or {}), dict(macros or {})
        for drum in [*levels, *presets, *macros]:
            if drum not in self.kit:
                raise KeyError(f"'{drum}' is not in the {self.name} kit; it has: {', '.join(self.kit)}")
        for drum, bar_patterns in patterns.items():
            if drum not in self.kit:
                raise KeyError(f"'{drum}' is not in the {self.name} kit; it has: {', '.join(self.kit)}")
            k = self.kit[drum]
            if isinstance(bar_patterns, str):
                bar_patterns = [bar_patterns]
            m = macros.get(drum, None if drum in presets else k.get("macros"))   # the kit's family settings by default
            tr = s.tracks.get(drum) or s.track(drum, presets.get(drum, k["preset"]), level=levels.get(drum, k["level"]),
                                               bus="drums", fx=[tuple(c) for c in k.get("fx", [])],
                                               params=None if drum in presets else k.get("params"),
                                               macros=m)
            if drum in levels:
                tr.level = float(levels[drum])
            for i, bar in enumerate(bars):
                hits = steps(bar_patterns[i % len(bar_patterns)], vel=k.get("vel", 0.9))
                if k.get("humanize"):
                    hits = humanize(hits, k["humanize"][0], k["humanize"][1], seed=s.seed * 1000 + bar * 17 + len(drum))
                tr.hits(hits, bars=[bar], late=k.get("late", 0.0))
        return s

    def part(self, s, role, name=None, preset=None, extra_fx=(), **over):
        """A track for a role (bass, keys, pad, lead...) with the pack's sound, level and effects.
        extra_fx adds effects after the pack's chain; fx= replaces the chain."""
        if role not in self.palette:
            raise KeyError(f"'{role}' is not in the {self.name} palette; it has: {', '.join(self.palette)}")
        r = self.palette[role]
        opts = dict(level=r["level"], fx=[tuple(c) for c in r.get("fx", [])], line=r.get("line", False),
                    glide=r.get("glide", 0.0), duck=tuple(r["duck"]) if r.get("duck") else None)
        opts.update(over)
        opts["fx"] = list(opts["fx"]) + [tuple(c) for c in extra_fx]
        sound = preset or r["presets"][0]
        if "macros" not in over and sound == r["presets"][0] and r.get("macros"):
            opts["macros"] = dict(r["macros"])                  # the role's family settings by default
        if isinstance(sound, str) and "line" not in over and get_preset(sound).kind not in ("sub", "fm", "wt"):
            opts["line"], opts["glide"] = False, 0.0           # a plucked or struck sound cannot glide: play it note by note
        return s.track(name or role, sound, **opts)


    def sounds(self):
        """Every preset id the pack uses: its kit and each role's choices."""
        return [k["preset"] for k in self.kit.values()] + [p for r in self.palette.values() for p in r["presets"]]


def names():
    return sorted(f.stem for f in DATA.glob("*.json"))


def _apply_style(d, name, style):
    styles = d.get("styles", {})
    if style not in styles:
        raise KeyError(f"the {name} pack has no style '{style}'; its styles: {', '.join(styles) or 'none'}")
    st = styles[style]
    for key in ("bpm", "swing", "targets", "master"):
        if key in st:
            d[key] = st[key]
    for key in ("kit", "palette"):
        for part, entry in st.get(key, {}).items():
            d[key][part] = {**d[key].get(part, {}), **entry}
    for key, lines in st.get("rules", {}).items():
        d["rules"][key] = list(d["rules"].get(key, [])) + list(lines)
    if "title" in st:
        d["title"] = f"{d['title']}: {st['title']}"
    return d


def get(name, style=None):
    """A genre pack, optionally in one of its sub-styles: genres.get("techno", style="acid")."""
    f = DATA / f"{name}.json"
    if not f.exists():
        raise KeyError(f"no genre pack named '{name}'; known: {', '.join(names())}")
    d = json.loads(f.read_text(encoding="utf-8"))
    if style is not None:
        d = _apply_style(d, name, style)
    for drum, k in d["kit"].items():
        get_preset(k["preset"])                                 # a missing sound fails here, by name
    for role, r in d["palette"].items():
        for pid in r["presets"]:
            get_preset(pid)
    return Pack(name=name, title=d["title"], bpm=tuple(d["bpm"]), swing=d["swing"], kit=d["kit"], palette=d["palette"],
                buses=d.get("buses", {}), master=d["master"], targets=d["targets"],
                arrangement=tuple((a, b) for a, b in d["arrangement"]), rules=d["rules"], style=style,
                styles=tuple(d.get("styles", {})))
