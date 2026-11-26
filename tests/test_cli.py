"""The command line an agent drives: list sounds, render a session file, read a video."""
import json
import subprocess
import sys
import textwrap


def run(*args):
    return subprocess.run([sys.executable, "-m", "tymbal", *args], capture_output=True, text=True)


def test_presets_lists_approved_sounds_with_their_character():
    out = run("presets", "--role", "bass").stdout
    assert "bass_sub_moog" in out and "Analog bass" in out and "bass_ks_muted " not in out      # the rejected v1 is hidden
    rows = json.loads(run("presets", "--role", "kick", "--json").stdout)
    assert {"id", "title", "kind", "role", "character", "genres", "status"} <= set(rows[0])
    assert all(r["status"] == "approved" for r in rows)


def test_presets_can_show_what_is_still_waiting_for_a_listen(tmp_path, monkeypatch):
    from tymbal import presets
    from tymbal.presets import Preset, store
    monkeypatch.setenv("TYMBAL_PRESETS", str(tmp_path))          # a sound of the user's own that nobody has heard yet
    store.reload()
    presets.save(Preset(id="my_unheard_pluck", kind="sub", role="keys", title="My pluck", params={"osc1": "saw", "cutoff": 900}, status="pending"), user=True)
    rows = json.loads(run("presets", "--status", "pending", "--json").stdout)
    monkeypatch.delenv("TYMBAL_PRESETS")
    store.reload()
    assert "my_unheard_pluck" in [r["id"] for r in rows] and all(r["status"] == "pending" for r in rows)


def test_render_runs_a_session_file_and_prints_the_report(tmp_path):
    script = tmp_path / "beat.py"
    script.write_text(textwrap.dedent('''
        from tymbal.session import Session
        from tymbal.compose import steps
        session = Session(bpm=120, name="beat")
        session.section("a", 1)
        session.track("kick", "kick_house", level=-15).hits(steps("x...x...x...x..."), bars=[0])
    '''))
    p = run("render", str(script), "--out", str(tmp_path / "out"))
    assert p.returncode == 0, p.stderr
    assert (tmp_path / "out" / "beat.mp3").exists() and "LUFS" in p.stdout and "beat.mp3" in p.stdout
    assert "no problems" in p.stdout.lower()


def test_render_exits_nonzero_and_says_why_when_the_report_has_problems(tmp_path):
    script = tmp_path / "bad.py"
    script.write_text("from tymbal.session import Session\nsession = Session(bpm=120, name='bad')\nsession.section('a', 1)\n"
                      "session.track('ghost', 'kick_house')\n")
    p = run("render", str(script), "--out", str(tmp_path / "out"))
    assert p.returncode == 2 and "ghost" in p.stdout and "silent" in p.stdout


def test_unknown_command_explains_itself():
    p = run("nonsense")
    assert p.returncode != 0 and "presets" in (p.stderr + p.stdout)
