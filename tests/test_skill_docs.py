"""The skill tree: every page it points at exists, every example in it runs, generated pages are current."""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SKILL = ROOT / "skills" / "tymbal"
PAGES = sorted(SKILL.rglob("*.md"))
BLOCKS = [(p, i, code) for p in PAGES
          for i, code in enumerate(re.findall(r"```python\n(# runs\n.*?)```", p.read_text(encoding="utf-8"), flags=re.S))]


def test_skill_has_a_name_and_a_description_an_agent_can_trigger_on():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    front = re.match(r"---\n(.*?)\n---\n", text, flags=re.S).group(1)
    assert re.search(r"^name: tymbal$", front, flags=re.M)
    desc = re.search(r'^description: "(.*)"$', front, flags=re.M).group(1)
    assert 80 < len(desc) < 1024 and "music" in desc and "video" in desc


def test_every_page_the_tree_points_at_exists():
    for page in PAGES:
        for ref in re.findall(r"`((?:tree/|sound/|produce/|deliver/|genres/)[a-z_/\-]+\.md)`", page.read_text(encoding="utf-8")):
            base = SKILL if ref.startswith("tree/") else SKILL / "tree"
            assert (base / ref).exists(), f"{page.name} points at {ref}"
    for name in ("boom_bap", "trap", "lofi", "techno", "house", "synthwave", "cinematic", "background"):
        assert (SKILL / "tree" / "genres" / f"{name}.md").exists()


def test_there_are_runnable_examples_on_the_pages_that_teach_the_api():
    with_code = {p.name for p, _, _ in BLOCKS}
    assert {"session.md", "design.md", "drums.md", "video.md"} <= with_code and len(BLOCKS) >= 15


@pytest.mark.parametrize("page,index,code", BLOCKS, ids=[f"{p.stem}-{i}" for p, i, _ in BLOCKS])
def test_example_on_the_page_runs(page, index, code, tmp_path):
    script = tmp_path / "example.py"
    script.write_text(code, encoding="utf-8")
    p = subprocess.run([sys.executable, str(script)], cwd=tmp_path, capture_output=True, text=True,
                       env={**os.environ, "TYMBAL_PRESETS": str(tmp_path / "presets")})
    assert p.returncode == 0, f"{page.name} example {index}:\n{p.stderr[-1500:]}"


def test_generated_pages_are_up_to_date():
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_skills.py"), "--check"], capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
