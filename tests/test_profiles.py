from pathlib import Path

import pytest

from chrome_profile_router.profiles import ProfilesError, discover, find


def test_discover(chrome_data: Path) -> None:
    work, home, club = discover(chrome_data)
    assert (work.name, work.directory) == ("Work", "Profile 1")
    assert work.picture == chrome_data / "Profile 1" / "photo.png"
    assert home.picture == chrome_data / "Avatars" / "avatar_origami_cat.png"
    assert club.picture is None
    assert club.colour == (0, 255, 0)


def test_discover_without_chrome(tmp_path: Path) -> None:
    with pytest.raises(ProfilesError):
        discover(tmp_path)


@pytest.mark.parametrize(
    ("wanted", "directory"), [("work", "Profile 1"), ("profile 2", "Profile 2"), ("Other", None)]
)
def test_find(chrome_data: Path, wanted: str, directory: str | None) -> None:
    found = find(discover(chrome_data), wanted)
    assert (found.directory if found else None) == directory
