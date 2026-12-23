"""Read the user's rules from config.toml."""

import json
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


class ConfigError(Exception):
    """The configuration file has a mistake that the user must fix."""


@dataclass(frozen=True, kw_only=True)
class Rule:
    profile: str
    domain: tuple[str, ...] = ()  # the site and its subdomains, in lower case
    match: tuple[str, ...] = ()  # a text anywhere in the address

    def matches(self, url: str) -> bool:
        host = _host(url)
        if any(host == domain or host.endswith(f".{domain}") for domain in self.domain):
            return True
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
    if not isinstance(data, dict):
        raise ConfigError(f"Rule {number} must be written as [[rules]]")
    if unknown := data.keys() - {"domain", "match", "profile"}:
        raise ConfigError(f"Rule {number}: unknown setting: {', '.join(sorted(unknown))}")
    if not isinstance(data.get("profile"), str):
        raise ConfigError(f"Rule {number}: profile must be a profile name")
    if "domain" not in data and "match" not in data:
        raise ConfigError(f"Rule {number} must have a domain or a match")
    match = _texts(data.get("match", []), f"Rule {number}: match")
    # An empty text is part of every address, so it would catch every link.
    if "match" in data and not (match and all(match)):
        raise ConfigError(f"Rule {number}: match must not be empty")
    domains = _texts(data.get("domain", []), f"Rule {number}: domain")
    if "domain" in data and not domains:
        raise ConfigError(f"Rule {number}: domain must not be empty")
    domain = tuple(_domain(number, name) for name in domains)
    return Rule(profile=data["profile"], domain=domain, match=match)


def _domain(number: int, text: str) -> str:
    name = text.strip(".").casefold()
    if not name or any(character in name for character in "/:*?#@ "):
        raise ConfigError(
            f'Rule {number}: domain must be a name such as "example.com", '
            f"without https://, port or path: {text!r}"
        )
    return name


def _host(url: str) -> str:
    """Return the host of an address in lower case, or an empty text."""
    try:
        parts = urlsplit(url if "://" in url else f"//{url}")
        return (parts.hostname or "").rstrip(".")
    except ValueError:
        return ""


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

# The first rule that matches wins. Upper and lower case are the same.
# domain: a site and its subdomains. match: a text anywhere in the address.
# [[rules]]
# domain = ["example.com", "example.org"]
# profile = {example}

# [[rules]]
# match = "localhost:8000"
# profile = {example}
"""
