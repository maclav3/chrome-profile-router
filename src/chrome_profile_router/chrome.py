"""Start Chrome."""

import shutil
import subprocess
from collections.abc import Sequence

from .profiles import Profile

COMMANDS = ("google-chrome-stable", "google-chrome")


class ChromeNotFound(Exception):
    """Google Chrome is not installed."""


def open_urls(profile: Profile | None, urls: Sequence[str]) -> None:
    """Open the links in a profile. None means the profile used last."""
    command = next((path for name in COMMANDS if (path := shutil.which(name))), None)
    if command is None:
        raise ChromeNotFound("Google Chrome is not on the PATH")
    options = [f"--profile-directory={profile.directory}"] if profile else []
    # Do not wait: the first Chrome process lives as long as the browser.
    subprocess.Popen(
        [command, *options, *urls],
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
