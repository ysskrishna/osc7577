# VERIFY: osc7577 (PyPI) 0.1.0

Re-tested on my computer on 5 Dec 2026, about 05:00 IST (Python 3.11, 3.13, 3.14; uv). Ready to push as github.com/ysskrishna/osc7577.

## Changed since the 3 Dec draft
- The spec moved to **revision 0.6** (2026-12-01: "Absolute paths and command names on Windows"). I added `osc7577/paths.py` with `is_absolute()` and `is_bare_command()`. `encode()`, `build_body()` and `verify()` take `windows=`; the default is the running platform. POSIX behaviour is unchanged.
- I added the spec's fourth published example (lazygit with `cwd`). It matches byte for byte.
- README and CHANGELOG now say rev 0.6.

## Tested on my computer (all pass)
| Check | Result |
|---|---|
| `uv run pytest` (Python 3.13) | 74 passed (47 before, plus 27 new: the lazygit vector and the Windows path rules) |
| Same suite on 3.11 and 3.14 (`uv run --python 3.11 --isolated --with pytest --with-editable . pytest`) | 74 passed on each |
| Spec rev 0.6 examples (nvim report, clear, lazygit cwd, resume-wrap) | identical bytes and macs |
| Spec "Invalid reports" table (10 rows) | each one Ignored or Rejected, as the spec says |
| `uv run python tests/pty_e2e.py` (a real pty: `osc7577 wrap`, then verify) | pass: pid matches, and the child sees no `OSC7577_TOKEN` |
| Windows path rules, Python vs the npm sibling (20 inputs x 2 modes) | 40/40 identical |
| `uv build` | wheel and sdist built |
| PyPI name `osc7577` | free on 5 Dec (pypi.org/pypi/osc7577/json returns 404) |

## Not tested
- A real OSC 7577 terminal (Rex, herdr). My computer has none.
- A real Windows run. The rules are unit-tested with `windows=True`. The CI matrix includes windows-latest and macos-latest, which have never run; if a /dev/tty or `ps` test fails there, drop that matrix row or skip the test on win32.
- The Claude Code hook against a live Claude Code. Its process walk is unit-tested with a fake process tree.
- GitHub Actions and the PyPI upload. These need your account.

## Your steps (about 20 min)
1. `tar xzf osc7577.tar.gz && cd osc7577`, then `gh repo create ysskrishna/osc7577 --public --source . --push`. The repo already has one commit. (3 min)
2. On pypi.org, go to Publishing and add a pending trusted publisher: project `osc7577`, owner `ysskrishna`, repo `osc7577`, workflow `publish.yml`, environment `pypi`. In the GitHub repo settings, create the environment `pypi`. (5 min)
3. Read the README and CHANGELOG. Change "0.1.0 - unreleased" to today's date, commit, then `git tag v0.1.0 && git push --tags`. publish.yml builds, attests and publishes the package, and changelog-release-action creates the GitHub release. (10 min)
4. Optional: add a "sibling" line to the osc7501 README, and link the npm package osc7577-js. (2 min)

Nothing was pushed, published or posted.
