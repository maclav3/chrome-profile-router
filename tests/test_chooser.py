from pathlib import Path

import pytest

pytest.importorskip("gi")

from chrome_profile_router.chooser import Chooser, columns  # noqa: E402
from chrome_profile_router.profiles import Profile  # noqa: E402

PROFILES = [Profile("Default", "Home"), Profile("Profile 1", "Work")]


@pytest.mark.parametrize(
    ("count", "expected"),
    [(1, 1), (3, 3), (5, 5), (6, 3), (7, 4), (8, 4), (9, 5), (10, 5), (11, 4)],
)
def test_columns_fill_the_rows_evenly(count: int, expected: int) -> None:
    assert columns(count) == expected


@pytest.mark.usefixtures("window")
def test_window_opens_and_closes_without_a_choice(tmp_path: Path) -> None:
    picture = tmp_path / "window.png"
    chooser = Chooser(["https://other.test"], PROFILES, tmp_path / "cache", ["A problem"])
    assert chooser.ask(snapshot=picture) is None
    assert picture.stat().st_size > 1000


@pytest.mark.usefixtures("window")
def test_error_while_the_window_opens_is_raised(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_: object) -> None:
        raise RuntimeError("cannot draw")

    monkeypatch.setattr(Chooser, "_body", fail)
    with pytest.raises(RuntimeError, match="cannot draw"):
        Chooser(["https://other.test"], PROFILES, tmp_path / "cache").ask()
