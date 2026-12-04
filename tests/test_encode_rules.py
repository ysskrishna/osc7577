import pytest

from osc7577 import ReportError, encode

TOKEN = "dummy-token-replace-me"


@pytest.mark.parametrize("argv", [[], [""], ["./run.sh"], ["bin/tool"], ["-x"], ["vim", "a\nb"], ["vim\u0085"]])
def test_unreportable_argv(argv):
    with pytest.raises(ReportError):
        encode(token=TOKEN, pid=1, time=1, argv=argv)


def test_relative_cwd():
    with pytest.raises(ReportError):
        encode(token=TOKEN, pid=1, time=1, argv=["vim"], cwd="project")


def test_both_argv_and_clear():
    with pytest.raises(ReportError):
        encode(token=TOKEN, pid=1, time=1, argv=["vim"], clear=True)


@pytest.mark.parametrize("tok", ["short", "x" * 65, "has space in it 1234567890", "bad!chars!bad!chars!bad"])
def test_bad_token(tok):
    with pytest.raises(ReportError):
        encode(token=tok, pid=1, time=1, clear=True)


def test_limits():
    with pytest.raises(ReportError):
        encode(token=TOKEN, pid=1, time=1, argv=["x"] * 65)
    with pytest.raises(ReportError):
        encode(token=TOKEN, pid=1, time=1, argv=["/usr/bin/x", "y" * 2000])
    assert encode(token=TOKEN, pid=1, time=1, argv=["/usr/bin/x", "y" * 2000], strict_limits=False)


def test_absolute_and_unicode_ok():
    seq = encode(token=TOKEN, pid=1, time=1, argv=["/opt/bin/édit", "naïve file.txt"])
    assert seq.startswith("\x1b]7577;pid=1:time=1:argv=")
