"""Sound families: a preset with macros. Every macro moves the sound the way its name says, by a measured amount."""
import numpy as np
import pytest

from tymbal import audition, genres
from tymbal import measure as M
from tymbal.presets import VOCABULARY, macro_points, store, with_macros
from tymbal.session import Session
from pathlib import Path

DATA = Path(__file__).parent / "data" / "presets"
FIXTURE = store.load_file(DATA / "sub" / "fam_test.json")
FAMILIES = [FIXTURE] + [p for p in store.find(status=None) if p.macros]
CASES = [(f, m) for f in FAMILIES for m in f.macros]


@pytest.fixture
def library_with_fixture(monkeypatch):
    monkeypatch.setenv("TYMBAL_PRESETS", str(DATA))
    store.reload()
    yield
    monkeypatch.delenv("TYMBAL_PRESETS")
    store.reload()


def change(name, lo, hi):
    _, measure, kind, _ = VOCABULARY[name]
    a, b = measure(lo), measure(hi)
    return (b + 1e-9) / (a + 1e-9) if kind == "ratio" else b - a


@pytest.mark.parametrize("fam", FAMILIES, ids=lambda p: p.id)
def test_centre_is_the_preset_as_written(fam):
    assert with_macros(fam, {}) == fam and with_macros(fam, {m: 0.5 for m in fam.macros}) == fam


@pytest.mark.parametrize("fam,macro", CASES, ids=lambda v: v if isinstance(v, str) else v.id)
def test_each_macro_moves_the_sound_the_way_its_name_says(fam, macro):
    lo = store.probe(with_macros(fam, {macro: 0.0}))        # one dry hit or note: a pattern would blur length and punch
    hi = store.probe(with_macros(fam, {macro: 1.0}))
    got, need = change(macro, lo, hi), VOCABULARY[macro][3]
    assert got >= need, f"{fam.id}: {macro} moved {got:.2f}, needs {need}"


@pytest.mark.parametrize("fam", FAMILIES, ids=lambda p: p.id)
def test_every_macro_corner_renders_finite(fam):
    for v in (0.0, 1.0):
        x = audition.clip(fam, macros={m: v for m in fam.macros})
        assert np.isfinite(x).all() and M.true_peak_db(x) < 6


@pytest.mark.parametrize("fam", FAMILIES, ids=lambda p: p.id)
def test_a_family_has_three_or_four_known_macros(fam):
    assert 3 <= len(fam.macros) <= 4 and set(fam.macros) <= set(VOCABULARY)


def test_the_vocabulary_is_fixed_and_named_in_hebrew():
    assert set(VOCABULARY) == {"bright", "dirt", "width", "motion", "length", "punch", "depth", "pitch"}
    assert all(VOCABULARY[k][0] for k in VOCABULARY)


def test_points_are_the_centre_then_each_macro_low_and_high():
    pts = macro_points(FIXTURE)
    assert pts[0] == ("centre", {}) and len(pts) == 1 + 2 * len(FIXTURE.macros)
    assert ("dirt=1", {"dirt": 1.0}) in pts


def test_macros_add_up_and_stay_in_range():
    lo = with_macros(FIXTURE, {"bright": 0.0})
    assert lo.params["cutoff"] == pytest.approx(1500.0 * 400.0 / np.sqrt(400.0 * 6000.0))
    hi = with_macros(FIXTURE, {"dirt": 1.0})
    assert hi.params["drive"] == pytest.approx(0.7) and hi.chain[0][1]["high_db"] == pytest.approx(24.0)
    assert hi.chain[0][1]["low_db"] == 0.0
    wide = with_macros(FIXTURE, {"width": 1.0})
    assert wide.params["spread"] == pytest.approx(1.0)                     # 0.5 + 0.5, held at its top
    assert FIXTURE.params["spread"] == 0.5 and FIXTURE.chain[0][1]["high_db"] == 6.0      # the original is untouched
    assert with_macros(FIXTURE, {"width": 0.0}).params["detune"] == pytest.approx(12.0 - 11.5)
    loud = with_macros(FIXTURE, {"dirt": 1.0, "width": 1.0, "bright": 1.0})
    assert loud.params["cutoff"] <= 20000 and loud.params["spread"] <= 1.0


