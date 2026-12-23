import shutil
import sys
from pathlib import Path

import pytest

from chrome_profile_router import desktop, paths
from chrome_profile_router.profiles import Profile


@pytest.mark.usefixtures("gtk")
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


def test_install_stops_when_the_window_cannot_load(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setitem(sys.modules, "chrome_profile_router.chooser", None)
    with pytest.raises(desktop.DesktopError, match="--system-site-packages"):
        desktop.install(tmp_path / "chrome-profile-router", [Profile("Default", "Home")])
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "started",
    [
        pytest.param("bin/chrome-profile-router", id="program"),
        pytest.param("lib/__main__.py", id="python_m"),
    ],
)
def test_program_is_found(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, started: str) -> None:
    program = tmp_path / "bin" / "chrome-profile-router"
    for file in (program, tmp_path / "lib" / "__main__.py"):
        file.parent.mkdir(exist_ok=True)
        file.write_text("")
    program.chmod(0o755)
    monkeypatch.setattr(sys, "argv", [str(tmp_path / started)])
    monkeypatch.setattr(sys, "executable", str(tmp_path / "bin" / "python"))
    assert desktop.program() == program


def test_program_that_is_not_installed_is_explained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "argv", [str(tmp_path / "__main__.py")])
    monkeypatch.setattr(sys, "executable", str(tmp_path / "python"))
    with pytest.raises(desktop.DesktopError, match="pipx"):
        desktop.program()
