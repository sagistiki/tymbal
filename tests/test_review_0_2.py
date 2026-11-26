"""Findings of the review of 0.2 stage A part 1, each pinned by a test."""
import numpy as np
import pytest

from tymbal import compose as C
from tymbal import fx, synths
from tymbal import measure as M
from tymbal.clip import Clip
from tymbal.core import SR, secs
from tymbal.presets import VOCABULARY, store
from tymbal.session import Session


def supersaw_at(bpm, cache):
    s = Session(bpm=bpm, seconds=4.0, cache_dir=cache)
    s.track("lead", "supersaw", level=-18).notes([(0.0, 0.5, "C4", 1.0)])
    return s


def test_a_note_value_echo_follows_the_tempo_through_the_cache(tmp_path):
    fast = supersaw_at(120, tmp_path).render().stems["lead"]
    slow_session = supersaw_at(80, tmp_path)
    slow = slow_session.render().stems["lead"]
    assert slow_session.rendered == ["lead"] and not np.allclose(fast, slow)


def test_an_array_clip_with_a_note_value_is_keyed_by_tempo():
    c = Clip.from_array(np.ones((SR, 2)) * 0.1).stutter("1/8", 3)
    assert c.key(Session(bpm=120)) != c.key(Session(bpm=90))


def test_a_bounced_track_still_keys_a_duck():
    s = Session(bpm=120)
    s.section("a", 1)
    s.track("kick", "kick_house", level=-15).hits(C.steps("x...x...x...x..."), bars=[0])
    s.track("bass", "bass_sub_moog", level=-18, duck=("kick", 6)).at(0, [(0, 16, "F1", 1.0)])
    s.track("chop", s.bounce("kick").slice(4), level=-15).chops(0, [(0, 0), (8, 0)])
    r = s.render()
    assert set(r.stems) == {"bass", "chop"} and np.isfinite(r.mix).all()


def test_ott_has_no_step_at_its_quiet_floor():
    t = np.arange(secs(2.0)) / SR
    fade = np.sin(2 * np.pi * 300 * t) * 10 ** ((-60 - 30 * t / 2.0) / 20)     # -60 to -90 dBFS
    y = fx.ott(np.stack([fade, fade], axis=1), amount=1.0)
    g = 20 * np.log10(np.abs(M.envelope(y)) + 1e-12) - 20 * np.log10(np.abs(M.envelope(np.stack([fade, fade], 1))) + 1e-12)
    steps = np.abs(np.diff(g[secs(0.05):secs(1.95):secs(0.01)]))
    assert steps.max() < 1.5                       # no sudden jump in gain as the tail crosses the floor


def test_ott_amount_is_held_to_its_range():
    x = np.stack([np.full(SR, 1e-3)] * 2, axis=1)              # -60 dBFS: where the upward part works
    assert np.abs(fx.ott(x, amount=5.0)).max() <= np.abs(fx.ott(x, amount=1.0)).max() + 1e-12


def test_a_little_oscillator_fold_does_not_drop_the_level():
    base = dict(osc1="saw", cutoff=12000.0, env_amt=0.0, as_=1.0)
    plain = synths.sub_note(base)(220.0, 0.5, 0.9, 0)
    for amount in (0.2, 0.5, 1.0, 3.0):
        folded = synths.sub_note({**base, "fold": amount})(220.0, 0.5, 0.9, 0)
        assert abs(M.lufs(folded) - M.lufs(plain)) < 2.0, amount


def test_no_macro_is_mostly_another_one_backwards():
    fams = [p for p in store.find(status=None) if p.macros]
    for f in fams:
        for a in f.macros:
            for b in f.macros:
                if a >= b:
                    continue
                shared = set(f.macros[a]) & set(f.macros[b])
                against = [t for t in shared
                           if (f.macros[a][t][1] - f.macros[a][t][0]) * (f.macros[b][t][1] - f.macros[b][t][0]) < 0]
                assert len(against) * 2 <= max(len(f.macros[a]), len(f.macros[b])), \
                    f"{f.id}: '{a}' and '{b}' pull {against} in opposite directions"
