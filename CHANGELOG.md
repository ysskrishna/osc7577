# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-05

### Added

- `encode()` builds one OSC 7577 report or clear for Program Resume Protocol revision 0.6, with the spec's `time` and token hash (`mac`)
- `report()` and `clear()` write that report to the terminal. They return `False` when the terminal did not set `OSC7577_TOKEN`
- A command that cannot be reported (a relative path, control characters, over 2048 bytes or 64 elements) sends `clear` and raises `ReportError`, so an older command is not resumed in its place
- `supported()` and `scrub_env()`. Child processes started with `scrub_env()` cannot see the token
- `verify()` parses and checks a report the way a terminal must, raising `Ignored` or `Rejected`
- Revision 0.6 Windows path rules: `is_absolute()` and `is_bare_command()`. `encode()`, `build_body()` and `verify()` take `windows=`, which defaults to the running platform
- CLI: `osc7577 report`, `osc7577 clear`, `osc7577 wrap -- CMD` and `osc7577 claude-hook`
- Zero runtime dependencies
- Python 3.11+

[1.0.0]: https://github.com/ysskrishna/osc7577/releases/tag/v1.0.0
