"""Make the router the default browser of a Linux desktop, and undo that."""

import importlib
import os
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from . import APP_ID, icons, paths
from .profiles import Profile

LAUNCHER = f"{APP_ID}.desktop"
CHROME_LAUNCHER = "google-chrome.desktop"


class DesktopError(Exception):
    """The desktop cannot use the router as the default browser."""


def install(program: Path, profiles: Sequence[Profile]) -> None:
    _check_window()
    data = paths.data_dir()
    icon = data / "icon.png"
    text = launcher(program, icon)
    data.mkdir(parents=True, exist_ok=True)
    icons.dock_icon(profiles).save(icon)

    launchers = paths.launcher_dir()
    launchers.mkdir(parents=True, exist_ok=True)
    (launchers / LAUNCHER).write_text(text, encoding="utf-8")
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


def program() -> Path:
    """Return the file that the desktop must start."""
    # After `python -m`, the first argument is a module. The program is then next to Python.
    for candidate in (Path(sys.argv[0]), Path(sys.executable).with_name(paths.NAME)):
        if candidate.name == paths.NAME and os.access(candidate, os.X_OK):
            return candidate.absolute()
    raise DesktopError(f"Cannot find the program {paths.NAME}. Install this tool with pipx.")


def launcher(program: Path, icon: Path) -> str:
    # A path with a space needs quotes, and xdg-settings cannot read quotes.
    if " " in str(program):
        raise DesktopError(f"The path of the program must not have a space: {program}")
    return f"""\
[Desktop Entry]
Version=1.0
Type=Application
Name=Chrome Profile Router
Comment=Opens each link in the Chrome profile that its address calls for
Exec={program} %U
Icon={icon}
Terminal=false
NoDisplay=true
Categories=Network;WebBrowser;
MimeType=text/html;application/xhtml+xml;x-scheme-handler/http;x-scheme-handler/https;
StartupWMClass={APP_ID}
"""


def _check_window() -> None:
    """Stop when the chooser window cannot load. Its GTK packages come from the system."""
    try:
        importlib.import_module(".chooser", __package__)
    except (ImportError, ValueError) as error:
        raise DesktopError(
            f"The chooser window cannot load: {error}. Install the GTK packages, and install "
            "this tool with the pipx option --system-site-packages. See the README."
        ) from error


def _previous() -> Path:
    return paths.data_dir() / "previous-browser"


def _default_browser() -> str:
    return _xdg_settings("get", "default-web-browser")


def _set_default_browser(name: str) -> None:
    _xdg_settings("set", "default-web-browser", name)


def _xdg_settings(*arguments: str) -> str:
    command = ["xdg-settings", *arguments]
    try:
        result = subprocess.run(command, capture_output=True, text=True)
    except FileNotFoundError as error:
        raise DesktopError("xdg-settings is missing. Install the package xdg-utils.") from error
    if result.returncode:
        detail = result.stderr.strip() or f"exit status {result.returncode}"
        raise DesktopError(f"`{' '.join(command)}` failed: {detail}")
    return result.stdout.strip()


def _refresh(launchers: Path) -> None:
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(launchers)], check=False)