def test_wrong_macro_use_is_refused_in_words():
    with pytest.raises(ValueError, match=r"fam_test.*bright.*dirt.*width"):
        with_macros(FIXTURE, {"brite": 0.3})
    with pytest.raises(ValueError, match="0 to 1"):
        with_macros(FIXTURE, {"bright": 1.4})


def bad_family(**macros):
    d = {"id": "bad", "kind": "sub", "role": "keys", "title": "bad", "status": "pending", "params": {"cutoff": 900.0},
         "chain": [], "macros": macros}
    return store.from_dict(d)


def test_a_broken_family_is_refused_at_load():
    with pytest.raises(ValueError, match="loudness"):
        bad_family(loudness={"cutoff": [1, 2]}, bright={"cutoff": [1, 2]}, dirt={"drive": [0, 1]})
    with pytest.raises(ValueError, match="3 or 4"):
        bad_family(bright={"cutoff": [400, 900]})
    with pytest.raises(ValueError, match="nothere"):
        bad_family(bright={"nothere": [1, 2]}, dirt={"drive": [0, 1]}, width={"spread": [0, 1]})
    with pytest.raises(ValueError, match="log"):
        bad_family(bright={"cutoff": [0, 900, "log"]}, dirt={"drive": [0, 1]}, width={"spread": [0, 1]})


def test_a_session_track_and_a_pack_take_macros(library_with_fixture):
    s = Session(bpm=120)
    s.section("a", 1)
    s.track("a", "fam_test", macros={"bright": 0.0}).at(0, [(0, 8, "A2", .9)])
    s.track("b", "fam_test", macros={"bright": 1.0}).at(0, [(0, 8, "A2", .9)])
    r = s.render()
    assert M.centroid(r.stems["b"]) > 1.3 * M.centroid(r.stems["a"])
    pack = genres.get("techno")
    t = pack.session(bars=1)
    pack.drums(t, {"kick": ["x..."]}, bars=[0], presets={"kick": "fam_test"}, macros={"kick": {"dirt": 1.0}})
    assert t.tracks["kick"].macros == {"dirt": 1.0}
    with pytest.raises(ValueError, match="kick_house.*no macros"):
        Session(bpm=120).track("k", "kick_house", macros={"dirt": 1.0})


def test_a_family_locks_one_fingerprint_per_point():
    locks = audition.lock_points(FIXTURE)
    assert list(locks) == [name for name, _ in macro_points(FIXTURE)]
    assert locks["centre"] == audition.lock(FIXTURE) and locks["bright=0"] != locks["bright=1"]


def test_round4_has_one_clip_per_family_point():
    import importlib.util
    spec = importlib.util.spec_from_file_location("round4", Path(__file__).parent.parent / "scripts" / "round4.py")
    round4 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(round4)
    pts = round4.points([FIXTURE] + FAMILIES[1:])
    assert len(pts) == sum(1 + 2 * len(f.macros) for f in FAMILIES)
    ids = [p["id"] for p in pts]
    assert len(set(ids)) == len(ids) and "fam_test__centre" in ids and "fam_test__dirt_1" in ids
    first = next(p for p in pts if p["id"] == "fam_test__bright_0")
    assert first["title"] == "משפחת בדיקה · בהירות נמוך" and first["macros"] == {"bright": 0.0}


def test_macros_never_push_a_ratio_under_1_or_a_time_to_0():
    from tymbal.presets.macros import _clamp
    assert _clamp("ratio", 0.0) == 1.0 and _clamp("down_ratio", -2.0) == 1.0
    for name in ("attack", "release", "decay", "a_tau", "n_tau", "hold", "len", "length", "index_decay"):
        assert _clamp(name, -0.3) > 0, name
