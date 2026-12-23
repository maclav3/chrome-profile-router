import pytest

from chrome_profile_router.config import Config, Rule
from chrome_profile_router.profiles import Profile
from chrome_profile_router.routing import in_order, make_plan

WORK = Profile("Profile 1", "Work")
HOME = Profile("Default", "Home")
PROFILES = [WORK, HOME]
RULES = (Rule(("work.example",), "Work"), Rule(("example", "video"), "Home"))


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        pytest.param("https://work.example/a", WORK, id="first_rule_wins"),
        pytest.param("https://EXAMPLE.org", HOME, id="case_does_not_matter"),
        pytest.param("https://site.test/video", HOME, id="any_text_of_a_rule"),
    ],
)
def test_rules(url: str, expected: Profile) -> None:
    plan = make_plan([url], Config(rules=RULES), PROFILES)
    assert plan.by_profile == {expected: [url]}
    assert plan.undecided == []


def test_no_match_asks() -> None:
    plan = make_plan(["https://other.test"], Config(rules=RULES), PROFILES)
    assert (plan.by_profile, plan.undecided, plan.problems) == ({}, ["https://other.test"], [])


def test_no_match_uses_the_default() -> None:
    plan = make_plan(["https://other.test"], Config(rules=RULES, default="home"), PROFILES)
    assert plan.by_profile == {HOME: ["https://other.test"]}


def test_unknown_profile_asks_and_reports_once() -> None:
    plan = make_plan(["a1", "a2"], Config(rules=(Rule(("a",), "Gone"),)), PROFILES)
    assert plan.undecided == ["a1", "a2"]
    assert len(plan.problems) == 1


def test_links_are_grouped_by_profile() -> None:
    urls = ["https://work.example/1", "https://video.test", "https://work.example/2"]
    plan = make_plan(urls, Config(rules=RULES), PROFILES)
    assert plan.by_profile == {WORK: [urls[0], urls[2]], HOME: [urls[1]]}


def test_order() -> None:
    club = Profile("Profile 2", "Club")
    assert in_order([WORK, HOME, club], ["Club", "Gone"]) == [club, WORK, HOME]
