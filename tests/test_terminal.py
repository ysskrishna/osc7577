import io
import os
import subprocess
import sys

import pytest

from osc7577 import TOKEN_ENV, ReportError, clear, report, scrub_env, supported, verify

TOKEN = "AbCdEfGhIjKlMnOpQrStUv_-12"
ENV = {TOKEN_ENV: TOKEN, "HOME": "/home/u"}


def test_supported_and_scrub():
    assert supported(ENV) and not supported({})
    assert TOKEN_ENV not in scrub_env(ENV) and scrub_env(ENV)["HOME"] == "/home/u"


def test_report_without_token_sends_nothing():
    buf = io.StringIO()
    assert report(["vim"], stream=buf, env={}) is False
    assert buf.getvalue() == ""


def test_report_and_clear_to_stream():
    buf = io.StringIO()
    assert report(["vim", "-S", "/tmp/s.vim"], cwd="/tmp", pid=42, stream=buf, env=ENV)
    rep = verify(buf.getvalue(), TOKEN)
    assert rep.pid == 42 and rep.argv == ["vim", "-S", "/tmp/s.vim"] and rep.cwd == "/tmp"
    buf2 = io.StringIO()
    assert clear(pid=42, stream=buf2, env=ENV)
    assert verify(buf2.getvalue(), TOKEN).clear


def test_unreportable_sends_clear_then_raises():
    buf = io.StringIO()
    with pytest.raises(ReportError):
        report(["vim", "bad\nname"], pid=42, stream=buf, env=ENV)
    assert verify(buf.getvalue(), TOKEN).clear


def test_tty_path_file(tmp_path):
    out = tmp_path / "fake-tty"
    out.write_text("")
    assert report(["htop"], pid=9, tty_path=str(out), env=ENV)
    assert verify(out.read_text(), TOKEN).argv == ["htop"]


@pytest.mark.skipif(sys.platform == "win32", reason="exec semantics")
def test_cli_wrap_strips_token_from_child(tmp_path):
    env = dict(os.environ, **{TOKEN_ENV: TOKEN})
    code = "import os; print('TOKEN' if 'OSC7577_TOKEN' in os.environ else 'CLEAN')"
    res = subprocess.run(
        [sys.executable, "-m", "osc7577", "wrap", "--", sys.executable, "-c", code],
        capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL, start_new_session=True,
    )
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == "CLEAN"
