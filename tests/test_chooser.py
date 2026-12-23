import pytest

pytest.importorskip("gi")

from chrome_profile_router.chooser import columns  # noqa: E402


@pytest.mark.parametrize(
    ("count", "expected"),
    [(1, 1), (3, 3), (5, 5), (6, 3), (7, 4), (8, 4), (9, 5), (10, 5), (11, 4)],
)
def test_columns_fill_the_rows_evenly(count: int, expected: int) -> None:
    assert columns(count) == expected
