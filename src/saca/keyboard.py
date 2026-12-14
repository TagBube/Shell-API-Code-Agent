"""Ctrl+C while an answer streams.

The SDK starts the agent process in saca's process group. A terminal Ctrl+C sends SIGINT to the
whole foreground group, so it would kill the agent process too (realtest 14.12.2026:
"Cannot write to terminated process"). While a turn runs, saca therefore turns off the
terminal's signal keys (ISIG) and line mode, reads the keys itself and maps Ctrl+C to
`interrupt()`. Prompts during a turn (permission questions) pause the reader.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import sys
from collections.abc import Callable, Iterator
from typing import Any

try:
    import termios
except ImportError:  # not on Windows; saca runs on Linux/macOS/WSL2
    termios = None  # type: ignore[assignment]

CTRL_C = b"\x03"


class InterruptKeys:
    def __init__(self, fd: int | None = None) -> None:
        self._fd = sys.stdin.fileno() if fd is None else fd
        self._saved: list[Any] | None = None
        self._on_interrupt: Callable[[], None] | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._reading = False

    @property
    def active(self) -> bool:
        return self._saved is not None

    def _usable(self) -> bool:
        if termios is None:
            return False
        try:
            return os.isatty(self._fd)
        except OSError:
            return False

    def start(self, on_interrupt: Callable[[], None]) -> bool:
        """Begin reading keys. Returns False if there is no terminal (SIGINT stays in use)."""
        if self.active or not self._usable():
            return False
        try:
            saved = termios.tcgetattr(self._fd)
            raw = termios.tcgetattr(self._fd)
            raw[3] &= ~(termios.ISIG | termios.ICANON | termios.ECHO)
            raw[6][termios.VMIN] = 1
            raw[6][termios.VTIME] = 0
            termios.tcsetattr(self._fd, termios.TCSANOW, raw)
        except (termios.error, OSError):
            return False
        self._saved = saved
        self._on_interrupt = on_interrupt
        self._loop = asyncio.get_running_loop()
        self._add_reader()
        return True

    def stop(self) -> None:
        if not self.active:
            return
        self._remove_reader()
        with contextlib.suppress(termios.error, OSError):
            termios.tcsetattr(self._fd, termios.TCSANOW, self._saved)
        self._saved = None
        self._on_interrupt = None

    @contextlib.contextmanager
    def paused(self) -> Iterator[None]:
        """Let another reader (prompt_toolkit) use the terminal for a moment."""
        was_reading = self._reading
        self._remove_reader()
        try:
            yield
        finally:
            if was_reading and self.active:
                self._add_reader()

    def _add_reader(self) -> None:
        if self._loop is not None and not self._reading:
            self._loop.add_reader(self._fd, self._on_readable)
            self._reading = True

    def _remove_reader(self) -> None:
        if self._loop is not None and self._reading:
            self._loop.remove_reader(self._fd)
            self._reading = False

    def _on_readable(self) -> None:
        try:
            data = os.read(self._fd, 1024)
        except OSError:
            return
        # Other keys typed during an answer are dropped on purpose.
        if CTRL_C in data and self._on_interrupt is not None:
            self._on_interrupt()
