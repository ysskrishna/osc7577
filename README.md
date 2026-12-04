# OSC 7577

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/ysskrishna/osc7577/blob/main/LICENSE)
[![Author site](https://img.shields.io/badge/author-ysskrishna.space-informational)](https://ysskrishna.space)

Tell the terminal how to bring your program back after it restarts, with OSC 7577.

Sibling of [osc7501](https://github.com/ysskrishna/osc7501) (program status). Spec: [Program Resume Protocol, revision 0.6](https://www.superlogical.com/rex/docs/build/program-resume) (2026-12-01).

## Features

- **Report and clear**: `report(argv, cwd=...)` and `clear()`, with the spec's token hash (`mac`) and `time`
- **Spec checks before sending**: relative paths, control characters, empty first argument, 2048-byte and 64-element limits. A command that cannot be reported sends `clear` so an old command is not resumed in its place
- **Token hygiene**: the token never appears in output; `scrub_env()` drops `OSC7577_TOKEN` for child processes
- **Verifier**: `verify()` parses and checks a report the way a terminal must (ignored vs rejected), for terminal authors and tests
- **CLI**: `osc7577 report`, `osc7577 clear`, `osc7577 wrap -- CMD` (the spec's resume-wrap), and `osc7577 claude-hook`
- **Windows paths (rev 0.6)**: `C:\...`, `C:/...` and `\\server\share` count as absolute; `\code`, `/code`, `C:code` and `/C:/...` do not
- **Zero dependencies**; tested against every example in the spec

## Installation

```bash
pip install osc7577
```

## Usage

```python
import atexit
from osc7577 import clear, report, supported

if supported():  # the terminal set OSC7577_TOKEN
    report(["myrepl", "--session", "/home/me/.local/state/myrepl/42.json"], cwd="/home/me/proj")
    atexit.register(clear)  # a normal quit should not be resumed
```

Start child processes with `env=scrub_env()` so they cannot register commands in your place.

### Wrap any command

```bash
osc7577 wrap -- ssh devbox
```

### Claude Code

Until Claude Code reports OSC 7577 itself ([anthropics/claude-code#112408](https://github.com/anthropics/claude-code/issues/112408)), add a hook in `~/.claude/settings.json`:

```json
{
  "hooks": {
    "SessionStart": [{"hooks": [{"type": "command", "command": "osc7577 claude-hook"}]}],
    "SessionEnd":   [{"hooks": [{"type": "command", "command": "osc7577 claude-hook"}]}]
  }
}
```

On start, resume and clear it reports `claude --resume <session id>` with the session's directory, owned by the `claude` process and written to its tty (hook output is captured, so stdout would not reach the terminal). On a normal quit it clears the record. Other endings leave it, so the terminal can resume.

### Verify (terminal side)

```python
from osc7577 import Ignored, Rejected, verify

try:
    rep = verify(sequence, token)  # checks mac first, then time (60 s window), then keys
except Ignored:
    pass  # no effect
except Rejected:
    pass  # remove this owner's records
```

## License

MIT
