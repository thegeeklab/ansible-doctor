"""Test YAML helper functions."""

from io import StringIO
from typing import Any

import pytest

import ansibledoctor.exception
from ansibledoctor.utils.yaml_helper import parse_yaml, parse_yaml_ansible


def test_parse_yaml_simple_dict() -> None:
    yaml_content = "key1: value1\nkey2: 42\n"
    result = parse_yaml(StringIO(yaml_content))

    assert result["key1"] == "value1"
    assert result["key2"] == 42


def test_parse_yaml_empty() -> None:
    result = parse_yaml(StringIO(""))

    assert dict(result) == {}


def test_parse_yaml_nested() -> None:
    yaml_content = "parent:\n  child: value\n  list:\n    - a\n    - b\n"
    result = parse_yaml(StringIO(yaml_content))

    assert result["parent"]["child"] == "value"
    assert result["parent"]["list"] == ["a", "b"]


def test_parse_yaml_unsafe_tag_preserved() -> None:
    yaml_content = "key: !unsafe some_value\n"
    result = parse_yaml(StringIO(yaml_content))

    assert str(result["key"]) == "some_value"


def test_parse_yaml_invalid_raises() -> None:
    yaml_content = "key: [invalid\n"

    with pytest.raises(ansibledoctor.exception.YAMLError):
        parse_yaml(StringIO(yaml_content))


def test_parse_yaml_ansible_simple_list() -> None:
    yaml_content = "- name: task1\n  debug:\n    msg: hello\n"
    result = parse_yaml_ansible(StringIO(yaml_content))

    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0]["name"] == "task1"


def test_parse_yaml_ansible_empty() -> None:
    result = parse_yaml_ansible(StringIO(""))

    assert result == []


def test_parse_yaml_ansible_invalid_raises() -> None:
    yaml_content = "- [invalid\n"

    with pytest.raises(ansibledoctor.exception.YAMLError):
        parse_yaml_ansible(StringIO(yaml_content))


def test_parse_yaml_ansible_with_jinja() -> None:
    yaml_content = "- name: task\n  debug:\n    msg: \"{{ my_var }}\"\n"
    result = parse_yaml_ansible(StringIO(yaml_content))

    assert isinstance(result, list)
    assert result[0]["debug"]["msg"] == "{{ my_var }}"


def test_parse_yaml_with_comments() -> None:
    yaml_content = "# comment\nkey: value\n# another comment\n"
    result = parse_yaml(StringIO(yaml_content))

    assert result["key"] == "value"


def test_parse_yaml_list_values() -> None:
    yaml_content = "items:\n  - one\n  - two\n  - three\n"
    result = parse_yaml(StringIO(yaml_content))

    assert result["items"] == ["one", "two", "three"]
