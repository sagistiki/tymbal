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


def genre_page(name):
    p = genres.get(name)
    lo, typical, hi = p.bpm
    out = [f"# {p.title}", "",
           f"Tempo {lo} to {hi} BPM, usually {typical}. Swing {round(p.swing * 100)} percent"
           + (" (straight)." if p.swing == 0.5 else "."),
           f"Master to {p.master['target_lufs']:g} LUFS" + ("" if p.master.get("glue", True) else ", no bus compressor") + ".",
           f"A full example to start from: `examples/{name}.py`, in the folder that holds this skill's SKILL.md.", ""]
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
    first = next(iter(p.kit))
    out += [f'pack.drums(s, {{"{first}": ["x.......x......."]}}, bars=range(2))',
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
        out += [f"## {title}", "", "| Id | Name | Character | Styles |", "|---|---|---|---|"]
        out += [f"| `{p.id}` | {p.title} | {p.character} | {', '.join(p.genres)} |" for p in rows]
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
