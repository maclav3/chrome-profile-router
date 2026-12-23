"""Decide which profile opens each link."""

from collections.abc import Sequence
from dataclasses import dataclass, field

from .config import Config
from .profiles import Profile, find


@dataclass
class Plan:
    by_profile: dict[Profile, list[str]] = field(default_factory=dict)
    undecided: list[str] = field(default_factory=list)  # the user must choose
    problems: list[str] = field(default_factory=list)

    def add(self, profile: Profile, urls: Sequence[str]) -> None:
        self.by_profile.setdefault(profile, []).extend(urls)


def make_plan(urls: Sequence[str], config: Config, profiles: Sequence[Profile]) -> Plan:
    plan = Plan()
    for url in urls:
        rule = next((r for r in config.rules if r.matches(url)), None)
        wanted = rule.profile if rule else config.default
        profile = find(profiles, wanted) if wanted else None
        if profile:
            plan.add(profile, [url])
            continue
        plan.undecided.append(url)
        if wanted:
            problem = f'There is no Chrome profile "{wanted}". Check your configuration.'
            if problem not in plan.problems:
                plan.problems.append(problem)
    return plan


def in_order(profiles: Sequence[Profile], order: Sequence[str]) -> list[Profile]:
    """Put the named profiles first. The others keep Chrome's order."""
    named = [p for name in order if (p := find(profiles, name))]
    return list(dict.fromkeys([*named, *profiles]))
