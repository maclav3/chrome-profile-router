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


def test_program_path_with_a_space_is_refused() -> None:
    with pytest.raises(desktop.DesktopError, match="space"):
        desktop.launcher(Path("/a b/chrome-profile-router"), Path("/icon.png"))


def test_missing_xdg_settings_is_explained(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", "")
    with pytest.raises(desktop.DesktopError, match="xdg-utils"):
        desktop._default_browser()


def test_refused_browser_is_explained(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "xdg-settings"
    fake.write_text("#!/bin/sh\necho no such browser >&2\nexit 2\n")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(desktop.DesktopError, match="gone.desktop.*no such browser"):
        desktop._set_default_browser("gone.desktop")
