"""Listening round 2: every round-2 preset next to the version it replaces, with Sagi's round-1 note."""
from pathlib import Path

from tymbal import audition, listening, presets

OUT = Path(__file__).resolve().parent.parent / "out" / "round-02"
SECTIONS = [
    dict(id="bass", title="באסים", note="אותה שורת באס בשתי הגרסאות."),
    dict(id="keys", title="קלידים ופלאקים", note="אותו ארפג' ואקורד סיום."),
    dict(id="pad", title="פאדים", note="אותם שני אקורדים."),
    dict(id="lead", title="לידים", note="אותה מנגינה."),
    dict(id="cine", title="קולנועי", note="עם האולם שלהם."),
    dict(id="kick", title="קיקים", note="בלי אפקטים, חוץ מהראמבל של קיק הטכנו שהוא חלק מהסאונד."),
    dict(id="snare", title="סנרים", note="יבש."),
    dict(id="hat", title="האטים", note="16 מכות עם אקסנטים."),
    dict(id="perc", title="פרקשן", note="יבש."),
    dict(id="fx", title="אפקטים", note="כאן המתג מחליף בין שתי גרסאות של האפקט, לא בין רטוב ליבש."),
]
CHANGED = {   # what changed, in Hebrew, shown under the title
    "bass_wt_reese_v2": "נוספה סטורציית מנורה של 12dB אחרי הסינט.",
    "bass_ks_muted_v2": "דעיכה קצרה פי שניים, סאב סינוס מתחת למיתר, ופחות גבוהים.",
    "keys_sub_pluck_v2": "שלושה קולות, יותר רזוננס ודרייב, והדגשה סביב 2.6k.",
    "keys_fm_epiano_v2": "שחרור של 0.9 שניות, יותר נשיכה בתווים חזקים, ותנועת סטריאו איטית.",
    "keys_fm_bell_v2": "לא הייתה הערה, אז זה ניחוש שלי: פחות חדות מתכתית וזנב ארוך יותר.",
    "keys_wt_digital_v2": "קול אחד במקום שניים. שני הקולות המכוונים מעט אחרת התנגשו בתוך כל תו וזה מה שעיוות את המעטפת.",
    "keys_ks_nylon_v2": "פריטה מעוגלת במקום פרץ רעש, שני מיתרים במרחק 4 סנט, ותהודת גוף חזקה יותר.",
    "keys_ks_harp_v2": "פריטה קרוב לאמצע המיתר, פחות גבוהים מעל 5k.",
    "pad_fm_glass_v2": "שני הערוצים היו רחוקים 12 סנט זה מזה. עכשיו 3 סנט, והכיוון נשמר גם בתווים נמוכים.",
    "lead_sub_v2": "שלושה קולות, סאב ריבועי באוקטבה מתחת, ויותר דרייב.",
    "lead_fm_brass_v2": "שחרור של 0.45 שניות במקום 0.14.",
    "cine_taiko_v2": "פחות עור ויותר גוף, דעיכה קצרה יותר, פילטר ב-2.4k.",
    "cine_bell_v2": "יחסי פעמון כנסייה עם טרצה מינורית, כל צליל פועם לאט, והצליל מתנפח במקום להכות.",
    "kick_boom_bap_v2": "קצר יותר, פחות סאב, יותר נוק באמצע, דרך טייפ ו-12 ביט.",
    "kick_techno_v2": "הקיק עצמו לא השתנה. מתחתיו הריוורב שלו: דחוס, מעוות ומסונן ב-170 הרץ. הדיסטורשן רק על הריוורב.",
    "kick_soft_acoustic_v2": "כמעט בלי קליק, פחות דרייב.",
    "snare_boom_bap_v2": "קצר ב-40%, הרעש עבר מ-2.6k ל-3.8k.",
    "snare_trap_v2": "רעש בהיר יותר, ודיסטורשן נוסף.",
    "snare_tight_techno_v2": "לפי מבנה ה-909: שני צלילי גוף עם דעיכות נפרדות, ורעש שמתפצל לפס מלא קצר ולפס גבוה ארוך. המספרים שלי.",
    "snare_rim_v2": "נחתך כל מה שמתחת ל-700 הרץ.",
    "hat_closed_v2": "הפילטרים עלו ל-11k ול-8.8k, ופחות רעש מעורבב.",
    "perc_cowbell_v2": "כל מכה שונה מעט בכיוון ובדעיכה.",
    "fx_chorus_v2": "עומק 5 מ\"ש במקום 3, ו-75% רטוב.",
}
ENGINE = {"sub": "חיסורי", "fm": "FM", "wt": "ווייבטייבל", "ks": "מיתר פיזיקלי", "modal": "מודאלי", "fx": "אפקט"}


def clips():
    out = []
    for p in presets.find(status=None):
        if not p.supersedes:
            continue
        old = presets.get(p.supersedes)
        out.append(dict(id=p.id, section=p.role, title=p.title_he, engine=ENGINE.get(p.kind, "מכונת תופים"),
                        desc=CHANGED[p.id], audio=audition.clip(p), alt=audition.clip(old),
                        labels=["גרסה 2", "גרסה 1"], prev_note=old.note,
                        target_lufs=p.audition.get("target", -18.0)))
    return out


if __name__ == "__main__":
    c = clips()
    print(listening.build(c, OUT, "חדר האזנה סבב 2", SECTIONS, keep_wav=True), len(c), "clips")
