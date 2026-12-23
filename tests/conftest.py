import json
import sys
from pathlib import Path
from types import ModuleType

import pytest
from PIL import Image


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--window", action="store_true", help="also open the real window")


@pytest.fixture
def window(request: pytest.FixtureRequest) -> None:
    """Skip the test unless the run may open windows on the screen."""
    if not request.config.getoption("--window"):
        pytest.skip("opens a window, so it needs --window")


@pytest.fixture
def gtk(monkeypatch: pytest.MonkeyPatch) -> None:
    """Let the window module load, also on a machine without GTK."""
    monkeypatch.setitem(sys.modules, "chrome_profile_router.chooser", ModuleType("chooser"))


@pytest.fixture
def chrome_data(tmp_path: Path) -> Path:
    """A Chrome data directory with a built-in avatar, a photo and no picture."""
    data = tmp_path / "config" / "google-chrome"
    (data / "Avatars").mkdir(parents=True)
    (data / "Profile 1").mkdir()
    Image.new("RGB", (192, 192), "red").save(data / "Avatars" / "avatar_origami_cat.png")
    Image.new("RGB", (300, 200), "blue").save(data / "Profile 1" / "photo.png")
    cache = {
        "Default": {"name": "Home", "avatar_icon": "chrome://theme/IDR_PROFILE_AVATAR_27"},
        "Profile 1": {
            "name": "Work",
            "avatar_icon": "chrome://theme/IDR_PROFILE_AVATAR_27",
            "use_gaia_picture": True,
            "gaia_picture_file_name": "photo.png",
        },
        "Profile 2": {
            "name": "Club",
            "avatar_icon": "chrome://theme/IDR_PROFILE_AVATAR_26",
            "default_avatar_fill_color": -16711936,
        },
    }
    state = {"profile": {"info_cache": cache, "profiles_order": ["Profile 1", "Default"]}}
    (data / "Local State").write_text(json.dumps(state))
    return data
