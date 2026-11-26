"""Listening round 6: the 24 examples of the eight new genres, rendered fresh, one section per genre."""
import runpy
from pathlib import Path

from tymbal import genres, listening

ROOT = Path(__file__).resolve().parent.parent
EX = ROOT / "skills" / "tymbal" / "examples"
OUT = ROOT / "out" / "round-06"
NEW = ["hard_techno", "dnb", "dubstep", "phonk", "solo_piano", "folk", "ambient", "jazz_bossa"]
HE = {"hard_techno": "הארד טכנו", "dnb": "דראם אנד בייס", "dubstep": "דאבסטפ", "phonk": "פונק", "solo_piano": "פסנתר סולו",
      "folk": "פולק אקוסטי", "ambient": "אמביינט", "jazz_bossa": "ג'אז ובוסה"}


def examples(genre):
    return sorted(p for p in EX.glob(f"{genre}*.py") if p.stem == genre or p.stem.startswith(genre + "_"))


def header(path, field):
    doc = path.read_text(encoding="utf-8").split('"""')[1]
    return next((l.split(":", 1)[1].strip() for l in doc.splitlines() if l.startswith(field + ":")), "")


def clips():
    out = []
    for genre in NEW:
        for path in examples(genre):
            result = runpy.run_path(str(path))["session"].render(ROOT / "out" / "examples" / path.stem)
            style = path.stem[len(genre) + 1:] or (genres.get(genre).styles[0] if genres.get(genre).styles else "")
            out.append(dict(id=path.stem, section=genre, title=f"{HE[genre]} · {style.replace('_', ' ')}" if style else HE[genre],
                            engine=f"{header(path, 'Key')} · {header(path, 'Tempo')} BPM",
                            desc=header(path, "Why it works"), audio=result.mix, target_lufs=-16.0))
    return out


SECTIONS = [dict(id=g, title=HE[g], target_lufs=-16.0,
                 note="שלוש דוגמאות שונות: סולם, טמפו ומבנה. סמן לא על דוגמה שלא צריכה להיות בסקיל." if g == "hard_techno" else "")
            for g in NEW]

if __name__ == "__main__":
    c = clips()
    print(listening.build(c, OUT, "חדר האזנה סבב 6 · ז׳אנרים חדשים", SECTIONS), len(c), "clips")
