import os
import stat
import subprocess
from pathlib import Path

import pytest

from chrome_profile_router import APP_ID, cli, paths
from chrome_profile_router.profiles import Profile

LAUNCHER = f"{APP_ID}.desktop"
Opened = list[tuple[str | None, list[str]]]


@pytest.fixture(autouse=True)
def home(chrome_data: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the tests away from the real home and the real default browser."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(chrome_data.parent))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    browser = tmp_path / "browser"
    browser.write_text("firefox.desktop")
    fake = tmp_path / "bin" / "xdg-settings"
    fake.parent.mkdir()
    fake.write_text(
        f'#!/bin/sh\n[ "$1" = get ] && cat "{browser}" || printf %s "$3" > "{browser}"\n'
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{fake.parent}{os.pathsep}{os.environ['PATH']}")


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> Opened:
    calls: Opened = []
    monkeypatch.setattr(
        cli.chrome, "open_urls", lambda p, urls: calls.append((p.name if p else None, list(urls)))
    )
    return calls


def write_config(text: str) -> None:
    paths.config_file().parent.mkdir(parents=True, exist_ok=True)
    paths.config_file().write_text(text)


def test_opens_by_rule_and_by_choice(opened: Opened, monkeypatch: pytest.MonkeyPatch) -> None:
    write_config('order = ["Club"]\n[[rules]]\nmatch = "work"\nprofile = "Work"\n')
    monkeypatch.setattr(cli, "_ask", lambda urls, profiles, problems: profiles[0])
    assert cli.run(["https://work.test", "https://other.test"]) == 0
    assert opened == [("Work", ["https://work.test"]), ("Club", ["https://other.test"])]


def test_cancel_opens_nothing(opened: Opened, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "_ask", lambda *_: None)
    cli.run(["https://other.test"])
    assert opened == []


def test_config_mistake_is_shown_in_the_window(
    opened: Opened, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_config("order = [")
    shown: list[str] = []

    def ask(_urls: list[str], profiles: list[Profile], problems: list[str]) -> Profile:
        shown.extend(problems)
        return profiles[0]

    monkeypatch.setattr(cli, "_ask", ask)
    cli.run(["https://other.test"])
    assert len(shown) == 1
    assert opened == [("Work", ["https://other.test"])]


@pytest.mark.parametrize("urls", [["https://work.test", "https://other.test"], []])
def test_unreadable_profiles_open_plain_chrome(
    opened: Opened, chrome_data: Path, capsys: pytest.CaptureFixture[str], urls: list[str]
) -> None:
    (chrome_data / "Local State").write_text("a new format")
    assert cli.run(urls) == 0
    assert opened == [(None, urls)]
    assert "Cannot read the Chrome profiles" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("broken", "error"),
    [
        pytest.param("_ask", ImportError("No module named 'gi'"), id="window_cannot_open"),
        pytest.param("make_plan", RuntimeError("a bug"), id="unexpected_error"),
    ],
)
def test_a_failure_never_loses_the_link(
    opened: Opened, monkeypatch: pytest.MonkeyPatch, broken: str, error: Exception
) -> None:
    def fail(*_: object) -> None:
        raise error

    monkeypatch.setattr(cli, broken, fail)
    assert cli.run(["https://other.test"]) == 0
    assert opened == [(None, ["https://other.test"])]


def test_without_links_chrome_just_starts(opened: Opened) -> None:
    cli.run([])
    assert opened == [(None, [])]


def test_options_never_reach_chrome(opened: Opened) -> None:
    assert cli.run(["--load-extension=/tmp/x"]) == 2
    assert opened == []


def test_check(capsys: pytest.CaptureFixture[str]) -> None:
    write_config('[[rules]]\nmatch = "work"\nprofile = "Work"\n')
    cli.run(["check", "https://work.test", "https://other.test"])
    assert capsys.readouterr().out == "Work\thttps://work.test\nask\thttps://other.test\n"


@pytest.mark.usefixtures("gtk")
def test_install_twice_then_uninstall(tmp_path: Path) -> None:
    browser = tmp_path / "browser"
    cli.run(["install"])
    write_config('default = "Work"\n')
    cli.run(["install"])
    assert browser.read_text() == LAUNCHER
    assert paths.config_file().read_text() == 'default = "Work"\n'
    launcher = paths.launcher_dir() / LAUNCHER
    assert f"Icon={paths.data_dir() / 'icon.png'}" in launcher.read_text()
    assert (paths.data_dir() / "icon.png").is_file()

    cli.run(["uninstall"])
    assert browser.read_text() == "firefox.desktop"
    assert not launcher.exists()
    assert paths.config_file().exists()


def test_fake_browser_setting_is_in_use(tmp_path: Path) -> None:
    out = subprocess.run(["xdg-settings", "get"], capture_output=True, text=True).stdout
    assert out == "firefox.desktop"
