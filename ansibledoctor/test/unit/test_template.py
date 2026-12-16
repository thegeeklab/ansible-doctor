"""Test Template class."""

import os
from typing import Any

import pytest

from ansibledoctor.config import SingleConfig
from ansibledoctor.template import Template


def test_local_template_scans_j2_files(tmp_path: Any) -> None:
    template_dir = tmp_path / "readme"
    template_dir.mkdir()
    (template_dir / "README.md.j2").write_text("# {{ role.meta.name.value }}")
    (template_dir / "_partial.j2").write_text("partial content")

    os.chdir(tmp_path)
    SingleConfig()

    template = Template("readme", f"local>{tmp_path}")

    assert "README.md.j2" in template.files
    assert "_partial.j2" not in template.files


def test_local_template_skips_underscored_files(tmp_path: Any) -> None:
    template_dir = tmp_path / "readme"
    template_dir.mkdir()
    (template_dir / "README.md.j2").write_text("main")
    (template_dir / "_helpers.j2").write_text("helpers")
    (template_dir / "_macros.j2").write_text("macros")

    os.chdir(tmp_path)
    SingleConfig()

    template = Template("readme", f"local>{tmp_path}")

    assert len(template.files) == 1
    assert "README.md.j2" in template.files


def test_local_template_recursive_scan(tmp_path: Any) -> None:
    template_dir = tmp_path / "readme"
    template_dir.mkdir()
    sub_dir = template_dir / "sub"
    sub_dir.mkdir()
    (template_dir / "main.j2").write_text("main")
    (sub_dir / "nested.j2").write_text("nested")

    os.chdir(tmp_path)
    SingleConfig()

    template = Template("readme", f"local>{tmp_path}")

    assert "main.j2" in template.files
    assert os.path.join("sub", "nested.j2") in template.files


def test_invalid_template_src() -> None:
    from ansibledoctor.exception import TemplateError

    SingleConfig()

    with pytest.raises(TemplateError, match="Error reading template src"):
        Template("readme", "invalid-no-separator")


def test_unsupported_provider() -> None:
    from ansibledoctor.exception import TemplateError

    SingleConfig()

    with pytest.raises(TemplateError, match="Unsupported template provider"):
        Template("readme", "ftp>/some/path")


def test_missing_template_directory(tmp_path: Any) -> None:
    os.chdir(tmp_path)
    SingleConfig()

    with pytest.raises(SystemExit):
        Template("nonexistent", f"local>{tmp_path}")
