import asyncio
import os
import sys

import pytest

from saca.keyboard import InterruptKeys

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="needs a POSIX terminal")


def _lflag(fd):
    import termios

    return termios.tcgetattr(fd)[3]


async def test_ctrl_c_is_read_as_key_and_terminal_is_restored():
    import pty
    import termios

    master, slave = pty.openpty()
    try:
        before = termios.tcgetattr(slave)
        keys = InterruptKeys(slave)
        hits = []
        assert keys.start(lambda: hits.append(1)) is True
        assert not _lflag(slave) & termios.ISIG  # no SIGINT for the process group
        os.write(master, b"abc\x03")
        for _ in range(50):
            if hits:
                break
            await asyncio.sleep(0.01)
        assert hits == [1]
        keys.stop()
        assert termios.tcgetattr(slave) == before
        assert not keys.active
    finally:
        os.close(master)
        os.close(slave)


async def test_paused_reader_ignores_keys():
    import pty

    master, slave = pty.openpty()
    try:
        keys = InterruptKeys(slave)
        hits = []
        keys.start(lambda: hits.append(1))
        with keys.paused():
            os.write(master, b"\x03")
            await asyncio.sleep(0.05)
            assert hits == []
            os.read(slave, 16)  # someone else (prompt_toolkit) consumes the input
        keys.stop()
    finally:
        os.close(master)
        os.close(slave)


async def test_without_terminal_nothing_happens(tmp_path):
    path = tmp_path / "f"
    path.write_text("")
    with open(path) as f:
        keys = InterruptKeys(f.fileno())
        assert keys.start(lambda: None) is False
        keys.stop()  # no error
