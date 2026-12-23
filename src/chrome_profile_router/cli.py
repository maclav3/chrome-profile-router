"""The command line. The desktop also starts the router here, with links."""

import os
import subprocess
import sys
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path

from . import chrome, config, desktop, paths
from .profiles import Profile, ProfilesError, discover, find
from .routing import in_order, make_plan

USAGE = """\
usage: chrome-profile-router URL...        open links
       chrome-profile-router check URL...  show where links go, open nothing
       chrome-profile-router profiles      list the Chrome profiles
       chrome-profile-router install       become the default browser
       chrome-profile-router uninstall     restore the previous browser
       chrome-profile-router --version"""


def main() -> None:
    try:
        sys.exit(run(sys.argv[1:]))
    except (
        chrome.ChromeNotFound,
        config.ConfigError,
        ProfilesError,
        OSError,
        subprocess.CalledProcessError,
    ) as error:
        sys.exit(f"chrome-profile-router: {error}")


def run(arguments: Sequence[str]) -> int:
    match list(arguments):
        case ["-h" | "--help"]:
            print(USAGE)
        case ["--version"]:
            print(version("chrome-profile-router"))
        case ["install"]:
            _install()
        case ["uninstall"]:
            print(f"The default browser is {desktop.uninstall()}.")
            print(f"Your configuration is still in {paths.config_file()}.")
        case ["profiles"]:
            for profile in discover(paths.chrome_data()):
                print(f"{profile.name}\t{profile.directory}")
        case ["check", first, *rest]:
            _check([first, *rest])
        # Chrome would read such a "link" as one of its own options.
        case values if any(value.startswith("-") for value in values):
            print(USAGE, file=sys.stderr)
            return 2
        case urls:
            _open(urls)
    return 0


def _open(urls: Sequence[str]) -> None:
    try:
        profiles = discover(paths.chrome_data())
    except ProfilesError as error:
        # A Chrome update can change its files. Links must still open.
        print(f"chrome-profile-router: {error}", file=sys.stderr)
        chrome.open_urls(None, urls)
        return
    problems: list[str] = []
    try:
        settings = config.load(paths.config_file())
    except config.ConfigError as error:
        # The desktop hides our output, so the window must show the mistake.
        settings = config.Config()
        problems.append(str(error))

    if not urls:
        chrome.open_urls(find(profiles, settings.default) if settings.default else None, [])
        return

    plan = make_plan(urls, settings, profiles)
    if plan.undecided:
        choice = _ask(plan.undecided, in_order(profiles, settings.order), problems + plan.problems)
        if choice:
            plan.add(choice, plan.undecided)
    for profile, links in plan.by_profile.items():
        chrome.open_urls(profile, links)


def _ask(
    urls: Sequence[str], profiles: Sequence[Profile], problems: Sequence[str]
) -> Profile | None:
    # Import late: GTK is slow to load, and most links do not need it.
    from .chooser import Chooser

    snapshot = os.environ.get("CHROME_PROFILE_ROUTER_SNAPSHOT")
    chooser = Chooser(urls, profiles, paths.cache_dir(), problems)
    return chooser.ask(Path(snapshot) if snapshot else None)


def _check(urls: Sequence[str]) -> None:
    profiles = discover(paths.chrome_data())
    settings = config.load(paths.config_file())
    for url in urls:
        plan = make_plan([url], settings, profiles)
        target = next((p.name for p in plan.by_profile), "ask")
        print(f"{target}\t{url}")
        for problem in plan.problems:
            print(problem, file=sys.stderr)


def _install() -> None:
    profiles = discover(paths.chrome_data())
    file = paths.config_file()
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(config.starter([p.name for p in profiles]), encoding="utf-8")
    settings = config.load(file)
    desktop.install(Path(sys.argv[0]).absolute(), in_order(profiles, settings.order))
    print("Chrome Profile Router is the default browser now.")
    print(f"Write your rules in {file}.")
