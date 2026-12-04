"""Spec rev 0.6: absolute paths and bare command names on Windows."""

import pytest

from osc7577 import Rejected, ReportError, encode, verify
from osc7577.paths import is_absolute, is_bare_command

TOKEN = "dummy-token-replace-me"
T0 = 1795543200


@pytest.mark.parametrize("path", [r"C:\Users\me\code", "C:/Users/me/code", "d:\\x", r"\\server\share\code", r"\\server\share"])
def test_windows_absolute(path):
    assert is_absolute(path, windows=True)


@pytest.mark.parametrize("path", [r"\code", "/code", "C:code", "/C:/Users/me/code", "code", r"\\server", ""])
def test_windows_not_absolute(path):
    assert not is_absolute(path, windows=True)


@pytest.mark.parametrize("name,bare", [("nvim", True), ("nvim.exe", True), (r"bin\nvim", False), ("bin/nvim", False), ("C:nvim", False)])
def test_windows_bare_command(name, bare):
    assert is_bare_command(name, windows=True) is bare


def test_posix_rules_unchanged():
    assert is_absolute("/home/me", windows=False)
    assert not is_absolute(r"C:\Users\me", windows=False)
    assert is_bare_command(r"bin\nvim", windows=False)  # a backslash is an ordinary character on POSIX


def test_windows_report_roundtrip():
    seq = encode(token=TOKEN, pid=7, time=T0, argv=[r"C:\Program Files\Neovim\bin\nvim.exe", "-S", "x.vim"],
                 cwd=r"C:\Users\me\code", windows=True)
    rep = verify(seq, TOKEN, now=T0, windows=True)
    assert rep.argv[0].endswith("nvim.exe") and rep.cwd == r"C:\Users\me\code"


@pytest.mark.parametrize("argv,cwd", [([r"bin\tool"], None), (["C:tool"], None), (["/C:/x/tool"], None),
                                      (["vim"], r"\code"), (["vim"], "C:code"), (["vim"], "/code")])
def test_windows_unreportable(argv, cwd):
    with pytest.raises(ReportError):
        encode(token=TOKEN, pid=7, time=T0, argv=argv, cwd=cwd, windows=True)


def test_windows_verify_rejects_drive_relative_cwd():
    seq = encode(token=TOKEN, pid=7, time=T0, argv=["vim"], cwd="/code", windows=False)
    with pytest.raises(Rejected):
        verify(seq, TOKEN, now=T0, windows=True)
