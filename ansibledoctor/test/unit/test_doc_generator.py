"""Test Generator jinja filters, safe loader, and document rendering."""

import os
from typing import Any
from unittest.mock import MagicMock

import pytest
from jinja2 import TemplateNotFound

from ansibledoctor.config import SingleConfig
from ansibledoctor.doc_generator import Generator, SafeFileSystemLoader
from ansibledoctor.doc_parser import Parser


@pytest.fixture
def generator() -> Generator:
    SingleConfig()
    mock_parser = MagicMock()
    return Generator(mock_parser)


def test_to_nice_yaml(generator: Generator) -> None:
    data: Any = {"key": "value", "nested": {"a": 1}}
    result = generator._to_nice_yaml(data)

    assert "key: value" in result
    assert "nested:" in result


def test_to_nice_yaml_custom_indent(generator: Generator) -> None:
    data: Any = {"key": "value"}
    result = generator._to_nice_yaml(data, indent=2)

    assert "key: value" in result


def test_to_code_string(generator: Generator) -> None:
    result = generator._to_code("hello")
    assert result == "`hello`"


def test_to_code_empty_string(generator: Generator) -> None:
    result = generator._to_code("")
    assert result == ""


def test_to_code_none(generator: Generator) -> None:
    result = generator._to_code(None)  # type: ignore[arg-type]
    assert result == ""


def test_to_code_single_item_list(generator: Generator) -> None:
    result = generator._to_code(["single"])  # type: ignore[arg-type]
    assert result == "`single`"


def test_to_code_empty_list(generator: Generator) -> None:
    result = generator._to_code([])  # type: ignore[arg-type]
    assert result == ""


def test_to_code_empty_dict(generator: Generator) -> None:
    result = generator._to_code({})  # type: ignore[arg-type]
    assert result == ""


def test_to_code_multiline(generator: Generator) -> None:
    result = generator._to_code(["line1", "line2"], to_multiline=True, lang="bash")  # type: ignore[arg-type]
    assert result == "```bash\nline1\nline2\n```"


def test_to_code_preserve_ms_multi(generator: Generator) -> None:
    result: Any = generator._to_code(["a", "b"], preserve_ms=True)  # type: ignore[arg-type]
    assert result == ["a", "b"]


def test_tab_var_disabled(generator: Generator) -> None:
    result = generator._tab_var("hello", False)
    assert result == "hello"


def test_tab_var_enabled(generator: Generator) -> None:
    result = generator._tab_var("hello", True)
    assert result == '"hello"'


def test_deep_get_simple(generator: Generator) -> None:
    data = {"a": {"b": {"c": "found"}}}
    result = generator._deep_get(None, data, "a.b.c")
    assert result == "found"


def test_deep_get_missing_key(generator: Generator) -> None:
    data = {"a": {"b": "value"}}
    result = generator._deep_get(None, data, "a.x.y")
    assert result is None


def test_deep_get_single_key(generator: Generator) -> None:
    data = {"key": "value"}
    result = generator._deep_get(None, data, "key")
    assert result == "value"


def test_deep_get_non_dict_intermediate(generator: Generator) -> None:
    data = {"a": "string"}
    result = generator._deep_get(None, data, "a.b")
    assert result is None


def test_filter_dict_match(generator: Generator) -> None:
    data = {
        "item1": {"status": "active", "name": "one"},
        "item2": {"status": "inactive", "name": "two"},
        "item3": {"status": "active", "name": "three"},
    }
    result = generator._filter_dict(data, "status", "active")

    assert "item1" in result
    assert "item3" in result
    assert "item2" not in result


def test_filter_dict_no_match(generator: Generator) -> None:
    data = {"item1": {"status": "inactive"}}
    result = generator._filter_dict(data, "status", "active")

    assert result == {}


def test_filter_dict_non_dict_input(generator: Generator) -> None:
    result = generator._filter_dict("not a dict", "key", "value")
    assert result == "not a dict"


def test_safe_file_system_loader_rejects_traversal(tmp_path: Any) -> None:
    loader = SafeFileSystemLoader([str(tmp_path)])

    with pytest.raises(TemplateNotFound):
        loader.get_source(MagicMock(), "../../../etc/passwd")


def test_safe_file_system_loader_rejects_absolute(tmp_path: Any) -> None:
    loader = SafeFileSystemLoader([str(tmp_path)])

    with pytest.raises(TemplateNotFound):
        loader.get_source(MagicMock(), "/etc/passwd")


