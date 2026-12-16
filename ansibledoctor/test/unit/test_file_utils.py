"""Test file utility functions."""

from ansibledoctor.constants import DEFAULTS_FILE_KEY, VARS_FILE_KEY
from ansibledoctor.utils.file_utils import classify_var_file


def test_classify_vars_yaml() -> None:
    assert classify_var_file("roles/my_role/vars/main.yaml") == VARS_FILE_KEY


def test_classify_vars_yml() -> None:
    assert classify_var_file("roles/my_role/vars/main.yml") == VARS_FILE_KEY


def test_classify_defaults_yaml() -> None:
    assert classify_var_file("roles/my_role/defaults/main.yaml") == DEFAULTS_FILE_KEY


def test_classify_defaults_yml() -> None:
    assert classify_var_file("roles/my_role/defaults/main.yml") == DEFAULTS_FILE_KEY


def test_classify_tasks_file_returns_none() -> None:
    assert classify_var_file("roles/my_role/tasks/main.yaml") is None


def test_classify_meta_file_returns_none() -> None:
    assert classify_var_file("roles/my_role/meta/main.yaml") is None


def test_classify_unrelated_file_returns_none() -> None:
    assert classify_var_file("some/random/file.txt") is None


def test_classify_vars_subdirectory() -> None:
    assert classify_var_file("/absolute/path/to/role/vars/main.yml") == VARS_FILE_KEY


def test_classify_defaults_subdirectory() -> None:
    assert classify_var_file("/absolute/path/to/role/defaults/main.yaml") == DEFAULTS_FILE_KEY
