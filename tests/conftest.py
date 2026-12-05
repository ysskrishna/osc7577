import pytest

from osc7577 import paths


@pytest.fixture(autouse=True)
def posix_paths_by_default(monkeypatch):
    """Spec examples use POSIX paths, so resolve windows=None as POSIX on every runner.

    Windows rules are tested with an explicit windows=True in test_windows_paths.py.
    """
    monkeypatch.setattr(paths, "on_windows", lambda windows=None: bool(windows))
