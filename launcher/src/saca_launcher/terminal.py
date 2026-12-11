"""Pseudo-terminal sessions (ConPTY via pywinpty) that stream output to the UI."""

from __future__ import annotations

import threading
import time
import uuid
from collections.abc import Callable
from typing import Any

OutputCallback = Callable[[str, str], None]  # (session_id, text)
ExitCallback = Callable[[str, int | None], None]  # (session_id, exit code)


class PtySession:
    """One terminal. Reads in a thread and reports every chunk to the UI."""

    def __init__(
        self,
        argv: list[str],
        env: dict[str, str],
        rows: int,
        cols: int,
        on_output: OutputCallback,
        on_exit: ExitCallback,
        spawn: Callable[..., Any] | None = None,
    ) -> None:
        self.id = uuid.uuid4().hex[:8]
        self._on_output = on_output
        self._on_exit = on_exit
        self._closed = False
        self.tail = ""  # last output, kept for the diagnostics of failed starts
        self.argv = list(argv)
        self.started = time.monotonic()
        if spawn is None:
            from winpty import PtyProcess

            spawn = PtyProcess.spawn
        self._proc = spawn(argv, env=env, dimensions=(rows, cols))
        self._reader = threading.Thread(target=self._read_loop, daemon=True, name=f"pty-{self.id}")
        self._reader.start()

    def _read_loop(self) -> None:
        try:
            while True:
                try:
                    chunk = self._proc.read(65536)  # blocks until output is available
                except EOFError:
                    break
                if chunk:
                    self.tail = (self.tail + chunk)[-3000:]
                    self._on_output(self.id, chunk)
                elif not self._proc.isalive():
                    break
                else:
                    time.sleep(0.01)
        except Exception:
            pass
        finally:
            code = None
            try:
                code = self._proc.exitstatus
            except Exception:
                pass
            self._closed = True
            self._on_exit(self.id, code)

    @property
    def alive(self) -> bool:
        return not self._closed

    def write(self, data: str) -> None:
        if not self._closed:
            try:
                self._proc.write(data)
            except Exception:
                pass

    def resize(self, rows: int, cols: int) -> None:
        if not self._closed and rows > 0 and cols > 0:
            try:
                self._proc.setwinsize(rows, cols)
            except Exception:
                pass

    def close(self) -> None:
        if self._closed:
            return
        try:
            self._proc.terminate(force=True)
        except Exception:
            pass
