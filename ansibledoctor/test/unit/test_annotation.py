"""Test Annotation classes."""

import os
from collections import defaultdict
from typing import Any

from ansibledoctor.annotation import Annotation, AnnotationItem
from ansibledoctor.config import SingleConfig
from ansibledoctor.file_registry import Registry


def test_annotation_item_str_empty() -> None:
    item = AnnotationItem()
    assert str(item) == "None"


def test_annotation_item_str_with_data() -> None:
    item = AnnotationItem()
    item.data["mykey"]["value"] = "test"
    result = str(item)
    assert "AnnotationItem" in result
    assert "mykey" in result


def test_annotation_item_get_obj() -> None:
    item = AnnotationItem()
    item.data["key1"]["sub"] = "val1"
    obj = item.get_obj()

    assert isinstance(obj, defaultdict)
    assert obj["key1"]["sub"] == "val1"


def test_annotation_item_data_is_defaultdict() -> None:
    item = AnnotationItem()
    assert isinstance(item.data, defaultdict)
    assert item.data["nonexistent"] == {}


def test_annotation_finds_var_value(tmp_path: Any) -> None:
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    (defaults_dir / "main.yaml").write_text(
        "# @var my_var: Example inline value\nmy_var: default_value\n"
    )
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert "my_var" in details
    assert "value" in details["my_var"]
    assert details["my_var"]["value"] == ["Example inline value"]
    assert details["my_var"]["source"] == "defaults"


def test_annotation_finds_var_description(tmp_path: Any) -> None:
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    (defaults_dir / "main.yaml").write_text(
        "# @var my_var: description: Example description text\nmy_var: default_value\n"
    )
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert "my_var" in details
    assert "description" in details["my_var"]
    assert details["my_var"]["description"] == ["Example description text"]


def test_annotation_finds_todo(tmp_path: Any) -> None:
    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    (tasks_dir / "main.yaml").write_text(
        "# @todo my_todo: Fix this task later\n- name: task1\n  debug:\n    msg: hello\n"
    )
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("todo", registry)
    details = annotation.get_details()

    assert "my_todo" in details
    assert details["my_todo"][0]["value"] == ["Fix this task later"]


def test_annotation_multiline_description(tmp_path: Any) -> None:
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    content = (
        "# @var multi_line: >\n"
        "# This is line one of the description.\n"
        "# This is line two of the description.\n"
        "multi_line: value\n"
    )
    (defaults_dir / "main.yaml").write_text(content)
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert "multi_line" in details
    assert "value" in details["multi_line"]
    desc = details["multi_line"]["value"]
    assert isinstance(desc, list)
    assert len(desc) >= 2


def test_annotation_allow_multiple(tmp_path: Any) -> None:
    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    content = (
        "# @todo my_key: First TODO item\n"
        "# @todo my_key: Second TODO item\n"
        "- name: task1\n"
        "  debug:\n"
        "    msg: hello\n"
    )
    (tasks_dir / "main.yaml").write_text(content)
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("todo", registry)
    details = annotation.get_details()

    assert "my_key" in details
    assert isinstance(details["my_key"], list)
    assert len(details["my_key"]) == 2


def test_annotation_empty_files(tmp_path: Any) -> None:
    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    (tasks_dir / "main.yaml").write_text("- name: task without annotations\n")
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert len(details) == 0


def test_annotation_json_value(tmp_path: Any) -> None:
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    (defaults_dir / "main.yaml").write_text(
        '# @var json_var: value: $ [1, 2, 3]\njson_var: some_value\n'
    )
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert "json_var" in details
    assert "value" in details["json_var"]
    assert details["json_var"]["value"] == {"json_var": [1, 2, 3]}


def test_annotation_json_multiline_value(tmp_path: Any) -> None:
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    content = (
        "# @var json_multi: value: $>\n"
        "# [1, 2,\n"
        "#  3]\n"
        "json_multi: some_value\n"
    )
    (defaults_dir / "main.yaml").write_text(content)
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert "json_multi" in details
    assert "value" in details["json_multi"]
    parsed = details["json_multi"]["value"]
    assert isinstance(parsed, dict)
    assert parsed["json_multi"] == [1, 2, 3]


