"""Pytest conftest fixtures."""

import os
import sys
from collections.abc import Generator

import pytest

from ansibledoctor.utils import Singleton


@pytest.fixture(autouse=True)
def reset_singletons() -> None:
    Singleton._instances = {}


@pytest.fixture(autouse=True)
def reset_os_environment() -> None:
    os.environ.clear()


@pytest.fixture(autouse=True)
def reset_sys_argv() -> None:
    sys.argv = ["ansible-doctor"]


@pytest.fixture(autouse=True)
def reset_cwd() -> Generator[None]:
    cwd = os.getcwd()
    yield
    os.chdir(cwd)
