"""Send OSC 7577 reports to the terminal and keep the token away from children."""

import os
import sys
from collections.abc import Mapping, Sequence
from typing import IO

from osc7577.encode import TOKEN_ENV, ReportError, check_token, encode


def supported(env: Mapping[str, str] | None = None) -> bool:
    """True when the terminal set OSC7577_TOKEN (the spec's only feature test)."""
    return bool((os.environ if env is None else env).get(TOKEN_ENV))


def scrub_env(env: Mapping[str, str] | None = None) -> dict[str, str]:
    """Copy of the environment without OSC7577_TOKEN, for child processes."""
    return {k: v for k, v in (os.environ if env is None else env).items() if k != TOKEN_ENV}


def _write(seq: str, stream: IO[str] | None, tty_path: str | None) -> bool:
    if stream is not None:
        stream.write(seq)
        stream.flush()
        return True
    try:
        with open(tty_path or "/dev/tty", "w", encoding="utf-8") as tty:
            tty.write(seq)
        return True
    except OSError:
        if sys.stderr is not None and sys.stderr.isatty():
            sys.stderr.write(seq)
            sys.stderr.flush()
            return True
    return False


def _token(token: str | None, env: Mapping[str, str] | None) -> str | None:
    value = token if token is not None else (os.environ if env is None else env).get(TOKEN_ENV)
    return check_token(value) if value else None


def report(
    argv: Sequence[str],
    *,
    cwd: str | None = None,
    pid: int | None = None,
    token: str | None = None,
    stream: IO[str] | None = None,
    tty_path: str | None = None,
    env: Mapping[str, str] | None = None,
) -> bool:
    """Tell the terminal how to resume this program. Returns False when unsupported.

    If the command cannot be reported (control characters, too long), a clear
    is sent instead so that an older command is not resumed in its place, and
    ReportError is raised.
    """
    tok = _token(token, env)
    if tok is None:
        return False
    try:
        seq = encode(token=tok, pid=pid, argv=argv, cwd=cwd)
    except ReportError:
        _write(encode(token=tok, pid=pid, clear=True), stream, tty_path)
        raise
    return _write(seq, stream, tty_path)


def clear(
    *,
    pid: int | None = None,
    token: str | None = None,
    stream: IO[str] | None = None,
    tty_path: str | None = None,
    env: Mapping[str, str] | None = None,
) -> bool:
    """Remove this program's record (send on a normal quit)."""
    tok = _token(token, env)
    if tok is None:
        return False
    return _write(encode(token=tok, pid=pid, clear=True), stream, tty_path)
