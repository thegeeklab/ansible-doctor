"""Test Config class."""

import os
from typing import Any
from unittest.mock import MagicMock

import pytest

import ansibledoctor.exception
from ansibledoctor.config import Config, ErrorStringifier, MultilineConsoleRenderer


def test_config_defaults(tmp_path: Any) -> None:
    os.chdir(tmp_path)
    config = Config()

    assert config.config.base_dir == str(tmp_path)
    assert config.config.dry_run is False
    assert config.config.recursive is False
    assert config.config.role.autodetect is True
    assert config.config.logging.level == "WARNING"
    assert config.config.logging.json is False
    assert config.config.renderer.force_overwrite is False
    assert config.config.renderer.autotrim is True
    assert config.config.template.name == "readme"


def test_config_is_role_true(tmp_path: Any) -> None:
    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    os.chdir(tmp_path)
    config = Config()

    assert config.is_role() is True


def test_config_is_role_false(tmp_path: Any) -> None:
    os.chdir(tmp_path)
    config = Config()

    assert config.is_role() is False


def test_config_role_name_from_dir(tmp_path: Any) -> None:
    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    os.chdir(tmp_path)
    config = Config()
    config.is_role()

    assert config.config.role_name == tmp_path.name


def test_config_role_name_override(tmp_path: Any) -> None:
    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    config_file = tmp_path / ".ansibledoctor.yml"
    config_file.write_text("role:\n  name: custom-name\n")
    os.chdir(tmp_path)
    config = Config()
    config.is_role()

    assert config.config.role_name == "custom-name"


def test_get_annotations_definition_automatic() -> None:
    config = Config()
    annotations = config.get_annotations_definition(automatic=True)

    assert "meta" in annotations
    assert "todo" in annotations
    assert "var" in annotations
    assert "example" in annotations
    assert "tag" in annotations


def test_get_annotations_definition_has_subtypes() -> None:
    config = Config()
    annotations = config.get_annotations_definition(automatic=True)

    assert "value" in annotations["var"]["subtypes"]
    assert "description" in annotations["var"]["subtypes"]
    assert "type" in annotations["var"]["subtypes"]


def test_get_annotations_definition_empty() -> None:
    config = Config()
    annotations = config.get_annotations_definition(automatic=False)

    assert annotations == {}


def test_get_annotations_names() -> None:
    config = Config()
    names = config.get_annotations_names(automatic=True)

    assert isinstance(names, list)
    assert "meta" in names
    assert "var" in names


def test_get_annotations_names_empty() -> None:
    config = Config()
    names = config.get_annotations_names(automatic=False)

    assert names == []


def test_get_output_path_file(tmp_path: Any) -> None:
    os.chdir(tmp_path)
    config = Config()
    config.config.update({"renderer.dest": str(tmp_path / "output.md")})

    result = config.get_output_path("readme.md.j2")
    assert result.endswith("output.md")


def test_get_output_path_directory(tmp_path: Any) -> None:
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    os.chdir(tmp_path)
    config = Config()
    config.config.update({"renderer.dest": str(out_dir)})

    result = config.get_output_path("readme.md.j2")
    assert os.path.dirname(result) == str(out_dir)
    assert result.endswith("readme.md")


def test_parse_output_path_existing_directory(tmp_path: Any) -> None:
    config = Config()
    result_dir, result_file = config._parse_output_path(str(tmp_path))

    assert result_dir == str(tmp_path)
    assert result_file is None


def test_parse_output_path_existing_file(tmp_path: Any) -> None:
    file_path = tmp_path / "output.md"
    file_path.write_text("test")
    config = Config()
    result_dir, result_file = config._parse_output_path(str(file_path))

    assert result_dir == str(tmp_path)
    assert result_file == "output.md"


def test_parse_output_path_new_file_with_extension() -> None:
    config = Config()
    result_dir, result_file = config._parse_output_path("/tmp/nonexistent/output.md")

    assert result_dir == "/tmp/nonexistent"
    assert result_file == "output.md"


def test_parse_output_path_directory_with_separator() -> None:
    config = Config()
    result_dir, result_file = config._parse_output_path("/tmp/output/")

    assert result_dir == "/tmp/output"
    assert result_file is None


def test_validate_error() -> None:
    config = Config()
    config.config.set("logging.level", "INVALID_LEVEL")

    with pytest.raises(ansibledoctor.exception.ConfigError):
        config.validate()


def test_error_stringifier_with_exception() -> None:
    processor = ErrorStringifier()
    event_dict: dict[str, Any] = {"event": "test", "error": ValueError("test error")}
    result = processor(MagicMock(), MagicMock(), event_dict)

    assert result["error"] == "ValueError: test error"


def test_error_stringifier_without_error() -> None:
    processor = ErrorStringifier()
    event_dict = {"event": "test"}
    result = processor(None, None, event_dict)

    assert "error" not in result


def test_error_stringifier_with_string_error() -> None:
    processor = ErrorStringifier()
    event_dict = {"event": "test", "error": "plain string error"}
    result = processor(None, None, event_dict)

    assert result["error"] == "plain string error"


def test_multiline_console_renderer_no_error() -> None:
    renderer = MultilineConsoleRenderer()
    event_dict = {"event": "hello", "level": "info"}
    result = renderer(None, None, event_dict)

    assert "hello" in result


def test_multiline_console_renderer_with_exception_error() -> None:
    renderer = MultilineConsoleRenderer()
    event_dict = {"event": "test", "error": ValueError("boom")}
    result = renderer(None, None, event_dict)

    assert "ValueError" in result
    assert "boom" in result


def test_multiline_console_renderer_with_string_error() -> None:
    renderer = MultilineConsoleRenderer()
    event_dict = {"event": "test", "error": "  string error  "}
    result = renderer(None, None, event_dict)

    assert "string error" in result
