"""Listening rounds for sound families: every point of every pending family of a round (the centre, then each
macro low and high). python scripts/round4.py [round]   (default 4)"""
from pathlib import Path

from tymbal import audition, listening
from tymbal.presets import VOCABULARY, macro_points, store

import sys

ROUND = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 4
OUT = Path(__file__).resolve().parent.parent / "out" / f"round-{ROUND:02d}"
SECTIONS = [
    dict(id="kick", title="קיקים", note="כל משפחה: קודם המרכז, ואז כל כפתור בנמוך ובגבוה. סמן לא על קצה שלא עובד, והוא יקבל טווח צר יותר."),
    dict(id="snare", title="סנרים"), dict(id="hat", title="האטים"), dict(id="perc", title="פרקשן"),
    dict(id="bass", title="באסים", note="אותה שורת באס בכל הנקודות."),
    dict(id="lead", title="לידים"), dict(id="keys", title="סטאבים"), dict(id="pad", title="פאדים"),
    dict(id="cine", title="טקסטורות ורייזרים"),
]
if ROUND == 5:
    SECTIONS = [
        dict(id="keys", title="פסנתר וגיטרות", note="כל כלי: קודם המרכז, ואז כל כפתור בנמוך ובגבוה. אותה פריטה ואותו אקורד בכולם."),
        dict(id="bass", title="קונטרבס"), dict(id="pad", title="סקשן כלי קשת"),
        dict(id="lead", title="צ'לו, חליל וקלרינט", note="אותה מנגינה בכולם."),
        dict(id="snare", title="מברשות"), dict(id="perc", title="כלי הקשה ידניים"),
    ]
ENGINE = {"acoustic": "אקוסטי", "sub": "חיסורי", "fm": "FM", "wt": "ווייבטייבל", "ks": "מיתר פיזיקלי", "modal": "מודאלי", "fmdrum": "תוף FM"}


def families():
    return [p for p in store.find(status=None) if p.macros and p.status == "pending" and p.round == ROUND]


def points(fams=None):
    """One entry per listening point: id, family, section, Hebrew title and the macro values."""
    out = []
    for f in fams if fams is not None else families():
        for name, values in macro_points(f):
            if name == "centre":
                title = f"{f.title_he} · מרכז"
            else:
                macro, end = name.split("=")
                title = f"{f.title_he} · {VOCABULARY[macro][0]} {'נמוך' if end == '0' else 'גבוה'}"
            out.append(dict(id=f"{f.id}__{name.replace('=', '_')}", family=f, section=f.role, title=title,
                            macros=values))
    return out


def clips():
    out = []
    for pt in points():
        f = pt["family"]
        out.append(dict(id=pt["id"], section=pt["section"], title=pt["title"], engine=ENGINE.get(f.kind, "מכונת תופים"),
                        desc=f.character_he or f.character, audio=audition.clip(f, macros=pt["macros"]),
                        target_lufs=f.audition.get("target", -18.0)))
    return out


if __name__ == "__main__":
    c = clips()
    title = {4: "חדר האזנה סבב 4 · משפחות אגרסיביות", 5: "חדר האזנה סבב 5 · כלים אקוסטיים"}.get(ROUND, f"חדר האזנה סבב {ROUND}")
    print(listening.build(c, OUT, title, SECTIONS), len(c), "clips")
