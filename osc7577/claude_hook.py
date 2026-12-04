"""Claude Code SessionStart / SessionEnd hook that reports OSC 7577 for the session.

Hook output is captured by Claude Code, so the report is written straight to the
tty of the claude process, and the record is owned by the claude pid.
"""

import json
import os
import subprocess
import sys
from collections.abc import Callable, Mapping
from typing import IO

from osc7577.encode import ReportError
from osc7577.terminal import clear, report

# SessionEnd reasons that mean the user quit on purpose.
QUIT_REASONS = frozenset({"prompt_input_exit", "logout", "exit"})


def _ps(pid: int) -> tuple[int, str, str] | None:
    try:
        out = subprocess.run(
            ["ps", "-o", "ppid=,tty=,comm=", "-p", str(pid)],
            capture_output=True, text=True, timeout=2, check=False,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    parts = out.split(None, 2)
    if len(parts) < 3:
        return None
    return int(parts[0]), parts[1], parts[2]


def find_claude(start: int, ps: Callable[[int], tuple[int, str, str] | None] = _ps) -> tuple[int, str | None]:
    """Walk up from the hook's parent to the claude process; return (pid, tty path)."""
    pid, first = start, None
    for _ in range(8):
        info = ps(pid)
        if info is None:
            break
        ppid, tty, comm = info
        if first is None:
            first = (pid, tty)
        name = os.path.basename(comm)
        if name in ("claude", "node", "bun") or "claude" in name:
            return pid, (None if tty in ("?", "??", "") else "/dev/" + tty)
        if ppid <= 1:
            break
        pid = ppid
    if first is None:
        return start, None
    return first[0], (None if first[1] in ("?", "??", "") else "/dev/" + first[1])


def handle(
    event: Mapping[str, object],
    *,
    env: Mapping[str, str] | None = None,
    parent: int | None = None,
    ps: Callable[[int], tuple[int, str, str] | None] = _ps,
    stream: IO[str] | None = None,
) -> str:
    """Return what was done: 'report', 'clear', 'skip' or 'unsupported'."""
    pid, tty = find_claude(os.getppid() if parent is None else parent, ps)
    name = event.get("hook_event_name")
    session = event.get("session_id")
    if name == "SessionStart" and isinstance(session, str) and session:
        cwd = event.get("cwd")
        try:
            sent = report(
                ["claude", "--resume", session],
                cwd=cwd if isinstance(cwd, str) and cwd.startswith("/") else None,
                pid=pid, stream=stream, tty_path=tty, env=env,
            )
        except ReportError:
            return "clear"
        return "report" if sent else "unsupported"
    if name == "SessionEnd":
        if event.get("reason") in QUIT_REASONS:
            return "clear" if clear(pid=pid, stream=stream, tty_path=tty, env=env) else "unsupported"
        return "skip"
    return "skip"


def main(stdin: IO[str] | None = None) -> int:
    try:
        event = json.load(stdin or sys.stdin)
    except (ValueError, OSError):
        return 0
    if isinstance(event, dict):
        handle(event)
    return 0  # never block Claude Code
