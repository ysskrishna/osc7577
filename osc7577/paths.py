"""Absolute paths and bare command names (spec rev 0.6).

Paths in a report are paths on the system where the program and the terminal
run. On POSIX an absolute path starts with "/". On Windows it starts with a
drive letter and a separator (C:\\x or C:/x) or a network share (\\\\server\\share);
\\x, /x, C:x and /C:/x are not absolute there. A bare command name contains no
"/", no "\\" and no drive letter.
"""

import re
import sys

_WIN_ABS_RE = re.compile(r"[A-Za-z]:[\\/]|\\\\[^\\/]+[\\/][^\\/]+")
_DRIVE_RE = re.compile(r"[A-Za-z]:")


def on_windows(windows: bool | None = None) -> bool:
    """Resolve the windows flag: None means the platform this code runs on."""
    return sys.platform == "win32" if windows is None else bool(windows)


def is_absolute(path: str, windows: bool | None = None) -> bool:
    if on_windows(windows):
        return bool(_WIN_ABS_RE.match(path))
    return path.startswith("/")


def is_bare_command(name: str, windows: bool | None = None) -> bool:
    if on_windows(windows):
        return "/" not in name and "\\" not in name and not _DRIVE_RE.match(name)
    return "/" not in name