def test_annotation_var_example_subtype(tmp_path: Any) -> None:
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    (defaults_dir / "main.yaml").write_text(
        "# @var my_var:example: my_var: some_value\nmy_var: default_value\n"
    )
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert "my_var" in details
    assert "example" in details["my_var"]
    assert details["my_var"]["example"] == ["my_var: some_value"]


def test_annotation_var_deprecated_subtype(tmp_path: Any) -> None:
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    (defaults_dir / "main.yaml").write_text(
        "# @var old_var:deprecated: This variable is deprecated since v2.0.0\nold_var: value\n"
    )
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert "old_var" in details
    assert "deprecated" in details["old_var"]
    assert details["old_var"]["deprecated"] == ["This variable is deprecated since v2.0.0"]


def test_annotation_var_type_subtype(tmp_path: Any) -> None:
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    (defaults_dir / "main.yaml").write_text(
        "# @var typed_var:type: string\ntyped_var: value\n"
    )
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert "typed_var" in details
    assert "type" in details["typed_var"]
    assert details["typed_var"]["type"] == ["string"]


def test_annotation_var_multiple_subtypes_same_key(tmp_path: Any) -> None:
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    content = (
        "# @var multi_sub:type: string\n"
        "# @var multi_sub:description: A greeting message.\n"
        '# @var multi_sub:example: "Hello world"\n'
        'multi_sub: "Hello"\n'
    )
    (defaults_dir / "main.yaml").write_text(content)
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert "multi_sub" in details
    assert "type" in details["multi_sub"]
    assert "description" in details["multi_sub"]
    assert "example" in details["multi_sub"]
    assert details["multi_sub"]["type"] == ["string"]
    assert details["multi_sub"]["description"] == ["A greeting message."]
    assert details["multi_sub"]["example"] == ['"Hello world"']


def test_annotation_meta_override(tmp_path: Any) -> None:
    meta_dir = tmp_path / "meta"
    meta_dir.mkdir()
    content = (
        "# @meta description: >\n"
        "# Role description overridden via annotation.\n"
        "# @end\n"
        "# @meta author: Custom Author\n"
        "galaxy_info:\n"
        "  description: Original description\n"
        "  author: Original Author\n"
    )
    (meta_dir / "main.yaml").write_text(content)
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("meta", registry)
    details = annotation.get_details()

    assert "description" in details
    assert "author" in details
    desc = details["description"]["value"]
    assert isinstance(desc, list)
    assert "Role description overridden via annotation." in desc
    assert details["author"]["value"] == ["Custom Author"]


def test_annotation_tag_with_description(tmp_path: Any) -> None:
    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    content = (
        "# @tag my-tag:description: Example description of my-tag\n"
        "- name: task1\n"
        "  debug:\n"
        "    msg: hello\n"
        "  tags: my-tag\n"
    )
    (tasks_dir / "main.yaml").write_text(content)
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("tag", registry)
    details = annotation.get_details()

    assert "my-tag" in details
    assert "description" in details["my-tag"]
    assert details["my-tag"]["description"] == ["Example description of my-tag"]


def test_annotation_var_deprecated_multiline(tmp_path: Any) -> None:
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    content = (
        "# @var dep_info:deprecated: >\n"
        "# This variable is deprecated since `v2.0.0` and will be removed.\n"
        "# @var dep_info:type: string\n"
        'dep_info: "a"\n'
    )
    (defaults_dir / "main.yaml").write_text(content)
    os.chdir(tmp_path)
    SingleConfig()
    registry = Registry()

    annotation = Annotation("var", registry)
    details = annotation.get_details()

    assert "dep_info" in details
    assert "deprecated" in details["dep_info"]
    dep_desc = details["dep_info"]["deprecated"]
    assert isinstance(dep_desc, list)
    assert "deprecated since" in dep_desc[0]
    assert "type" in details["dep_info"]
    assert details["dep_info"]["type"] == ["string"]
