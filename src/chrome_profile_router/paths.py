"""Where the router and Chrome keep their files on Linux."""

import os
from pathlib import Path

NAME = "chrome-profile-router"


def _xdg(variable: str, fallback: str) -> Path:
    return Path(os.environ.get(variable) or Path.home() / fallback)


def chrome_data() -> Path:
    return _xdg("XDG_CONFIG_HOME", ".config") / "google-chrome"


def config_file() -> Path:
    return _xdg("XDG_CONFIG_HOME", ".config") / NAME / "config.toml"


def cache_dir() -> Path:
    return _xdg("XDG_CACHE_HOME", ".cache") / NAME


def data_dir() -> Path:
    return _xdg("XDG_DATA_HOME", ".local/share") / NAME


def launcher_dir() -> Path:
    return _xdg("XDG_DATA_HOME", ".local/share") / "applications"
