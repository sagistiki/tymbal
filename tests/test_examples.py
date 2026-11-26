"""The new genres' examples: three per genre, each different, each rendering clean, each saying why it works."""
import re
import runpy
import time
from pathlib import Path

import pytest

EX = Path(__file__).parents[1] / "skills" / "tymbal" / "examples"
NEW = ["hard_techno", "dnb", "dubstep", "phonk", "solo_piano", "folk", "ambient", "jazz_bossa"]
FIELDS = ("Key", "Tempo", "Form", "Moves", "Why it works")


def examples_of(genre):
    return sorted(p for p in EX.glob(f"{genre}*.py") if p.stem == genre or p.stem.startswith(genre + "_"))


def header(path):
    doc = path.read_text().split('"""')[1]
    return {k: v.strip() for k, v in re.findall(r"^(Key|Tempo|Form|Moves|Why it works):\s*(.+)$", doc, re.M)}


ALL = [p for g in NEW for p in examples_of(g)]


@pytest.mark.parametrize("genre", NEW)
def test_every_new_genre_has_three_examples(genre):
    assert len(examples_of(genre)) >= 3, [p.name for p in examples_of(genre)]


@pytest.mark.parametrize("path", ALL, ids=lambda p: p.stem)
def test_every_example_header_is_complete(path):
    h = header(path)
    assert set(FIELDS) <= set(h), f"{path.name} lacks {set(FIELDS) - set(h)}"
    assert len(h["Why it works"]) > 30
    assert "," in h["Moves"] or "moves." in path.read_text()


@pytest.mark.parametrize("genre", NEW)
def test_examples_of_a_genre_differ_in_key_or_tempo(genre):
    seen = [(header(p)["Key"], header(p)["Tempo"]) for p in examples_of(genre)]
    assert len(set(seen)) == len(seen), seen


@pytest.mark.parametrize("path", ALL, ids=lambda p: p.stem)
def test_every_example_renders_clean(path):
    t0 = time.time()
    session = runpy.run_path(str(path))["session"]
    r = session.render()
    assert r.report["problems"] == [], r.report["problems"]
    assert time.time() - t0 < 60
