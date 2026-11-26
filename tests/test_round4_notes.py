"""Sagi's notes on listening round 4, each stated as a measurement.

Passing is necessary, not sufficient: his ear decides when he listens again.
"""
import pytest

from tymbal import measure as M
from tymbal import presets
from tymbal.presets import macro_points, store, with_macros

body_over_noise = lambda x: M.band_db(x, 150, 400) - M.band_db(x, 2000, 10000)
depth_over_noise = lambda x: M.band_db(x, 80, 150) - M.band_db(x, 2000, 10000)


# "הסניירים נשמעים עם שכבות חלשות כאילו הם בעיקר רעש וחסרי עומק וכוח"
def test_the_dnb_snare_is_body_first_at_its_centre():
    x = store.probe(presets.get("snare_dnb"))
    assert body_over_noise(x) >= 6.0          # as much body over noise as the 808 and lo-fi snares he approved
    assert depth_over_noise(x) >= -14.0       # a low layer under the crack, not only the crack


@pytest.mark.parametrize("point", [n for n, _ in macro_points(presets.get("snare_dnb"))])
def test_no_setting_of_the_dnb_snare_turns_it_into_noise(point):
    values = dict(macro_points(presets.get("snare_dnb")))[point]
    x = store.probe(with_macros(presets.get("snare_dnb"), values))
    assert body_over_noise(x) >= 3.0, f"{point}: body only {body_over_noise(x):.1f} dB over the noise"


def test_the_body_holds_long_enough_to_carry_power():
    body = M.decay_time(__import__("tymbal").fx.lowpass(store.probe(presets.get("snare_dnb")), 500))
    assert body >= 0.3


def test_a_macro_can_reach_into_a_list_parameter():
    p = presets.get("snare_dnb")
    longer = with_macros(p, {"length": 1.0})
    assert longer.params["modes"][0][2] > p.params["modes"][0][2]
    assert p.params["modes"][0][2] == store.get("snare_dnb").params["modes"][0][2]     # the library copy is untouched


# "עכשיו קצת מדי דיסטורשן וrumbble בסנר" (after the rework above: crest 10.0 dB, low tail -14.5 dB)
from tymbal.core import secs

low_tail = lambda x: M.band_db(x[secs(0.08):], 40, 150) - M.band_db(x, 150, 400)


def test_the_dnb_snare_is_a_little_less_distorted_and_rumbles_less():
    x = store.probe(presets.get("snare_dnb"))
    assert M.crest_db(x) >= 12.0              # less squashed: between the rework (10.0) and the approved 808 (14.7)
    assert low_tail(x) <= -18.0               # the low layer stops ringing under the next hit (rework: -14.5)
    assert body_over_noise(x) >= 6.0          # and the body asked for in the first note stays


@pytest.mark.parametrize("point", [n for n, _ in macro_points(presets.get("snare_dnb"))])
def test_no_setting_of_the_dnb_snare_rumbles_or_crushes(point):
    values = dict(macro_points(presets.get("snare_dnb")))[point]
    x = store.probe(with_macros(presets.get("snare_dnb"), values))
    assert low_tail(x) <= -10.0 and M.crest_db(x) >= 9.0, f"{point}: tail {low_tail(x):.1f}, crest {M.crest_db(x):.1f}"
