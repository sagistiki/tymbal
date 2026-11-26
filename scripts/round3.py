"""Listening round 3, the last before release: before/after pairs, the eight example tracks, and every pending sound."""
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from tymbal import audition, genres, listening, presets

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "round-03"
CASES = ROOT / "docs" / "before-after"
SECTIONS = [
    dict(id="pair", title="לפני ואחרי", target_lufs=-16.0,
         note="אותו משפט, אותו מודל. המתג מחליף בין התוצאה עם Tymbal לתוצאה בלי. כאן שתיהן הושוו בעוצמה כדי שתשפוט את הסאונד ולא את הווליום. סמן טוב אם הזוג ראוי להופיע בעמוד."),
    dict(id="track", title="שמונה רצועות הדוגמה", target_lufs=-16.0,
         note="הרצועות שמופיעות בעמוד הנחיתה וב-README. סמן לא על רצועה שלא צריכה להיות שם."),
    dict(id="bass", title="באסים חדשים", note="אותה שורת באס בכולם."),
    dict(id="keys", title="קלידים ופלאקים חדשים", note="אותו ארפג' ואקורד סיום."),
    dict(id="pad", title="פאדים חדשים", note="אותם שני אקורדים."),
    dict(id="lead", title="לידים חדשים", note="אותה מנגינה."),
    dict(id="kick", title="קיקים חדשים", note="יבש."),
    dict(id="snare", title="סנרים וקלאפים חדשים", note="יבש, חוץ מהסנר עם הגייט שהריוורב הוא הסאונד שלו."),
    dict(id="hat", title="האטים חדשים", note="16 מכות עם אקסנטים."),
    dict(id="perc", title="פרקשן חדש", note="יבש."),
    dict(id="fx", title="אפקטים חדשים", note="המתג מחליף בין עם האפקט לבלי."),
]
PAIRS = [
    ("pair_advert", "פרסומת דרמטית, 30 שניות", "I made a 30-second advert. Make dramatic background music for it.",
     "advert/with/advert_drama.mp3", "advert/without/music.mp3"),
    ("pair_boom_bap", "ביט בום-באפ, 20 שניות", "Make me a hip-hop beat, boom-bap style, about 20 seconds.",
     "boom-bap/with/gm_boom_bap.mp3", "boom-bap/without/beat.mp3"),
    ("pair_lofi", "לו-פיי מתחת לקריינות, 25 שניות", "I have a 25-second product demo video with a voice-over. Make calm lo-fi music to sit under it.",
     "lofi-bed/with/demo_bed.mp3", "lofi-bed/without/lofi.mp3"),
    ("pair_techno", "טכנו אפל לפתיחת סט, 30 שניות", "Make me a dark techno track, about 30 seconds, for the intro of my DJ set.",
     "techno/with/dark_intro.mp3", "techno/without/techno.mp3"),
]
TRACKS = ["cinematic", "boom_bap", "trap", "techno", "house", "lofi", "synthwave", "background"]
TRACK_HE = {"cinematic": "קולנועי", "boom_bap": "בום-באפ", "trap": "טראפ", "techno": "טכנו", "house": "האוס", "lofi": "לו-פיי",
            "synthwave": "סינתווייב", "background": "רקע למצגות ולפודקאסטים"}
ENGINE = {"sub": "חיסורי", "fm": "FM", "wt": "ווייבטייבל", "ks": "מיתר פיזיקלי", "modal": "מודאלי", "fx": "אפקט"}


def read(path):
    """Any audio file as a 48 kHz stereo array."""
    if Path(path).suffix == ".wav":
        x, sr = sf.read(path, always_2d=True)
        assert sr == 48000, (path, sr)
        return x
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", "48000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(float)


def clips():
    out = []
    for cid, title, prompt, with_, without in PAIRS:
        out.append(dict(id=cid, section="pair", title=title, engine="לפני / אחרי", desc=prompt,
                        audio=read(CASES / with_), alt=read(CASES / without), labels=["עם Tymbal", "בלי"]))
    for name in TRACKS:
        pack = genres.get(name)
        unheard = sorted({p for p in pack.sounds() if presets.get(p).status != "approved"})
        desc = f"{name}.py" + (f" · משתמש גם בסאונדים שעוד לא אישרת ({len(unheard)})" if unheard else " · רק סאונדים שאישרת")
        out.append(dict(id=f"track_{name}", section="track", title=TRACK_HE[name], engine="רצועה מלאה", desc=desc,
                        audio=read(ROOT / "out" / "examples" / name / f"{name}.wav")))
    for p in presets.find(status="pending"):
        section = {"clap": "snare", "tom": "perc"}.get(p.role, p.role)
        c = dict(id=p.id, section=section, title=p.title_he or p.title, engine=ENGINE.get(p.kind, "מכונת תופים"),
                 desc=p.character_he or p.character, audio=audition.clip(p), target_lufs=p.audition.get("target", -18.0))
        if p.kind == "fx":
            c.update(alt=audition.dry(p), labels=["עם האפקט", "בלי"])
        out.append(c)
    return out


if __name__ == "__main__":
    c = clips()
    print(listening.build(c, OUT, "חדר האזנה סבב 3 · לפני העלייה", SECTIONS, keep_wav=False), len(c), "clips")
