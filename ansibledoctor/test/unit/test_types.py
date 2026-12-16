"""Shared type aliases for tests."""

from collections.abc import Callable
from contextlib import _GeneratorContextManager
from typing import TypeAlias

from _pytest.logging import LogCaptureHandler

LogContextManager: TypeAlias = _GeneratorContextManager[LogCaptureHandler, None, None]
LogContextFactory: TypeAlias = Callable[..., LogContextManager]
