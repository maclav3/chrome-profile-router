"""Make the router the default browser of a Linux desktop, and undo that."""

import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

from . import APP_ID, icons, paths
from .profiles import Profile

LAUNCHER = f"{APP_ID}.desktop"
CHROME_LAUNCHER = "google-chrome.desktop"


def install(program: Path, profiles: Sequence[Profile]) -> None:
    data = paths.data_dir()
    data.mkdir(parents=True, exist_ok=True)
    icon = data / "icon.png"
    icons.dock_icon(profiles).save(icon)

    launchers = paths.launcher_dir()
    launchers.mkdir(parents=True, exist_ok=True)
    (launchers / LAUNCHER).write_text(launcher(program, icon), encoding="utf-8")
    _refresh(launchers)

    before = _default_browser()
    if before and before != LAUNCHER:
        _previous().write_text(before, encoding="utf-8")
    _set_default_browser(LAUNCHER)


def uninstall() -> str:
    """Remove the launcher and return the browser that is the default now."""
    current = _default_browser()
    if current == LAUNCHER:
        previous = _previous()
        current = previous.read_text(encoding="utf-8") if previous.is_file() else CHROME_LAUNCHER
        _set_default_browser(current)
    (paths.launcher_dir() / LAUNCHER).unlink(missing_ok=True)
    _refresh(paths.launcher_dir())
    for directory in (paths.data_dir(), paths.cache_dir()):
        shutil.rmtree(directory, ignore_errors=True)
    return current


def launcher(program: Path, icon: Path) -> str:
    # xdg-settings cannot read quotes here, so use them only for a path with spaces.
    command = f'"{program}"' if " " in str(program) else str(program)
    return f"""\
[Desktop Entry]
Version=1.0
Type=Application
Name=Chrome Profile Router
Comment=Opens each link in the Chrome profile that its address calls for
Exec={command} %U
Icon={icon}
Terminal=false
NoDisplay=true
Categories=Network;WebBrowser;
MimeType=text/html;application/xhtml+xml;x-scheme-handler/http;x-scheme-handler/https;
StartupWMClass={APP_ID}
"""


def _previous() -> Path:
    return paths.data_dir() / "previous-browser"


def _default_browser() -> str:
    command = ["xdg-settings", "get", "default-web-browser"]
    return subprocess.run(command, capture_output=True, text=True).stdout.strip()


def _set_default_browser(name: str) -> None:
    subprocess.run(["xdg-settings", "set", "default-web-browser", name], check=True)


def _refresh(launchers: Path) -> None:
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(launchers)], check=False)
