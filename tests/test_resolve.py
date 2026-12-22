import pytest

from semverres import ResolutionError, parse, resolve, satisfies


def test_parse_and_order():
    assert parse("1.2.3") < parse("1.2.4") < parse("1.3.0") < parse("2.0.0")
    assert parse("1.2.3-alpha") < parse("1.2.3")
    assert parse("1.2.3-alpha.1") < parse("1.2.3-alpha.2")
    assert str(parse("1.2.3-beta.1")) == "1.2.3-beta.1"
    assert parse("1.2.3+build.5") == parse("1.2.3")


def test_caret_and_tilde():
    assert satisfies("1.4.0", "^1.2.3")
    assert not satisfies("2.0.0", "^1.2.3")
    assert not satisfies("1.2.2", "^1.2.3")
    assert satisfies("0.2.5", "^0.2.3")
    assert not satisfies("0.3.0", "^0.2.3")
    assert satisfies("1.2.9", "~1.2.3")
    assert not satisfies("1.3.0", "~1.2.3")


def test_ranges_and_exact():
    assert satisfies("1.5.0", ">=1.2.0 <2.0.0")
    assert not satisfies("2.0.0", ">=1.2.0 <2.0.0")
    assert satisfies("1.2.7", "1.2.x")          # 1.2.x means >=1.2.0 <1.3.0
    assert not satisfies("1.9.9", "1.2.x")
    assert satisfies("1.9.9", "1.x")
    assert satisfies("1.2.3", "=1.2.3")
    assert satisfies("9.9.9", "*")


def test_simple_resolution_takes_the_highest():
    available = {"requests": {"2.0.0": {}, "2.1.0": {}, "3.0.0": {}}}
    assert resolve(available, {"requests": "^2.0.0"}) == {"requests": "2.1.0"}


def test_transitive_dependencies_are_pulled_in():
    available = {
        "app": {"1.0.0": {"lib": "^1.0.0"}},
        "lib": {"1.0.0": {}, "1.2.0": {}},
    }
    assert resolve(available, {"app": "^1.0.0"}) == {"app": "1.0.0", "lib": "1.2.0"}


def test_conflict_raises():
    available = {
        "app": {"1.0.0": {"lib": "^2.0.0"}},
        "lib": {"1.0.0": {}, "2.0.0": {}},
    }
    with pytest.raises(ResolutionError):
        resolve(available, {"app": "^1.0.0", "lib": "^1.0.0"})


def test_backtracking_finds_the_lower_version():
    available = {
        "app": {"1.0.0": {"lib": "^1.0.0"}},
        "lib": {"1.0.0": {"core": "^1.0.0"}, "1.1.0": {"core": "^2.0.0"}},
        "core": {"1.5.0": {}, "2.0.0": {}},
    }
    # the highest lib (1.1.0) needs core 2, which the root rules out, so the resolver drops to 1.0.0
    assert resolve(available, {"app": "^1.0.0", "core": "^1.0.0"}) == {
        "app": "1.0.0", "core": "1.5.0", "lib": "1.0.0"}


def test_missing_package_raises():
    with pytest.raises(ResolutionError):
        resolve({}, {"app": "^1.0.0"})


def test_validation():
    with pytest.raises(ValueError):
        parse("1.2")
    with pytest.raises(TypeError):
        parse(1)
    with pytest.raises(ValueError):
        satisfies("1.0.0", "~~1.0.0")
    with pytest.raises(TypeError):
        resolve([], {})
