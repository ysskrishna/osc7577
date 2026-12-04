import io

from osc7577 import TOKEN_ENV, verify
from osc7577.claude_hook import find_claude, handle

TOKEN = "AbCdEfGhIjKlMnOpQrStUv_-12"
ENV = {TOKEN_ENV: TOKEN}
# hook (sh) 300 -> claude 200 -> zsh 100
TREE = {300: (200, "?", "sh"), 200: (100, "ttys004", "claude"), 100: (1, "ttys004", "-zsh")}


def ps(pid):
    return TREE.get(pid)


def test_find_claude():
    assert find_claude(300, ps) == (200, "/dev/ttys004")


def test_session_start_reports_resume():
    buf = io.StringIO()
    ev = {"hook_event_name": "SessionStart", "session_id": "abc-123", "cwd": "/w/proj", "source": "startup"}
    assert handle(ev, env=ENV, parent=300, ps=ps, stream=buf) == "report"
    rep = verify(buf.getvalue(), TOKEN)
    assert rep.argv == ["claude", "--resume", "abc-123"] and rep.cwd == "/w/proj" and rep.pid == 200


def test_session_end_quit_clears_but_other_keeps():
    buf = io.StringIO()
    assert handle({"hook_event_name": "SessionEnd", "reason": "prompt_input_exit"}, env=ENV, parent=300, ps=ps, stream=buf) == "clear"
    assert verify(buf.getvalue(), TOKEN).clear
    buf2 = io.StringIO()
    assert handle({"hook_event_name": "SessionEnd", "reason": "other"}, env=ENV, parent=300, ps=ps, stream=buf2) == "skip"
    assert buf2.getvalue() == ""


def test_no_token_is_unsupported():
    ev = {"hook_event_name": "SessionStart", "session_id": "abc"}
    assert handle(ev, env={}, parent=300, ps=ps, stream=io.StringIO()) == "unsupported"
