"""Parse and verify an OSC 7577 report the way a terminal must (rev 0.6).

Useful for terminal authors and for testing a program's reports.
"""

import base64
import binascii
import re
import time as _time
from dataclasses import dataclass, field

from osc7577.encode import compute_mac
from osc7577.paths import is_absolute, is_bare_command

_KEY_RE = re.compile(r"[a-z]+")
_VALUE_RE = re.compile(r"[A-Za-z0-9_.,+/=-]*")
_HEX_RE = re.compile(r"[0-9a-f]{64}")
_INT_RE = re.compile(r"[1-9][0-9]*")
_CONTROL_RE = re.compile("[\x00-\x1f\x7f-\x9f]")
KNOWN_KEYS = frozenset({"pid", "time", "argv", "cwd", "clear", "need", "mac"})


class Ignored(Exception):
    """The report has no effect (bad mac, stale time, cut short)."""


class Rejected(Exception):
    """The report is verified but invalid; the owner's records are removed."""


@dataclass(frozen=True)
class Report:
    pid: int
    time: int
    argv: list[str] | None = None
    cwd: str | None = None
    clear: bool = False
    extra: dict[str, str] = field(default_factory=dict)


def strip_sequence(data: str) -> str:
    """Accept a whole sequence or a bare body; return the body."""
    if data.startswith("\x1b]7577;"):
        data = data[len("\x1b]7577;"):]
        if data.endswith("\x1b\\"):
            data = data[:-2]
        elif data.endswith("\x07"):
            data = data[:-1]
        else:
            raise Ignored("sequence is not terminated")
    return data


def _decode(value: str, what: str) -> str:
    pad = (-len(value)) % 4
    if "=" in value and pad:
        raise Rejected(f"{what}: wrong padding")
    try:
        raw = base64.b64decode(value + "=" * pad, validate=True)
        text = raw.decode("utf-8")
    except (binascii.Error, ValueError) as exc:
        raise Rejected(f"{what}: bad base64 or UTF-8") from exc
    if _CONTROL_RE.search(text):
        raise Rejected(f"{what}: control character")
    return text


def verify(
    data: str,
    token: str,
    *,
    now: int | None = None,
    window: int = 60,
    implemented: frozenset[str] = KNOWN_KEYS,
    windows: bool | None = None,
) -> Report:
    body = strip_sequence(data)
    head, sep, mac = body.rpartition(":mac=")
    if not sep or not _HEX_RE.fullmatch(mac):
        raise Ignored("the report does not end with a mac")
    if compute_mac(head, token) != mac:
        raise Ignored("the mac does not match")
    pairs: dict[str, str] = {}
    for pair in head.split(":"):
        key, eq, value = pair.partition("=")
        if not eq or not _KEY_RE.fullmatch(key) or not _VALUE_RE.fullmatch(value):
            if key == "mac":
                raise Ignored("the mac is not the last key")
            raise Rejected(f"malformed pair {pair!r}")
        if key == "mac":
            raise Ignored("the mac is not the last key")
        if key in pairs:
            raise Rejected(f"key {key!r} repeats")
        pairs[key] = value
    when = pairs.get("time")
    if when is None or not _INT_RE.fullmatch(when):
        raise Ignored("no valid time")
    clock = int(_time.time()) if now is None else now
    if abs(int(when) - clock) > window:
        raise Ignored("time is outside the window")
    pid = pairs.get("pid")
    if pid is None or not _INT_RE.fullmatch(pid):
        raise Rejected("no valid pid")
    if "need" in pairs:
        missing = [k for k in pairs["need"].split(",") if k not in implemented]
        if missing:
            raise Rejected(f"needs unimplemented keys {missing}")
    has_argv, has_clear = "argv" in pairs, "clear" in pairs
    if has_argv == has_clear:
        raise Rejected("a report has exactly one of argv and clear")
    if has_clear:
        if pairs["clear"] != "1":
            raise Rejected("clear must be 1")
        return Report(pid=int(pid), time=int(when), clear=True)
    if pairs["argv"] == "":
        raise Rejected("argv is empty")
    argv = [_decode(v, "argv") if v else "" for v in pairs["argv"].split(",")]
    first = argv[0]
    if first == "":
        raise Rejected("the first argv element is empty")
    if not is_bare_command(first, windows) and not is_absolute(first, windows):
        raise Rejected("the first argv element is a relative path")
    if first.startswith("-"):
        raise Rejected("a bare command name cannot start with '-'")
    cwd = None
    if "cwd" in pairs:
        cwd = _decode(pairs["cwd"], "cwd")
        if not is_absolute(cwd, windows):
            raise Rejected("cwd is a relative path")
    extra = {k: v for k, v in pairs.items() if k not in KNOWN_KEYS}
    return Report(pid=int(pid), time=int(when), argv=argv, cwd=cwd, extra=extra)
