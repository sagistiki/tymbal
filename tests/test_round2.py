"""Round-2 sound fixes: each case states one of Sagi's round-1 notes as a measured direction.

Passing is necessary, not sufficient: his ear decides in listening round 2.
"""
import operator

import pytest

from tymbal import measure as M
from tymbal import presets

rel = lambda lo, hi: (lambda x: M.band_db(x, lo, hi))
CASES = []      # (v2 id, metric, "ratio" | "delta", op, threshold)

CASES += [
 # "נשמע דק מדי ולא כמו מיתר או גיטרה לגמרי"
 ("keys_ks_nylon_v2", rel(80, 300), "delta", operator.ge, 4.0),
 ("keys_ks_nylon_v2", lambda x: M.decay_time(x, 40), "ratio", operator.ge, 1.2),
 # "חד מדי ולא נעים באוזן כמו נבל באמת"
 ("keys_ks_harp_v2", rel(5000, 20000), "delta", operator.le, -6.0),
 # "נשמע מיתרתי מדי ולא pluck מספיק"
 ("bass_ks_muted_v2", lambda x: M.decay_time(x, 40), "ratio", operator.le, 0.6),
 ("bass_ks_muted_v2", rel(2000, 20000), "delta", operator.le, -6.0),
 # "לא נשמע מספיק כמו פעמון נשמע כמו מכה"
 ("cine_bell_v2", lambda x: M.decay_time(x, 40), "ratio", operator.ge, 1.5),
 ("cine_bell_v2", lambda x: M.onset_share(x, 0.03), "ratio", operator.le, 0.5),
 # "קצת יותר פילטר ופלאק"
 ("cine_taiko_v2", M.centroid, "ratio", operator.le, 0.8),
 ("cine_taiko_v2", lambda x: M.decay_time(x, 40), "ratio", operator.le, 0.8),
]

lr_cents = lambda x: abs(M.cents(M.f0(x[:, 0], 220.0), M.f0(x[:, 1], 220.0)))
CASES += [
 ("keys_sub_pluck_v2", rel(1500, 6000), "delta", operator.ge, 4.0),                    # "עדין וגנרי מדי"
 ("keys_fm_epiano_v2", lambda x: M.release_time(x, 1.0, 40), "ratio", operator.ge, 1.8),  # "יותר שחרור ... ריחוף"
 ("keys_fm_epiano_v2", M.width, "delta", operator.ge, 0.1),
 ("keys_fm_bell_v2", rel(4000, 20000), "delta", operator.le, -3.0),                    # marked "בערך", no note
 ("keys_fm_bell_v2", lambda x: M.release_time(x, 1.0, 40), "ratio", operator.ge, 1.2),
 ("lead_sub_v2", rel(80, 160), "delta", operator.ge, 10.0),                           # "דק מדי וחלש": weight an octave under the note
 ("lead_sub_v2", M.width, "delta", operator.ge, 0.1),
 ("lead_fm_brass_v2", lambda x: M.release_time(x, 1.0, 40), "ratio", operator.ge, 2.0),   # "יותר ריליס"
 ("bass_wt_reese_v2", rel(800, 5000), "delta", operator.ge, 4.0),                      # "עוד קצת דיסטורשן"
 ("fx_chorus_v2", M.width, "delta", operator.ge, 0.1),                                 # "עדין מדי אולי"
]

head = lambda x: x[: int(0.05 * 48000)]
CASES += [
 ("kick_boom_bap_v2", rel(20, 50), "delta", operator.le, -3.0),                 # "נקי מדי ויותר לקלאב"
 ("kick_boom_bap_v2", rel(150, 1000), "delta", operator.ge, 4.0),
 ("kick_boom_bap_v2", lambda x: M.decay_time(x, 40), "ratio", operator.le, 0.8),
 ("kick_soft_acoustic_v2", rel(1000, 20000), "delta", operator.le, -6.0),       # "יותר נקי ופשוט"
 ("snare_boom_bap_v2", lambda x: M.decay_time(x, 40), "ratio", operator.le, 0.7),   # "יותר חד וקצר"
 ("snare_boom_bap_v2", M.centroid, "ratio", operator.ge, 1.2),
 ("snare_trap_v2", M.centroid, "ratio", operator.ge, 1.15),                     # "חד וקצת דיסטורשן"
 ("snare_trap_v2", M.crest_db, "delta", operator.le, -1.5),
 ("snare_rim_v2", rel(100, 600), "delta", operator.le, -5.0),                   # "יותר דק"
 ("hat_closed_v2", rel(10000, 20000), "delta", operator.ge, 1.0),               # "יותר תדרים גבוהים ונקיים"
 ("hat_closed_v2", M.centroid, "ratio", operator.ge, 1.05),
]

# ---- cases above; the harness below runs them all (later tasks insert their rows before this line) ----


@pytest.mark.parametrize("pid,metric,mode,op,thr", CASES, ids=[f"{c[0]}-{i}" for i, c in enumerate(CASES)])
def test_fix_moves_the_way_the_note_asks(pid, metric, mode, op, thr):
    new, old = metric(presets.probe(pid)), metric(presets.probe(presets.get(pid).supersedes))
    value = new / old if mode == "ratio" else new - old
    assert op(value, thr), f"{pid}: {value:.2f}"


def test_glass_pad_is_in_tune_in_both_channels():               # "נשמע קצת מזייף"
    x = presets.probe("pad_fm_glass_v2")
    assert lr_cents(x) <= 4.0 and abs(M.cents(M.f0(x, 220.0), 220.0)) <= 3.0    # round-1 version measures 12.0 and 6.4


def _slopes_around_note_off(pid, dur=0.3):
    """dB/s of the envelope just before and just after a short note is released."""
    import numpy as np
    x = presets.build(pid)(220.0, dur, 0.9, 0)
    e = 20 * np.log10(M.envelope(x) + 1e-9)
    at = lambda t: e[int(t * 48000)]
    return (at(dur - 0.02) - at(dur - 0.14)) / 0.12, (at(dur + 0.14) - at(dur + 0.02)) / 0.12


def test_digital_pluck_keeps_one_decay_through_note_off():      # "המעטפה נשמעת מוזר": the old one changes slope at release (x0.73)
    before, after = _slopes_around_note_off("keys_wt_digital_v2")
    assert 0.85 < after / before < 1.2


def test_techno_kick_distortion_is_only_on_the_reverb():
    new, old = presets.probe("kick_techno_v2"), presets.probe("kick_techno")
    assert M.fingerprint_distance(M.fingerprint(head(new)), M.fingerprint(head(old))) <= 3.0

def test_cowbell_hits_are_not_identical():                      # "נשמע מכני מדי"
    hit = presets.build("perc_cowbell_v2")
    prints = [M.fingerprint(hit(1.0, s)) for s in range(4)]
    assert min(M.fingerprint_distance(prints[0], p) for p in prints[1:]) >= 0.5

def test_909_snare_cites_written_documentation():               # "שירגיש כמו סט 909 באמת"
    p = presets.get("snare_tight_techno_v2")
    assert p.source.startswith("http") and p.supersedes == "snare_tight_techno"


def test_techno_kick_has_a_rumble_tail_under_the_hit():         # "הרבה ריוורב שדחוס עם דיסטורשן"
    assert M.tail_db(presets.probe("kick_techno"), 0.7, 1.2) < -100.0          # the round-1 kick is over by then
    assert -30.0 <= M.tail_db(presets.probe("kick_techno_v2"), 0.7, 1.2) <= -10.0
