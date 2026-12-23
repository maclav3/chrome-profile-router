"""Find the Chrome profiles of this user."""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Chrome's built-in avatars, in the order of their numbers.
_CLASSIC = (
    "generic generic_aqua generic_blue generic_green generic_orange generic_purple generic_red "
    "generic_yellow secret_agent superhero volley_ball businessman ninja alien awesome flower "
    "pizza soccer burger cat cupcake dog horse margarita note sun_cloud"
).split()
_MODERN = (
    "origami_cat origami_corgi origami_dragon origami_elephant origami_fox origami_monkey "
    "origami_panda origami_penguin origami_pinkbutterfly origami_rabbit origami_unicorn "
    "illustration_basketball illustration_bike illustration_bird illustration_cheese "
    "illustration_football illustration_ramen illustration_sunglasses illustration_sushi "
    "illustration_tamagotchi illustration_vinyl abstract_avocado abstract_cappuccino "
    "abstract_icecream abstract_icewater abstract_melon abstract_onigiri abstract_pizza "
    "abstract_sandwich"
).split()
# Number 26 is the plain silhouette, which has no image file.
AVATAR_NAMES: dict[int, str] = dict(enumerate(_CLASSIC)) | dict(enumerate(_MODERN, start=27))

DEFAULT_COLOUR = (95, 99, 104)


class ProfilesError(Exception):
    """Chrome's profile list is missing or unreadable."""


@dataclass(frozen=True)
class Profile:
    directory: str  # what Chrome calls it, such as "Profile 1"
    name: str  # what the user calls it, such as "Work"
    picture: Path | None = None
    colour: tuple[int, int, int] = DEFAULT_COLOUR


def discover(chrome_data: Path) -> list[Profile]:
    """Return the profiles in the order that Chrome shows them."""
    source = chrome_data / "Local State"
    try:
        state = json.loads(source.read_text(encoding="utf-8"))["profile"]
        cache: dict[str, dict[str, Any]] = state["info_cache"]
        order = [d for d in state.get("profiles_order", []) if d in cache]
        order += [d for d in cache if d not in order]
        profiles = [_profile(chrome_data, directory, cache[directory]) for directory in order]
    # The file is internal to Chrome, so its structure can change at any time.
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise ProfilesError(f"Cannot read the Chrome profiles from {source}") from error
    if not profiles:
        raise ProfilesError(f"Cannot read the Chrome profiles from {source}: the list is empty")
    return profiles


def find(profiles: Sequence[Profile], wanted: str) -> Profile | None:
    """Find a profile by its name, or by its directory."""
    key = wanted.casefold()
    for profile in profiles:
        if profile.name.casefold() == key:
            return profile
    return next((p for p in profiles if p.directory.casefold() == key), None)


def _profile(chrome_data: Path, directory: str, info: dict[str, Any]) -> Profile:
    return Profile(
        directory=directory,
        name=info.get("name") or directory,
        picture=_picture(chrome_data, directory, info),
        colour=_colour(info.get("default_avatar_fill_color")),
    )


def _picture(chrome_data: Path, directory: str, info: dict[str, Any]) -> Path | None:
    if info.get("use_gaia_picture") and info.get("gaia_picture_file_name"):
        photo = chrome_data / directory / str(info["gaia_picture_file_name"])
        if photo.is_file():
            return photo
    number = re.search(r"\d+$", info.get("avatar_icon", ""))
    name = AVATAR_NAMES.get(int(number.group())) if number else None
    if name is None:
        return None
    avatar = chrome_data / "Avatars" / f"avatar_{name}.png"
    return avatar if avatar.is_file() else None


def _colour(argb: int | None) -> tuple[int, int, int]:
    """Unpack Chrome's colour, a signed 32-bit ARGB number."""
    if argb is None:
        return DEFAULT_COLOUR
    return (argb >> 16) & 0xFF, (argb >> 8) & 0xFF, argb & 0xFF
