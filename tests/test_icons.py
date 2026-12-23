from pathlib import Path

import pytest

from chrome_profile_router import icons
from chrome_profile_router.profiles import Profile, discover


def test_avatar_is_round(chrome_data: Path) -> None:
    for profile in discover(chrome_data):
        image = icons.avatar(profile)
        assert image.size == (icons.AVATAR_SIZE, icons.AVATAR_SIZE)
        assert image.getpixel((0, 0))[3] == 0
        assert image.getpixel((96, 10))[3] == 255


def test_damaged_picture_shows_the_initial(tmp_path: Path) -> None:
    broken = tmp_path / "broken.png"
    broken.write_text("not a picture")
    image = icons.picture(Profile("Default", "Home", broken, (1, 2, 3)))
    assert image.getpixel((0, 0)) == (1, 2, 3, 255)


@pytest.mark.parametrize("count", [1, 2, 3, 4, 8])
def test_dock_icon(count: int) -> None:
    profiles = [Profile(str(i), str(i)) for i in range(count)]
    image = icons.dock_icon(profiles)
    assert image.size == (icons.DOCK_SIZE, icons.DOCK_SIZE)
    assert image.getpixel((0, 0))[3] == 0


def test_cached_avatar_follows_changes(tmp_path: Path) -> None:
    first = icons.cached_avatar(Profile("Default", "Home"), tmp_path).read_bytes()
    second = icons.cached_avatar(Profile("Default", "Work"), tmp_path).read_bytes()
    assert first != second


def test_soft_edge_is_clear_at_the_sides() -> None:
    mask = icons._soft_edge(200)
    assert mask.getpixel((100, 100)) == 255
    assert all(mask.getpixel(side) < 10 for side in [(0, 100), (199, 100), (100, 0), (100, 199)])
