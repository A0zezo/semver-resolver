"""Resolve a small dependency universe, then show a conflict and a backtrack."""
from semverres import ResolutionError, resolve, satisfies

available = {
    "webapp": {"1.0.0": {"httpkit": "^2.1.0", "logging": "^1.0.0"},
               "1.1.0": {"httpkit": "^3.0.0", "logging": "^1.0.0"}},
    "httpkit": {"2.1.0": {"urllib3lite": "^1.0.0"},
                "2.4.0": {"urllib3lite": "^1.5.0"},
                "3.0.0": {"urllib3lite": "^2.0.0"}},
    "urllib3lite": {"1.0.0": {}, "1.5.2": {}, "2.1.0": {}},
    "logging": {"1.0.0": {}, "1.2.0": {}},
}

print("available versions:")
for package, versions in available.items():
    print(f"  {package}: {', '.join(sorted(versions))}")
print()

plan = resolve(available, {"webapp": "^1.0.0"})
print("resolving webapp ^1.0.0:")
for package, version in plan.items():
    print(f"  {package} {version}")
print()

try:
    resolve(available, {"webapp": "^1.1.0", "httpkit": "=2.1.0"})
except ResolutionError as exc:
    print(f"conflict: {exc}")

print()
backtrack = {
    "app": {"1.0.0": {"lib": "^1.0.0"}},
    "lib": {"1.0.0": {"core": "^1.0.0"}, "1.1.0": {"core": "^2.0.0"}},
    "core": {"1.5.0": {}, "2.0.0": {}},
}
print("backtracking: app needs lib ^1.0.0, root also pins core ^1.0.0")
print("  lib 1.1.0 would be the highest, but it needs core 2")
print(f"  resolved: {resolve(backtrack, {'app': '^1.0.0', 'core': '^1.0.0'})}")

print()
print("constraint checks:")
for version, constraint in (("1.4.2", "^1.2.0"), ("2.0.0", "^1.2.0"), ("1.2.9", "~1.2.3"),
                            ("1.3.0", "~1.2.3"), ("0.2.7", "^0.2.3"), ("0.3.0", "^0.2.3")):
    print(f"  {version:6} satisfies {constraint:8}: {satisfies(version, constraint)}")
