"""Test CLI class."""

import sys
from typing import Any

import pytest
from _pytest.capture import CaptureFixture
from pytest_mock import MockerFixture

import ansibledoctor.exception
from ansibledoctor.cli import AnsibleDoctor, valid_directory
from ansibledoctor.config import SingleConfig
from ansibledoctor.doc_generator import Generator


def test_valid_directory_valid(tmp_path: Any) -> None:
    assert valid_directory(str(tmp_path)) == str(tmp_path)


def test_valid_directory_invalid() -> None:
    import argparse

    with pytest.raises(argparse.ArgumentTypeError, match="is not a directory"):
        valid_directory("/nonexistent/path/that/does/not/exist")


@pytest.mark.parametrize(
    "flag,expected_key,expected_value",
    [
        ("-n", "role.autodetect", False),
        ("-d", "dry_run", True),
        ("-r", "recursive", True),
        ("-f", "renderer.force_overwrite", True),
    ],
    ids=["no-role-detection", "dry-run", "recursive", "force-overwrite"],
)
def test_parse_args_boolean_flags(
    tmp_path: Any, mocker: MockerFixture, flag: str, expected_key: str, expected_value: bool
) -> None:
    mocker.patch("os.getcwd", return_value=str(tmp_path))
    sys.argv = ["ansible-doctor", flag, str(tmp_path)]
    doctor = AnsibleDoctor.__new__(AnsibleDoctor)
    doctor.config = SingleConfig()
    args = doctor._parse_args()

    assert args.get(expected_key) is expected_value


def test_parse_args_role_detection_default(tmp_path: Any, mocker: MockerFixture) -> None:
    mocker.patch("os.getcwd", return_value=str(tmp_path))
    sys.argv = ["ansible-doctor", str(tmp_path)]
    doctor = AnsibleDoctor.__new__(AnsibleDoctor)
    doctor.config = SingleConfig()
    args = doctor._parse_args()

    assert args.get("role.autodetect") is True


def test_parse_args_config_file(tmp_path: Any, mocker: MockerFixture) -> None:
    mocker.patch("os.getcwd", return_value=str(tmp_path))
    config_path = tmp_path / "config.yml"
    config_path.write_text("")
    sys.argv = ["ansible-doctor", "-c", str(config_path), str(tmp_path)]
    doctor = AnsibleDoctor.__new__(AnsibleDoctor)
    doctor.config = SingleConfig()
    args = doctor._parse_args()

    assert args["config_file"] == str(config_path)


def test_parse_args_output(tmp_path: Any, mocker: MockerFixture) -> None:
    mocker.patch("os.getcwd", return_value=str(tmp_path))
    sys.argv = ["ansible-doctor", "-o", "/tmp/output", str(tmp_path)]
    doctor = AnsibleDoctor.__new__(AnsibleDoctor)
    doctor.config = SingleConfig()
    args = doctor._parse_args()

    assert args.get("renderer__dest") == "/tmp/output"


@pytest.mark.parametrize(
    "flags,expected",
    [
        (["-v", "-v"], [-1, -1]),
        (["-v"], [-1]),
        (["-q"], [1]),
        (["-v", "-q"], [-1, 1]),
    ],
    ids=["verbose-x2", "verbose", "quiet", "mixed"],
)
def test_parse_args_log_level(
    tmp_path: Any, mocker: MockerFixture, flags: list[str], expected: list[int]
) -> None:
    mocker.patch("os.getcwd", return_value=str(tmp_path))
    sys.argv = ["ansible-doctor", *flags, str(tmp_path)]
    doctor = AnsibleDoctor.__new__(AnsibleDoctor)
    doctor.config = SingleConfig()
    args = doctor._parse_args()

    assert args.get("logging.level") == expected


def test_init_config_error(
    mocker: MockerFixture, capsys: CaptureFixture[str]
) -> None:
    mocker.patch(
        "ansibledoctor.config.SingleConfig.__init__",
        side_effect=ansibledoctor.exception.DoctorError("Dummy Error"),
    )

    with pytest.raises(SystemExit) as e:
        AnsibleDoctor()

    out, _ = capsys.readouterr()
    assert "Dummy Error" in out
    assert e.value.code == 1


def test_init_file_not_found(
    mocker: MockerFixture, capsys: CaptureFixture[str]
) -> None:
    mocker.patch(
        "ansibledoctor.config.SingleConfig.__init__",
        side_effect=FileNotFoundError("missing"),
    )

    with pytest.raises(SystemExit) as e:
        AnsibleDoctor()

    out, _ = capsys.readouterr()
    assert "Base directory not found" in out
    assert e.value.code == 1


def test_init_keyboard_interrupt(
    mocker: MockerFixture, capsys: CaptureFixture[str]
) -> None:
    mocker.patch(
        "ansibledoctor.config.SingleConfig.__init__",
        side_effect=KeyboardInterrupt,
    )

    with pytest.raises(SystemExit) as e:
        AnsibleDoctor()

    out, _ = capsys.readouterr()
    assert "Aborted" in out
    assert e.value.code == 1


def test_no_role_detection_flag_disables_autodetect(
    tmp_path: Any, mocker: MockerFixture, capsys: CaptureFixture[str]
) -> None:
    role_dir = tmp_path / "my-role"
    (role_dir / "tasks").mkdir(parents=True)

    sys.argv = ["ansible-doctor", "-v", "-n", str(role_dir)]
    mocker.patch.object(Generator, "render")

    AnsibleDoctor()

    out, _ = capsys.readouterr()
    assert "Ansible role detection disabled" in out


def test_execute_non_recursive_single_role(
    tmp_path: Any, mocker: MockerFixture, capsys: CaptureFixture[str]
) -> None:
    (tmp_path / "tasks").mkdir()

    sys.argv = ["ansible-doctor", "-v", str(tmp_path)]
    mocker.patch.object(Generator, "render")

    AnsibleDoctor()

    out, _ = capsys.readouterr()
    assert "Ansible role detected" in out


def test_execute_role_not_detected_exits(
    tmp_path: Any, mocker: MockerFixture
) -> None:
    sys.argv = ["ansible-doctor", str(tmp_path)]
    mocker.patch.object(Generator, "render")

    with pytest.raises(SystemExit) as e:
        AnsibleDoctor()

    assert e.value.code == 1


def test_execute_recursive_over_subdirs(
    tmp_path: Any, mocker: MockerFixture
) -> None:
    role1 = tmp_path / "role1"
    role1.mkdir()
    (role1 / "tasks").mkdir()
    role2 = tmp_path / "role2"
    role2.mkdir()
    (role2 / "tasks").mkdir()

    sys.argv = ["ansible-doctor", "-r", str(tmp_path)]
    mock_render = mocker.patch.object(Generator, "render")

    AnsibleDoctor()

    assert mock_render.call_count == 2