def test_safe_file_system_loader_finds_template(tmp_path: Any) -> None:
    template_file = tmp_path / "test.j2"
    template_file.write_text("hello {{ name }}")

    loader = SafeFileSystemLoader([str(tmp_path)])
    source, path, _ = loader.get_source(MagicMock(), "test.j2")

    assert source == "hello {{ name }}"
    assert path == str(template_file)


def test_safe_file_system_loader_not_found(tmp_path: Any) -> None:
    loader = SafeFileSystemLoader([str(tmp_path)])

    with pytest.raises(TemplateNotFound):
        loader.get_source(MagicMock(), "nonexistent.j2")


def test_write_doc_renders_template(tmp_path: Any) -> None:
    role_dir = tmp_path / "role"
    role_dir.mkdir()
    (role_dir / "tasks").mkdir()
    (role_dir / "tasks" / "main.yaml").write_text("- name: test\n  debug:\n    msg: hello\n")

    tmpl_base = tmp_path / "templates"
    tmpl_base.mkdir()
    tmpl_dir = tmpl_base / "readme"
    tmpl_dir.mkdir()
    (tmpl_dir / "README.md.j2").write_text(
        "# {{ meta.name.value }}\n\nRole: {{ role.meta.name.value }}"
    )

    out_dir = tmp_path / "output"
    out_dir.mkdir()

    os.chdir(role_dir)
    config = SingleConfig()
    config.args["base_dir"] = str(role_dir)
    config.is_role()
    config.config.update(
        {
            "template.src": f"local>{tmpl_base}",
            "template.name": "readme",
            "renderer.dest": str(out_dir),
        }
    )

    parser = Parser()
    gen = Generator(parser)
    gen.render()

    output_file = out_dir / "README.md"
    assert output_file.exists()
    content = output_file.read_text()
    assert f"# {role_dir.name}" in content


def test_write_doc_dry_run_does_not_write(tmp_path: Any) -> None:
    role_dir = tmp_path / "role"
    role_dir.mkdir()
    (role_dir / "tasks").mkdir()
    (role_dir / "tasks" / "main.yaml").write_text("- name: test\n")

    tmpl_base = tmp_path / "templates"
    tmpl_base.mkdir()
    tmpl_dir = tmpl_base / "readme"
    tmpl_dir.mkdir()
    (tmpl_dir / "README.md.j2").write_text("# output")

    out_dir = tmp_path / "output"
    out_dir.mkdir()

    os.chdir(role_dir)
    config = SingleConfig()
    config.args["base_dir"] = str(role_dir)
    config.is_role()
    config.config.update(
        {
            "template.src": f"local>{tmpl_base}",
            "template.name": "readme",
            "renderer.dest": str(out_dir),
            "dry_run": True,
        }
    )

    parser = Parser()
    gen = Generator(parser)
    gen.render()

    output_file = out_dir / "README.md"
    assert not output_file.exists()


def test_write_doc_with_header_file(tmp_path: Any) -> None:
    role_dir = tmp_path / "role"
    role_dir.mkdir()
    (role_dir / "tasks").mkdir()
    (role_dir / "tasks" / "main.yaml").write_text("- name: test\n")

    tmpl_base = tmp_path / "templates"
    tmpl_base.mkdir()
    tmpl_dir = tmpl_base / "readme"
    tmpl_dir.mkdir()
    (tmpl_dir / "README.md.j2").write_text("body content")

    header_file = tmp_path / "HEADER.md"
    header_file.write_text("custom header\n")

    out_dir = tmp_path / "output"
    out_dir.mkdir()

    os.chdir(role_dir)
    config = SingleConfig()
    config.args["base_dir"] = str(role_dir)
    config.is_role()
    config.config.update(
        {
            "template.src": f"local>{tmpl_base}",
            "template.name": "readme",
            "renderer.dest": str(out_dir),
            "renderer.include_header": str(header_file),
        }
    )

    parser = Parser()
    gen = Generator(parser)
    gen.render()

    output_file = out_dir / "README.md"
    content = output_file.read_text()
    assert content.startswith("custom header\n")
    assert "body content" in content


def test_write_doc_force_overwrite(tmp_path: Any) -> None:
    role_dir = tmp_path / "role"
    role_dir.mkdir()
    (role_dir / "tasks").mkdir()
    (role_dir / "tasks" / "main.yaml").write_text("- name: test\n")

    tmpl_base = tmp_path / "templates"
    tmpl_base.mkdir()
    tmpl_dir = tmpl_base / "readme"
    tmpl_dir.mkdir()
    (tmpl_dir / "README.md.j2").write_text("new content")

    out_dir = tmp_path / "output"
    out_dir.mkdir()
    existing = out_dir / "README.md"
    existing.write_text("old content")

    os.chdir(role_dir)
    config = SingleConfig()
    config.args["base_dir"] = str(role_dir)
    config.is_role()
    config.config.update(
        {
            "template.src": f"local>{tmpl_base}",
            "template.name": "readme",
            "renderer.dest": str(out_dir),
            "renderer.force_overwrite": True,
        }
    )

    parser = Parser()
    gen = Generator(parser)
    gen.render()

    content = existing.read_text()
    assert content == "new content"


