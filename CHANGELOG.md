# Changelog

## 0.1.0 - unreleased

- First version: report, clear, verify, scrub_env, CLI (report, clear, wrap, claude-hook). Targets Program Resume Protocol rev 0.6 (2026-12-01).
- Rev 0.6 path rules: on Windows an absolute path is `C:\...`, `C:/...` or `\\server\share\...`, and a bare command has no `/`, `\` or drive letter. `is_absolute()` and `is_bare_command()` are public; `encode()`, `build_body()` and `verify()` take `windows=` (default: the running platform).
