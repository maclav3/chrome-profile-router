import tomllib
from pathlib import Path

import pytest

from chrome_profile_router.config import Config, ConfigError, Rule, load, starter


def test_load(tmp_path: Path) -> None:
    file = tmp_path / "config.toml"
    file.write_text(
        'order = ["B", "A"]\ndefault = "A"\n'
        '[[rules]]\nmatch = "one"\nprofile = "A"\n'
        '[[rules]]\nmatch = ["two", "three"]\nprofile = "B"\n'
        '[[rules]]\ndomain = ["Example.COM", ".example.org."]\nmatch = "four"\nprofile = "A"\n'
    )
    rules = (
        Rule(profile="A", match=("one",)),
        Rule(profile="B", match=("two", "three")),
        Rule(profile="A", match=("four",), domain=("example.com", "example.org")),
    )
    assert load(file) == Config(rules=rules, order=("B", "A"), default="A")


def test_missing_file_means_no_rules(tmp_path: Path) -> None:
    assert load(tmp_path / "none.toml") == Config()


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("order = [", id="not_toml"),
        pytest.param("ruels = []", id="unknown_setting"),
        pytest.param("default = 1", id="default_is_a_number"),
        pytest.param("order = [1]", id="order_has_a_number"),
        pytest.param('rules = "a"', id="rules_is_a_text"),
        pytest.param('[[rules]]\nmatch = "a"', id="rule_without_profile"),
        pytest.param('[[rules]]\nprofile = "A"', id="rule_without_match_or_domain"),
        pytest.param(
            '[[rules]]\nmatch = "a"\nprofile = "A"\nhost = "b"', id="unknown_rule_setting"
        ),
        pytest.param('[[rules]]\ndomain = ""\nprofile = "A"', id="empty_domain"),
        pytest.param(
            '[[rules]]\ndomain = "https://a.test"\nprofile = "A"', id="domain_with_scheme"
        ),
        pytest.param('[[rules]]\ndomain = "localhost:8000"\nprofile = "A"', id="domain_with_port"),
        pytest.param('[[rules]]\ndomain = "a.test/page"\nprofile = "A"', id="domain_with_path"),
        pytest.param('[[rules]]\ndomain = "*.a.test"\nprofile = "A"', id="domain_with_wildcard"),
        pytest.param('[[rules]]\nmatch = ""\nprofile = "A"', id="empty_match"),
        pytest.param('[[rules]]\nmatch = []\nprofile = "A"', id="no_match"),
    ],
)
def test_mistakes(tmp_path: Path, text: str) -> None:
    file = tmp_path / "config.toml"
    file.write_text(text)
    with pytest.raises(ConfigError):
        load(file)


def test_starter_is_valid_with_and_without_comments() -> None:
    text = starter(['My "best" profile', "B"])
    assert tomllib.loads(text) == {}
    settings = "\n".join(
        line.removeprefix("# ")
        for line in text.splitlines()
        if line.startswith(
            ("# order =", "# default =", "# [[", "# domain =", "# match =", "# profile =")
        )
    )
    rules = tomllib.loads(settings)["rules"]
    assert [sorted(rule) for rule in rules] == [["domain", "profile"], ["match", "profile"]]
    assert rules[0]["profile"] == 'My "best" profile'
