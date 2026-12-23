"""Read the user's rules from config.toml."""

import json
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ConfigError(Exception):
    """The configuration file has a mistake that the user must fix."""


@dataclass(frozen=True)
class Rule:
    match: tuple[str, ...]
    profile: str

    def matches(self, url: str) -> bool:
        address = url.casefold()
        return any(text.casefold() in address for text in self.match)


@dataclass(frozen=True)
class Config:
    rules: tuple[Rule, ...] = ()
    order: tuple[str, ...] = ()
    default: str | None = None


def load(path: Path) -> Config:
    """Read the configuration. A missing file means no rules."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return Config()
    except (OSError, ValueError) as error:
        raise ConfigError(f"Cannot read {path}: {error}") from error
    return parse(data)


def parse(data: dict[str, Any]) -> Config:
    if unknown := data.keys() - {"rules", "order", "default"}:
        raise ConfigError(f"Unknown setting: {', '.join(sorted(unknown))}")
    default = data.get("default")
    if default is not None and not isinstance(default, str):
        raise ConfigError("default must be a profile name")
    rules = data.get("rules", [])
    if not isinstance(rules, list):
        raise ConfigError("rules must be written as [[rules]]")
    return Config(
        rules=tuple(_rule(number, rule) for number, rule in enumerate(rules, start=1)),
        order=_texts(data.get("order", []), "order"),
        default=default,
    )


def _rule(number: int, data: Any) -> Rule:
    if not isinstance(data, dict) or data.keys() != {"match", "profile"}:
        raise ConfigError(f"Rule {number} must have exactly: match, profile")
    if not isinstance(data["profile"], str):
        raise ConfigError(f"Rule {number}: profile must be a profile name")
    match = _texts(data["match"], f"Rule {number}: match")
    # An empty text is part of every address, so it would catch every link.
    if not match or not all(match):
        raise ConfigError(f"Rule {number}: match must not be empty")
    return Rule(match, data["profile"])


def _texts(value: Any, label: str) -> tuple[str, ...]:
    values = [value] if isinstance(value, str) else value
    if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
        raise ConfigError(f"{label} must be a text or a list of texts")
    return tuple(values)


def starter(profile_names: Sequence[str]) -> str:
    """Return a first configuration file that names the user's profiles."""
    names = [json.dumps(name, ensure_ascii=False) for name in profile_names]
    example = names[0] if names else '"Work"'
    return f"""\
# Your Chrome profiles: {", ".join(names)}

# The order in the chooser window. Leave it out to use Chrome's order.
# order = [{", ".join(names)}]

# Where a link goes when no rule matches. Leave it out to be asked.
# default = {example}

# The first rule that matches wins. A rule matches when one of its texts is
# anywhere in the address. Upper and lower case are the same.
# [[rules]]
# match = ["example.com", "localhost:8000"]
# profile = {example}
"""
