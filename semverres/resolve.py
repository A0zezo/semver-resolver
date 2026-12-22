"""Semantic versions, range constraints, and a backtracking dependency resolver.

Versions compare by major, minor and patch, and a pre-release sorts before its release. Constraints
cover the usual shapes: an exact version, `>=1.2.3 <2.0.0`, caret `^1.2.3`, tilde `~1.2.3`, and
x-ranges like `1.2.x`. The resolver takes the highest version that satisfies every constraint on a
package, and backtracks when a dependency's own requirements rule that choice out.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")
_COMPARATOR = re.compile(r"^(\^|~|>=|<=|>|<|=)?\s*v?(\d+|[xX*])(?:\.(\d+|[xX*]))?(?:\.(\d+|[xX*]))?"
                         r"(?:-([0-9A-Za-z.-]+))?$")


class ResolutionError(Exception):
    pass


@dataclass(frozen=True)
class Version:
    major: int
    minor: int
    patch: int
    prerelease: tuple = ()

    def _key(self):
        return (self.major, self.minor, self.patch,
                0 if self.prerelease else 1,
                tuple(0 if part.isdigit() else 1 for part in self.prerelease),
                tuple(int(part) if part.isdigit() else 0 for part in self.prerelease),
                self.prerelease)

    def __lt__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return self._key() < other._key()

    def __le__(self, other):
        return self == other or self < other

    def __gt__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return other < self

    def __ge__(self, other):
        return self == other or self > other

    def __str__(self):
        base = f"{self.major}.{self.minor}.{self.patch}"
        return base + ("-" + ".".join(self.prerelease) if self.prerelease else "")


def parse(text: str) -> Version:
    if not isinstance(text, str):
        raise TypeError("a version is a string")
    match = _VERSION.match(text.strip())
    if not match:
        raise ValueError(f"not a semantic version: {text!r}")
    major, minor, patch, prerelease = match.groups()
    return Version(int(major), int(minor), int(patch),
                   tuple(prerelease.split(".")) if prerelease else ())


def _comparators(constraint: str):
    if not isinstance(constraint, str):
        raise TypeError("a constraint is a string")
    text = constraint.strip()
    if text in ("", "*", "latest"):
        return []
    parsed = []
    for part in text.split():
        match = _COMPARATOR.match(part)
        if not match:
            raise ValueError(f"cannot read constraint {part!r}")
        parsed.append(match.groups())
    return parsed


def satisfies(version, constraint: str) -> bool:
    """Whether `version` (a Version or a string) meets every comparator in `constraint`."""
    candidate = parse(version) if isinstance(version, str) else version
    for operator, major, minor, patch, prerelease in _comparators(constraint):
        if major in ("x", "X", "*"):
            continue
        minor_is_any = minor in ("x", "X", "*", None)
        patch_is_any = patch in ("x", "X", "*", None)
        if operator not in ("^", "~"):
            if minor_is_any:                       # 1.x
                if candidate.major != int(major):
                    return False
                continue
            if patch_is_any:                       # 1.2.x
                low = Version(int(major), int(minor), 0)
                if not (low <= candidate < Version(int(major), int(minor) + 1, 0)):
                    return False
                continue
        low = Version(int(major), int(minor or 0), int(patch or 0),
                      tuple(prerelease.split(".")) if prerelease else ())
        if operator == "^":
            if low.major > 0:
                high = Version(low.major + 1, 0, 0)
            elif low.minor > 0:
                high = Version(0, low.minor + 1, 0)
            else:
                high = Version(0, 0, low.patch + 1)
            if not (low <= candidate < high):
                return False
        elif operator == "~":
            high = Version(low.major, low.minor + 1, 0)
            if not (low <= candidate < high):
                return False
        elif operator == ">=":
            if candidate < low:
                return False
        elif operator == ">":
            if candidate <= low:
                return False
        elif operator == "<=":
            if candidate > low:
                return False
        elif operator == "<":
            if candidate >= low:
                return False
        else:
            if candidate != low:
                return False
    return True


def resolve(available: dict, roots: dict) -> dict:
    """Pick one version per package. `available[package][version] = {dependency: constraint}`."""
    if not isinstance(available, dict) or not isinstance(roots, dict):
        raise TypeError("available and roots must be dictionaries")

    def solve(chosen: dict, constraints: dict):
        for name, version in chosen.items():
            for constraint in constraints.get(name, ()):
                if not satisfies(version, constraint):
                    return None
        for name in sorted(constraints):
            if name in chosen:
                continue
            catalogue = available.get(name)
            if not catalogue:
                return None
            versions = {}
            for text in catalogue:
                try:
                    versions[parse(text)] = text
                except ValueError:
                    continue
            candidates = sorted((version for version in versions
                                 if all(satisfies(version, c) for c in constraints[name])), reverse=True)
            for version in candidates:
                next_chosen = dict(chosen)
                next_chosen[name] = version
                next_constraints = {key: list(value) for key, value in constraints.items()}
                for dependency, dependency_constraint in catalogue[versions[version]].items():
                    next_constraints.setdefault(dependency, []).append(dependency_constraint)
                result = solve(next_chosen, next_constraints)
                if result is not None:
                    return result
            return None
        return chosen

    answer = solve({}, {name: [constraint] for name, constraint in roots.items()})
    if answer is None:
        raise ResolutionError("no set of versions satisfies the constraints")
    return {name: str(version) for name, version in sorted(answer.items())}
