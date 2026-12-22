# semver-resolver

Semantic versions, range constraints and a backtracking dependency resolver. Constraints cover exact versions, comparator ranges, caret, tilde and x-ranges; the resolver takes the highest version that satisfies every constraint and backs off when a dependency rules that choice out.

## Layout

```
semverres/resolve.py   Version, parse, satisfies, resolve, ResolutionError
tests/test_resolve.py   9 tests
demo.py                 the run below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
available versions:
  webapp: 1.0.0, 1.1.0
  httpkit: 2.1.0, 2.4.0, 3.0.0
  urllib3lite: 1.0.0, 1.5.2, 2.1.0
  logging: 1.0.0, 1.2.0

resolving webapp ^1.0.0:
  httpkit 3.0.0
  logging 1.2.0
  urllib3lite 2.1.0
  webapp 1.1.0

conflict: no set of versions satisfies the constraints

backtracking: app needs lib ^1.0.0, root also pins core ^1.0.0
  lib 1.1.0 would be the highest, but it needs core 2
  resolved: {'app': '1.0.0', 'core': '1.5.0', 'lib': '1.0.0'}

constraint checks:
  1.4.2  satisfies ^1.2.0  : True
  2.0.0  satisfies ^1.2.0  : False
  1.2.9  satisfies ~1.2.3  : True
  1.3.0  satisfies ~1.2.3  : False
  0.2.7  satisfies ^0.2.3  : True
  0.3.0  satisfies ^0.2.3  : False
```

`python -m pytest -q`:

```
.........                                                                [100%]
9 passed in 0.01s
```

## What the numbers say

- Resolving `webapp ^1.0.0` picks webapp 1.1.0, then httpkit 3.0.0, urllib3lite 2.1.0 and logging 1.2.0, each the highest version that satisfies the constraints pulled in.
- Pinning `httpkit =2.1.0` alongside `webapp ^1.1.0` raises a resolution error, because webapp 1.1.0 requires httpkit ^3.0.0.
- Backtracking: lib 1.1.0 needs core ^2.0.0 but the root pins core ^1.0.0, so the resolver drops to lib 1.0.0 and core 1.5.0 instead of failing.
- The constraint table behaves: 1.4.2 satisfies ^1.2.0 and 2.0.0 does not, 1.2.9 satisfies ~1.2.3 and 1.3.0 does not, 0.2.7 satisfies ^0.2.3 and 0.3.0 does not.

## Limits

- Constraints on one package are intersected by requiring all of them to hold, which works for comparators but does not merge ranges into a single canonical interval.
- Pre-release versions compare correctly but there are no npm-style opt-in rules for matching them against a range.
- No peer dependencies, optional dependencies, overrides or lockfile. Every dependency is mandatory and every version is considered fresh.
- Worst case is exponential backtracking; there is no conflict-driven clause learning and no memoisation across branches.
- A failure says only that no set of versions works. It does not explain which constraints collided.
- Build metadata is parsed and ignored for ordering, as the spec says.
