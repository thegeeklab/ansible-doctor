"""Test utility functions."""

import pytest

from ansibledoctor.utils import Singleton, _split_string, flatten, strtobool, to_bool


def test_strtobool_true_values() -> None:
    for val in ("y", "yes", "t", "true", "on", "1", "Y", "YES", "True", "ON"):
        assert strtobool(val) is True


def test_strtobool_false_values() -> None:
    for val in ("n", "no", "f", "false", "off", "0", "N", "NO", "False", "OFF"):
        assert strtobool(val) is False


def test_strtobool_invalid() -> None:
    with pytest.raises(ValueError, match="is not a valid bool value"):
        strtobool("invalid")


def test_to_bool() -> None:
    assert to_bool("yes") is True
    assert to_bool("no") is False


def test_flatten_nested() -> None:
    items = [1, [2, [3, 4]], 5]
    assert list(flatten(items)) == [1, 2, 3, 4, 5]


def test_flatten_strings_preserved() -> None:
    items = ["a", ["b", "c"]]
    assert list(flatten(items)) == ["a", "b", "c"]


def test_flatten_empty() -> None:
    assert list(flatten([])) == []


def test_flatten_single_level() -> None:
    assert list(flatten([1, 2, 3])) == [1, 2, 3]


def test_split_string_basic() -> None:
    result = _split_string("a:b:c", ":", "\\", 0)
    assert result == ["a", "b", "c"]


def test_split_string_with_maxsplit() -> None:
    result = _split_string("a:b:c:d", ":", "\\", 2)
    assert result == ["a", "b", "c:d"]


def test_split_string_with_escape() -> None:
    result = _split_string("a\\:b:c", ":", "\\", 0)
    assert result == ["a:b", "c"]


def test_split_string_escape_escape() -> None:
    result = _split_string("a\\\\b:c", ":", "\\", 0)
    assert result == ["a\\b", "c"]


def test_split_string_trailing_escape() -> None:
    result = _split_string("a\\", ":", "\\", 0)
    assert result == ["a\\"]


def test_split_string_escape_unrelated_char() -> None:
    result = _split_string("a\\nb:c", ":", "\\", 0)
    assert result == ["a\\nb", "c"]


def test_split_string_empty() -> None:
    result = _split_string("", ":", "\\", 0)
    assert result == [""]


def test_singleton_pattern() -> None:
    class TestSingleton(metaclass=Singleton):
        pass

    a = TestSingleton()
    b = TestSingleton()
    assert a is b


def test_singleton_different_classes() -> None:
    class TestSingletonA(metaclass=Singleton):
        pass

    class TestSingletonB(metaclass=Singleton):
        pass

    a = TestSingletonA()
    b = TestSingletonB()
    assert a is not b  # type: ignore[comparison-overlap]
