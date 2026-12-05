# OSC 7577


[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/ysskrishna/osc7577/blob/main/LICENSE)
[![Tests](https://github.com/ysskrishna/osc7577/actions/workflows/test.yml/badge.svg)](https://github.com/ysskrishna/osc7577/actions/workflows/test.yml)
[![PyPI](https://img.shields.io/pypi/v/osc7577)](https://pypi.org/project/osc7577/)
[![PyPI Downloads](https://static.pepy.tech/personalized-badge/osc7577?period=total&units=INTERNATIONAL_SYSTEM&left_color=GREY&right_color=BLUE&left_text=downloads)](https://pepy.tech/projects/osc7577)
[![Author site](https://img.shields.io/badge/author-ysskrishna.space-informational)](https://ysskrishna.space)
[![Context7](https://img.shields.io/badge/Context7-docs-18181B)](https://context7.com/ysskrishna/osc7577)
[![Ask DeepWiki](https://img.shields.io/badge/DeepWiki-ask-18181B)](https://deepwiki.com/ysskrishna/osc7577)

Tell the terminal how to bring your program back after it restarts, with OSC 7577.

Also available for Node.js: [osc7577 on npm](https://www.npmjs.com/package/osc7577) ([repository](https://github.com/ysskrishna/osc7577-js)).

## Features

- **Report and clear**: `report(argv, cwd=...)` and `clear()`, with the spec's `time` and token hash (`mac`)
- **Spec checks before sending**: relative paths, control characters, an empty first argument, and the 2048-byte and 64-element limits. A command that cannot be reported sends `clear`, so an older command is not resumed in its place
- **Token hygiene**: the token never appears in output, and `scrub_env()` drops `OSC7577_TOKEN` for child processes
- **Verifier**: `verify()` parses and checks a report the way a terminal must (ignored or rejected), for terminal authors and tests
- **CLI**: `osc7577 report`, `osc7577 clear`, `osc7577 wrap -- CMD`, and `osc7577 claude-hook`
- **Windows paths**: `C:\...`, `C:/...` and `\\server\share` count as absolute; `\code`, `/code`, `C:code` and `/C:/...` do not
- **Zero dependencies**: the library only uses the Python standard library
- **Spec examples as tests**: every published example in the spec is reproduced byte for byte

## Why OSC 7577?

When a terminal restarts, it can reopen its tabs and their directories, but not the programs that ran in them. A shell does not know that your REPL was open on session 42, or that an agent was in the middle of a conversation.

OSC 7577 lets the program tell the terminal the exact command that brings it back. The terminal hands each program a random token in `OSC7577_TOKEN`, and every report carries a hash of that token, so another program cannot register a command in your name. A terminal that does not know the sequence never sets the token, and this library then sends nothing.

Spec: [Program Resume Protocol, revision 0.6](https://www.superlogical.com/rex/docs/build/program-resume) (2026-12-01).

Sibling of [osc7501](https://github.com/ysskrishna/osc7501), which reports program status.

## Installation

```bash
pip install osc7577
```

## Usage Examples

### Report and clear

```python
import atexit
from osc7577 import clear, report, supported

if supported():  # the terminal set OSC7577_TOKEN
    report(["myrepl", "--session", "/home/me/.local/state/myrepl/42.json"], cwd="/home/me/proj")
    atexit.register(clear)  # a normal quit should not be resumed
```

The first argument must be an absolute path or a bare command name, and `cwd` must be an absolute path. A command that breaks a rule sends `clear` and raises `ReportError`.

`report()` and `clear()` write to `/dev/tty`. They return `True` only when bytes were written, and `False` when the terminal did not set the token.

### Child processes

```python
import subprocess
from osc7577 import scrub_env

subprocess.run(["git", "--version"], env=scrub_env(), check=True)
```

Start children with `env=scrub_env()` so they cannot see the token or report commands in your place.

### Wrap any command

```bash
osc7577 wrap -- ssh devbox
```

`wrap` reports `osc7577 wrap ssh devbox` with the current directory, then runs the command without the token. `osc7577 report -- CMD` and `osc7577 clear` report for the parent shell.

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
from osc7577 import Ignored, Rejected, encode, verify

token = "dummy-token-replace-me"
sequence = encode(token=token, pid=74877, argv=["lazygit"], cwd="/home/user/src/project")

try:
    rep = verify(sequence, token)  # checks mac first, then time (60 s window), then keys
    print(rep.pid, rep.argv, rep.cwd)
except Ignored:
    pass  # no effect
except Rejected:
    pass  # remove this owner's records
```

## API Reference

| Name | Description |
|------|-------------|
| `report(argv, *, cwd, pid, token, stream, tty_path, env) -> bool` | Write a resume report. Sends `clear` and raises `ReportError` when the command cannot be reported. |
| `clear(*, pid, token, stream, tty_path, env) -> bool` | Remove this program's record. Send it on a normal quit. |
| `supported(env=None) -> bool` | True when the terminal set `OSC7577_TOKEN`. |
| `scrub_env(env=None) -> dict` | A copy of the environment without `OSC7577_TOKEN`. |
| `encode(*, token, pid, argv, cwd, clear, time, terminator, strict_limits, windows) -> str` | Build one full sequence. Does not write. |
| `build_body(*, pid, argv, cwd, clear, time, windows) -> str` | The body without the final `:mac=` pair. |
| `compute_mac(body, token) -> str` | SHA-256 of `body:token` as 64 hex characters (not an HMAC). |
| `verify(data, token, *, now, window, implemented, windows) -> Report` | Check a report as a terminal must. Raises `Ignored` or `Rejected`. |
| `Report` | `pid`, `time`, `argv`, `cwd`, `clear`, `extra`. |
| `is_absolute(path, windows=None)`, `is_bare_command(name, windows=None)` | The spec's path rules. `windows` defaults to the running platform. |
| `ReportError`, `Ignored`, `Rejected` | Errors. `ReportError` is a `ValueError`. |
| `TOKEN_ENV` | `"OSC7577_TOKEN"`. |

## Learn More

- [Program Resume Protocol (OSC 7577)](https://www.superlogical.com/rex/docs/build/program-resume)
- [Rex](https://www.superlogical.com/rex)
- [osc7501](https://github.com/ysskrishna/osc7501), the Program Status Protocol for Python

## Acknowledgments

- [Superlogical](https://www.superlogical.com/rex), for the Rex terminal and the Program Resume Protocol

## Contributing

We welcome contributions! Please see our [Contributing Guide](https://github.com/ysskrishna/osc7577/blob/main/CONTRIBUTING.md) for details.

## Built and maintained by

OSC 7577 is built and maintained by:

| | Name | GitHub | Role |
|---|------|--------|------|
| <img src="https://github.com/ysskrishna.png?size=120" width="60" height="60" alt="Y. Siva Sai Krishna"> | **Y. Siva Sai Krishna** | [@ysskrishna](https://github.com/ysskrishna) | Creator |

## Changelog

See [CHANGELOG](CHANGELOG.md) for release history.

## Support

If you find this library helpful:

- ⭐ Star the repository
- 🐛 [Report issues](https://github.com/ysskrishna/osc7577/issues)
- 🔀 Submit pull requests
- 💝 [Sponsor on GitHub](https://github.com/sponsors/ysskrishna)

## License

MIT © [Y. Siva Sai Krishna](https://github.com/ysskrishna) - see [LICENSE](LICENSE) for details.

---

<p align="left">
  <a href="https://github.com/ysskrishna">Author's GitHub</a> •
  <a href="https://linkedin.com/in/ysskrishna">Author's LinkedIn</a> •
  <a href="https://ysskrishna.space">Author's site</a> •
  <a href="https://pypi.org/project/osc7577/">Package on PyPI</a> •
  <a href="https://github.com/ysskrishna/osc7577/issues">Report Issues</a>
</p>