def test_write_doc_creates_output_directory(tmp_path: Any) -> None:
    role_dir = tmp_path / "role"
    role_dir.mkdir()
    (role_dir / "tasks").mkdir()
    (role_dir / "tasks" / "main.yaml").write_text("- name: test\n")

    tmpl_base = tmp_path / "templates"
    tmpl_base.mkdir()
    tmpl_dir = tmpl_base / "readme"
    tmpl_dir.mkdir()
    (tmpl_dir / "README.md.j2").write_text("content")

    out_file = tmp_path / "output" / "nested" / "README.md"

    os.chdir(role_dir)
    config = SingleConfig()
    config.args["base_dir"] = str(role_dir)
    config.is_role()
    config.config.update(
        {
            "template.src": f"local>{tmpl_base}",
            "template.name": "readme",
            "renderer.dest": str(out_file),
        }
    )

    parser = Parser()
    gen = Generator(parser)
    gen.render()

    assert out_file.exists()
    assert out_file.read_text() == "content"


def test_write_doc_custom_template_override(tmp_path: Any) -> None:
    role_dir = tmp_path / "role"
    role_dir.mkdir()
    (role_dir / "tasks").mkdir()
    (role_dir / "tasks" / "main.yaml").write_text("- name: test\n")

    ansible_doctor_dir = role_dir / ".ansibledoctor"
    ansible_doctor_dir.mkdir()
    override_template = ansible_doctor_dir / "_requirements.j2"
    override_template.write_text(
        "## Custom Requirements Override\n\n"
        "Min version: {{ meta.min_ansible_version.value | default('none') }}"
    )

    tmpl_base = tmp_path / "templates"
    tmpl_base.mkdir()
    tmpl_dir = tmpl_base / "readme"
    tmpl_dir.mkdir()
    (tmpl_dir / "README.md.j2").write_text(
        "# {{ meta.name.value }}\n\n{% include '_requirements.j2' ignore missing %}"
    )

    meta_dir = role_dir / "meta"
    meta_dir.mkdir()
    (meta_dir / "main.yaml").write_text("galaxy_info:\n  min_ansible_version: '2.10'\n")

    out_dir = tmp_path / "output"
    out_dir.mkdir()

    os.chdir(role_dir)
    config = SingleConfig()
    config.args["base_dir"] = str(role_dir)
    config.is_role()
    config.config.update(
        {
            "template.src": f"local>{tmpl_base}",
            "template.name": "readme",
            "renderer.dest": str(out_dir),
        }
    )

    parser = Parser()
    gen = Generator(parser)
    gen.render()

    output_file = out_dir / "README.md"
    content = output_file.read_text()
    assert "Custom Requirements Override" in content
    assert "2.10" in content


def test_write_doc_jinja_include_from_ansibledoctor_dir(tmp_path: Any) -> None:
    role_dir = tmp_path / "role"
    role_dir.mkdir()
    (role_dir / "tasks").mkdir()
    (role_dir / "tasks" / "main.yaml").write_text("- name: test\n")

    ansible_doctor_dir = role_dir / ".ansibledoctor"
    ansible_doctor_dir.mkdir()
    custom_section = ansible_doctor_dir / "CUSTOM_SECTION.md"
    custom_section.write_text("## Custom Section\n\nThis is included from .ansibledoctor/")

    tmpl_base = tmp_path / "templates"
    tmpl_base.mkdir()
    tmpl_dir = tmpl_base / "readme"
    tmpl_dir.mkdir()
    (tmpl_dir / "README.md.j2").write_text(
        "# Main\n\n{% include 'CUSTOM_SECTION.md' ignore missing %}"
    )

    out_dir = tmp_path / "output"
    out_dir.mkdir()

    os.chdir(role_dir)
    config = SingleConfig()
    config.args["base_dir"] = str(role_dir)
    config.is_role()
    config.config.update(
        {
            "template.src": f"local>{tmpl_base}",
            "template.name": "readme",
            "renderer.dest": str(out_dir),
        }
    )

    parser = Parser()
    gen = Generator(parser)
    gen.render()

    output_file = out_dir / "README.md"
    content = output_file.read_text()
    assert "Custom Section" in content
    assert "included from .ansibledoctor/" in content
