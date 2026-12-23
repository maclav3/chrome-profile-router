import shutil
from pathlib import Path

import pytest

from chrome_profile_router import desktop, paths
from chrome_profile_router.profiles import Profile


@pytest.mark.skipif(not shutil.which("xdg-settings"), reason="needs xdg-settings")
def test_the_real_xdg_settings_accepts_the_launcher(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    for variable in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"):
        monkeypatch.setenv(variable, str(tmp_path / variable))
    paths.config_file().parent.parent.mkdir(parents=True)
    program = tmp_path / "bin" / "chrome-profile-router"
    program.parent.mkdir()
    program.write_text("#!/bin/sh\n")
    program.chmod(0o755)

    desktop.install(program, [Profile("Default", "Home")])

    assert desktop._default_browser() == desktop.LAUNCHER


@pytest.mark.parametrize(
    ("program", "expected"), [("/a/b", "Exec=/a/b %U"), ("/a b/c", 'Exec="/a b/c" %U')]
)
def test_program_is_quoted_only_when_needed(program: str, expected: str) -> None:
    assert expected in desktop.launcher(Path(program), Path("/icon.png")).splitlines()
