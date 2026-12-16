"""Test file registry."""

import os
from typing import Any

from ansibledoctor.config import SingleConfig
from ansibledoctor.file_registry import Registry


def test_registry_finds_yaml_files(tmp_path: Any) -> None:
    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    (tasks_dir / "main.yaml").write_text("- name: test\n")
    (tasks_dir / "setup.yml").write_text("- name: setup\n")
    os.chdir(tmp_path)
    SingleConfig()

    registry = Registry()
    files = registry.get_files()

    assert any("main.yaml" in f for f in files)
    assert any("setup.yml" in f for f in files)


def test_registry_finds_nested_files(tmp_path: Any) -> None:
    meta_dir = tmp_path / "meta"
    meta_dir.mkdir()
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    (meta_dir / "main.yml").write_text("galaxy_info:\n  author: test\n")
    (defaults_dir / "main.yaml").write_text("key: value\n")
    os.chdir(tmp_path)
    SingleConfig()

    registry = Registry()
    files = registry.get_files()

    assert any("meta/main.yml" in f for f in files)
    assert any("defaults/main.yaml" in f for f in files)


def test_registry_ignores_non_yaml_files(tmp_path: Any) -> None:
    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    (tasks_dir / "main.yaml").write_text("- name: test\n")
    (tasks_dir / "README.md").write_text("# Readme\n")
    (tasks_dir / "script.sh").write_text("#!/bin/bash\n")
    os.chdir(tmp_path)
    SingleConfig()

    registry = Registry()
    files = registry.get_files()

    assert len(files) == 1
    assert "main.yaml" in files[0]


def test_registry_finds_both_yaml_extensions(tmp_path: Any) -> None:
    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    defaults_dir = tmp_path / "defaults"
    defaults_dir.mkdir()
    (tasks_dir / "main.yaml").write_text("- name: test\n")
    (defaults_dir / "main.yml").write_text("key: value\n")
    os.chdir(tmp_path)
    SingleConfig()

    registry = Registry()
    files = registry.get_files()

    yaml_files = [f for f in files if f.endswith(".yaml")]
    yml_files = [f for f in files if f.endswith(".yml")]
    assert len(yaml_files) >= 1
    assert len(yml_files) >= 1
