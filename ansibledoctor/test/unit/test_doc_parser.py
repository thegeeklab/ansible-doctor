"""Test doc_parser integration."""

import os
from typing import Any

from ansibledoctor.config import SingleConfig
from ansibledoctor.doc_parser import Parser


def _setup_role(tmp_path: Any, files: dict[str, str]) -> SingleConfig:
    for rel_path, content in files.items():
        file_path = tmp_path / rel_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content)
    os.chdir(tmp_path)
    config = SingleConfig()
    config.is_role()
    return config


def test_parser_loads_meta(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "meta/main.yaml": "galaxy_info:\n  author: test-author\n  description: test-desc\n",
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert data["meta"]["author"]["value"] == "test-author"
    assert data["meta"]["description"]["value"] == "test-desc"


def test_parser_loads_defaults(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "defaults/main.yaml": "default_var: default_value\n",
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert "default_var" in data["var"]
    assert data["var"]["default_var"]["value"]["default_var"] == "default_value"
    assert data["var"]["default_var"]["source"] == "defaults"


def test_parser_loads_vars(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "vars/main.yaml": "vars_var: vars_value\n",
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert "vars_var" in data["var"]
    assert data["var"]["vars_var"]["value"]["vars_var"] == "vars_value"
    assert data["var"]["vars_var"]["source"] == "vars"


def test_parser_vars_override_defaults(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "defaults/main.yaml": "shared_var: from_defaults\n",
            "vars/main.yaml": "shared_var: from_vars\n",
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert data["var"]["shared_var"]["value"]["shared_var"] == "from_vars"
    assert data["var"]["shared_var"]["source"] == "vars"


def test_parser_parses_task_tags(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "tasks/main.yaml": (
                "- name: task1\n"
                "  debug:\n"
                "    msg: hello\n"
                "  tags:\n"
                "    - install\n"
                "    - configure\n"
            ),
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert "install" in data["tag"]
    assert "configure" in data["tag"]
    assert data["tag"]["install"]["value"] == "install"


def test_parser_excludes_tags(tmp_path: Any) -> None:
    config = _setup_role(
        tmp_path,
        {
            "tasks/main.yaml": (
                "- name: task1\n"
                "  debug:\n"
                "    msg: hello\n"
                "  tags:\n"
                "    - included\n"
                "    - excluded\n"
            ),
        },
    )
    config.config.set("exclude_tags", ["excluded"])

    parser = Parser()
    data = parser.get_data()

    assert "included" in data["tag"]
    assert "excluded" not in data["tag"]


def test_parser_loads_dependencies(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "meta/main.yaml": (
                "galaxy_info:\n"
                "  author: test\n"
                "dependencies:\n"
                "  - role: dep1\n"
                "  - role: dep2\n"
            ),
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert "dependencies" in data["meta"]
    deps = data["meta"]["dependencies"]["value"]
    assert len(deps) == 2


def test_parser_handles_empty_role(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert data is not None
    assert "meta" in data
    assert "var" in data


def test_parser_sets_role_name_in_meta(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert "name" in data["meta"]
    assert data["meta"]["name"]["value"] == tmp_path.name


def test_parser_parses_string_tags(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "tasks/main.yaml": (
                "- name: task1\n"
                "  debug:\n"
                "    msg: hello\n"
                "  tags: single-tag\n"
            ),
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert "single-tag" in data["tag"]


def test_parser_parses_argument_specs(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "meta/argument_specs.yaml": (
                "argument_specs:\n"
                "  main:\n"
                "    short_description: Main entry point\n"
                "    description:\n"
                "      - Detailed description.\n"
                "    options:\n"
                "      my_arg:\n"
                "        type: str\n"
                "        required: true\n"
                "        description: A required argument\n"
                "      my_optional:\n"
                "        type: int\n"
                "        required: false\n"
                "        default: 42\n"
                "        description: An optional argument\n"
            ),
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert data["meta"]["short_description"]["value"] == "Main entry point"
    assert "my_arg" in data["var"]
    assert data["var"]["my_arg"]["type"] == "str"
    assert data["var"]["my_arg"]["required"] is True
    assert data["var"]["my_arg"]["value"]["my_arg"] == "_unset_"
    assert "my_optional" in data["var"]
    assert data["var"]["my_optional"]["value"]["my_optional"] == 42


def test_parser_argument_specs_existing_var_not_overwritten(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "defaults/main.yaml": "my_arg: existing_value\n",
            "meta/argument_specs.yaml": (
                "argument_specs:\n"
                "  main:\n"
                "    options:\n"
                "      my_arg:\n"
                "        type: str\n"
                "        required: true\n"
                "        description: Description\n"
            ),
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert "my_arg" in data["var"]
    assert data["var"]["my_arg"]["type"] == "str"
    assert data["var"]["my_arg"]["description"] == "Description"
    assert data["var"]["my_arg"]["value"]["my_arg"] == "existing_value"


def test_parser_resolves_variable_references(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "defaults/main.yaml": (
                "# @var inherit_var:description: Inherits from vars\n"
                "inherit_var: \"{{ __internal_var }}\"\n"
            ),
            "vars/main.yaml": "__internal_var: resolved_value\n",
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert "inherit_var" in data["var"]
    assert data["var"]["inherit_var"]["value"]["inherit_var"] == "resolved_value"


def test_parser_unresolvable_reference_keeps_original(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "defaults/main.yaml": (
                "unresolved_ref: \"{{ nonexistent_var }}\"\n"
            ),
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert "unresolved_ref" in data["var"]
    assert data["var"]["unresolved_ref"]["value"]["unresolved_ref"] == "{{ nonexistent_var }}"


def test_parser_merges_annotations_into_meta(tmp_path: Any) -> None:
    _setup_role(
        tmp_path,
        {
            "meta/main.yaml": (
                "# @meta description: >\n"
                "# Annotation overrides the galaxy_info description.\n"
                "# @end\n"
                "galaxy_info:\n"
                "  description: Original from galaxy_info\n"
                "  author: Original Author\n"
            ),
            "tasks/main.yaml": "- name: dummy\n  debug:\n    msg: hello\n",
        },
    )

    parser = Parser()
    data = parser.get_data()

    assert "description" in data["meta"]
    desc_value = data["meta"]["description"]["value"]
    assert "Annotation overrides" in str(desc_value)
