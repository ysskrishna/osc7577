"""Build OSC 7577 (Program Resume Protocol, rev 0.6) report bodies and sequences."""

import base64
import hashlib
import os
import re
import time as _time
from collections.abc import Sequence

from osc7577.paths import is_absolute, is_bare_command

TOKEN_ENV = "OSC7577_TOKEN"
MIN_TOTAL_LIMIT = 2048
MIN_ARGV_LIMIT = 64

_TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{22,64}")
_CONTROL_RE = re.compile("[\x00-\x1f\x7f-\x9f]")


class ReportError(ValueError):
    """The command or directory cannot be reported under the spec."""


def check_token(token: str) -> str:
    if not isinstance(token, str) or not _TOKEN_RE.fullmatch(token):
        raise ReportError("token must be 22 to 64 characters of [A-Za-z0-9_-]")
    return token


def _b64(text: str) -> str:
    if _CONTROL_RE.search(text):
        raise ReportError(f"control character in {text!r}; send clear() instead")
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def check_argv(argv: Sequence[str], *, windows: bool | None = None) -> list[str]:
    items = list(argv)
    if not items:
        raise ReportError("argv needs at least one element")
    if any(not isinstance(a, str) for a in items):
        raise ReportError("argv elements must be str")
    first = items[0]
    if first == "":
        raise ReportError("the first argv element cannot be empty")
    if not is_bare_command(first, windows) and not is_absolute(first, windows):
        raise ReportError(f"{first!r} is a relative path; use a bare command name or an absolute path")
    if first.startswith("-"):
        raise ReportError(f"a bare command name cannot start with '-': {first!r}")
    return items


def check_cwd(cwd: str, *, windows: bool | None = None) -> str:
    if not is_absolute(cwd, windows):
        raise ReportError(f"cwd must be an absolute path: {cwd!r}")
    return cwd


def compute_mac(body: str, token: str) -> str:
    """SHA-256 of body + ':' + token, as the spec defines (not an HMAC)."""
    return hashlib.sha256(f"{body}:{token}".encode("utf-8")).hexdigest()


def build_body(
    *,
    pid: int | None = None,
    argv: Sequence[str] | None = None,
    cwd: str | None = None,
    clear: bool = False,
    time: int | None = None,
    windows: bool | None = None,
) -> str:
    """Return the body without the final ':mac=' pair."""
    if clear == (argv is not None):
        raise ReportError("a report has exactly one of argv and clear")
    pid = os.getpid() if pid is None else int(pid)
    if pid < 1:
        raise ReportError("pid must be a positive integer")
    when = int(_time.time()) if time is None else int(time)
    if when < 1:
        raise ReportError("time must be a positive integer")
    pairs = [f"pid={pid}", f"time={when}"]
    if clear:
        pairs.append("clear=1")
    else:
        assert argv is not None
        pairs.append("argv=" + ",".join(_b64(a) for a in check_argv(argv, windows=windows)))
        if cwd is not None:
            pairs.append("cwd=" + _b64(check_cwd(cwd, windows=windows)))
    return ":".join(pairs)


def encode(
    *,
    token: str,
    pid: int | None = None,
    argv: Sequence[str] | None = None,
    cwd: str | None = None,
    clear: bool = False,
    time: int | None = None,
    terminator: str = "\x1b\\",
    strict_limits: bool = True,
    windows: bool | None = None,
) -> str:
    """Return the full escape sequence: ESC ] 7577 ; body :mac=... ST."""
    check_token(token)
    if terminator not in ("\x1b\\", "\x07"):
        raise ReportError("terminator must be ESC \\ or BEL")
    body = build_body(pid=pid, argv=argv, cwd=cwd, clear=clear, time=time, windows=windows)
    seq = f"\x1b]7577;{body}:mac={compute_mac(body, token)}{terminator}"
    if strict_limits and not clear:
        if argv is not None and len(argv) > MIN_ARGV_LIMIT:
            raise ReportError(f"argv has {len(argv)} elements; terminals only promise {MIN_ARGV_LIMIT}")
        if len(seq.encode("utf-8")) > MIN_TOTAL_LIMIT:
            raise ReportError(f"report is {len(seq.encode())} bytes; terminals only promise {MIN_TOTAL_LIMIT}")
    return seq
