"""Generate the skill pages that mirror data: one page per genre pack, and the library of approved sounds.

    python scripts/build_skills.py            write the pages
    python scripts/build_skills.py --check    exit 1 if any page is out of date
"""
import sys
from pathlib import Path

from tymbal import genres, presets

TREE = Path(__file__).resolve().parent.parent / "skills" / "tymbal" / "tree"
ROLES = [("bass", "Bass"), ("keys", "Keys and plucks"), ("pad", "Pads"), ("lead", "Leads"), ("cine", "Cinematic"),
         ("kick", "Kicks"), ("snare", "Snares, claps and rims"), ("hat", "Hats"), ("perc", "Percussion"), ("fx", "Effects")]
RULES = [("rhythm", "Rhythm"), ("harmony", "Harmony"), ("melody", "Melody"), ("sound", "Sound"), ("mix", "Mix"), ("avoid", "Avoid")]


def chain(c):
    return ", ".join(f"`{n}`" + (f" ({', '.join(f'{k} {v}' for k, v in a.items())})" if a else "") for n, a in c) or "none"


def sound(preset_id):
    """A preset id for a table, marked when no person has approved it yet."""
    return f"`{preset_id}`" + ("" if presets.get(preset_id).status == "approved" else " (not approved by ear yet)")


EXAMPLES = TREE.parent / "examples"


def _examples(name):
    return sorted(p for p in EXAMPLES.glob(f"{name}*.py") if p.stem == name or p.stem.startswith(name + "_"))


def _first_line(path):
    doc = path.read_text(encoding="utf-8").split('"""')[1].strip().splitlines()
    why = next((l.split(":", 1)[1].strip() for l in doc if l.startswith("Why it works:")), "")
    return doc[0].split(" Run:")[0] + (f" {why[0].upper()}{why[1:]}" if why else "")


def genre_page(name):
    p = genres.get(name)
    lo, typical, hi = p.bpm
    out = [f"# {p.title}", "",
           f"Tempo {lo} to {hi} BPM, usually {typical}. Swing {round(p.swing * 100)} percent"
           + (" (straight)." if p.swing == 0.5 else "."),
           f"Master to {p.master['target_lufs']:g} LUFS" + ("" if p.master.get("glue", True) else ", no bus compressor") + ".",
           "Examples to start from, in `examples/` next to this skill's SKILL.md (use a different key and tempo):",
           *[f"- `{e.name}`: {_first_line(e)}" for e in _examples(name)], ""]
    if p.styles:
        out += ["## Styles", "", f"Open one with `genres.get(\"{name}\", style=...)`. Each changes the tempo, some sounds and adds rules:", ""]
        for st in p.styles:
            q = genres.get(name, style=st)
            extra = [r for k in q.rules for r in q.rules[k] if r not in p.rules.get(k, [])]
            out.append(f"- `{st}` ({q.bpm[1]} BPM): " + " ".join(extra))
        out.append("")
    for key, title in RULES:
        out += [f"## {title}", ""] + [f"- {r}" for r in p.rules[key]] + [""]
    out += ["## The kit", "", "| Drum | Sound | Level (LUFS) | Notes |", "|---|---|---|---|"]
    for drum, k in p.kit.items():
        notes = []
        if k.get("late"):
            notes.append(f"{round(k['late'] * 1000)} ms late")
        if k.get("humanize"):
            notes.append("humanised")
        if k.get("params"):
            notes.append("tuned: " + ", ".join(f"{a} {b}" for a, b in k["params"].items()))
        if k.get("fx"):
            notes.append("with " + chain(k["fx"]))
        out.append(f"| `{drum}` | {sound(k['preset'])} | {k['level']:g} | {'; '.join(notes)} |")
    out += ["", "## Sounds by role", "", "The first sound is the default; the others are alternatives that suit the style.",
            "A sound marked as not approved has only been measured: prefer an approved alternative, or say so when you use it.", "",
            "| Role | Sounds | Level (LUFS) | Played as | Effects |", "|---|---|---|---|---|"]
    for role, r in p.palette.items():
        how = ("mono line" + (f", glide {r['glide']:g} s" if r.get("glide") else "")) if r.get("line") else "chords / poly"
        if r.get("duck"):
            how += f"; ducks {r['duck'][1]:g} dB under `{r['duck'][0]}`"
        out.append(f"| `{role}` | {', '.join(sound(x) for x in r['presets'])} | {r['level']:g} | {how} | {chain(r.get('fx', []))} |")
    out += ["", "## Buses and targets", ""]
    for bus, c in p.buses.items():
        out.append(f"- `{bus}` bus: {chain(c)}")
    if p.master.get("fx"):
        out.append(f"- master: {chain(p.master['fx'])}")
    out.append("- energy targets (percent): " + ", ".join(f"{b} {lo:g} to {hi:g}" for b, (lo, hi) in p.targets["bands"].items()))
    out += ["", "## A typical form", "", " → ".join(f"{s} ({b} bars)" for s, b in p.arrangement), "",
            "## Starting point", "", "```python", "# runs", "from tymbal import genres", "",
            f'pack = genres.get("{name}")', "session = s = pack.session(bars=2, seed=1)"]
    if p.kit:
        first = next(iter(p.kit))
        out.append(f'pack.drums(s, {{"{first}": ["x.......x......."]}}, bars=range(2))')
    else:
        role = next(iter(p.palette))
        out.append(f'pack.part(s, "{role}").at(0, [(0, 8, "C4", 0.7), (8, 8, "E4", 0.6)], repeat=2)')
    out += [
            'for problem in s.render().report["problems"]:      # one drum is not a mix: read what the report asks for',
            "    print(problem)", "```", ""]
    return "\n".join(out)


def library_page():
    approved = presets.find()
    pending = len(presets.find(status="pending"))
    out = ["# The sound library", "",
           f"{len(approved)} sounds that a person has listened to and approved. `python -m tymbal presets --role bass` lists them",
           "from the installed version; this page is the same list at the time of release.", ""]
    if pending:
        out += [f"{pending} more are waiting for a listen (`python -m tymbal presets --status pending`). Use one only if nothing",
                "approved fits, and say it is unheard.", ""]
    for role, title in ROLES:
        rows = sorted((p for p in approved if p.role == role), key=lambda p: p.id)
        if not rows:
            continue
        out += [f"## {title}", "", "| Id | Name | Character | Styles | Macros |", "|---|---|---|---|---|"]
        out += [f"| `{p.id}` | {p.title} | {p.character} | {', '.join(p.genres)} | {', '.join(p.macros)} |" for p in rows]
        out.append("")
    return "\n".join(out)


def pages():
    out = {TREE / "genres" / f"{n}.md": genre_page(n) for n in genres.names()}
    out[TREE / "sound" / "library.md"] = library_page()
    return out


if __name__ == "__main__":
    stale = []
    for path, text in pages().items():
        if "--check" in sys.argv:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(path.name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale))
        sys.exit(1)
    print(f"{len(pages())} pages {'checked' if '--check' in sys.argv else 'written'}")
