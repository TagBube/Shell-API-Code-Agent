"""WSL2 integration: detection, environment checks, installation of saca inside a distro and the
command line for a terminal session.

The agent always runs inside WSL2 (Linux sandbox). Nothing of Anthropic's SDK or CLI is bundled
with the launcher: pip installs the SDK inside WSL from PyPI.
"""

from __future__ import annotations

import re
import shlex
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import PureWindowsPath
from typing import Any

from .i18n import tr

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
SACA_VENV = "$HOME/.local/share/saca/venv"
SESSION_ENV_NAMES = (
    "ANTHROPIC_API_KEY",
    "SACA_MODEL",
    "SACA_BUDGET_USD",
    "SACA_AUTONOMOUS",
    "SACA_GITHUB",
    "SACA_ALLOWED_DOMAINS",
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "SACA_GIT_NAME",
    "SACA_GIT_EMAIL",
    "SACA_LANG",
)
_IGNORED_DISTROS = ("docker-desktop", "rancher-desktop")


class WslError(Exception):
    pass


# ---------------------------------------------------------------- low level
def decode(data: bytes) -> str:
    """wsl.exe's own messages are UTF-16, output of Linux programs is UTF-8."""
    if b"\x00" in data:
        return data.decode("utf-16-le", errors="replace").replace("﻿", "")
    return data.decode("utf-8", errors="replace")


def wsl_exe() -> str | None:
    return shutil.which("wsl.exe") or shutil.which("wsl")


def _run(args: list[str], input_text: str | None = None, timeout: float = 60) -> tuple[int, str]:
    exe = wsl_exe()
    if exe is None:
        raise WslError("WSL ist nicht installiert.")
    try:
        proc = subprocess.run(
            [exe, *args],
            input=input_text.encode("utf-8") if input_text is not None else None,
            capture_output=True,
            timeout=timeout,
            creationflags=CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired as exc:
        raise WslError(
            tr("A WSL command timed out.", "Zeitüberschreitung bei einem WSL-Befehl.")
        ) from exc
    return proc.returncode, decode(proc.stdout) + decode(proc.stderr)


# ---------------------------------------------------------------- distros
def wsl_works() -> bool:
    """True when the WSL feature is active (a reboot after enabling it is done)."""
    if wsl_exe() is None:
        return False
    try:
        code, _ = _run(["--status"], timeout=20)
    except WslError:
        return False
    return code == 0


DISTRO_APP = "Ubuntu"
DEFAULT_USER = "saca"

# Runs as root inside a fresh distro: creates a normal user and makes it the default.
FIRST_USER_SCRIPT = f"""set -e
id -u {DEFAULT_USER} >/dev/null 2>&1 || useradd -m -s /bin/bash {DEFAULT_USER}
passwd -d {DEFAULT_USER} >/dev/null 2>&1 || true
printf '[user]\\ndefault={DEFAULT_USER}\\n' > /etc/wsl.conf
echo "User {DEFAULT_USER} is set up."
"""


def parse_distro_list(text: str) -> list[dict[str, Any]]:
    """Parse `wsl -l -v` (works for localized headers: the first line is skipped)."""
    distros: list[dict[str, Any]] = []
    for line in text.splitlines()[1:]:
        if not line.strip():
            continue
        default = line.lstrip().startswith("*")
        parts = line.replace("*", " ", 1).split()
        if len(parts) < 3 or not parts[-1].isdigit():
            continue
        distros.append(
            {
                "name": " ".join(parts[:-2]),
                "state": parts[-2],
                "version": int(parts[-1]),
                "default": default,
            }
        )
    return distros


def list_distros() -> list[dict[str, Any]]:
    if wsl_exe() is None:
        return []
    try:
        code, out = _run(["-l", "-v"], timeout=20)
    except WslError:
        return []
    return parse_distro_list(out) if code == 0 else []


def usable_distros(distros: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        d
        for d in distros
        if d["version"] == 2 and not d["name"].lower().startswith(_IGNORED_DISTROS)
    ]


def choose_distro(distros: list[dict[str, Any]], saved: str | None) -> str | None:
    usable = usable_distros(distros)
    names = [d["name"] for d in usable]
    if saved in names:
        return saved
    default = next((d["name"] for d in usable if d["default"]), None)
    if default:
        return default
    preferred = next((n for n in names if n.lower().startswith(("ubuntu", "debian"))), None)
    return preferred or (names[0] if names else None)


# ---------------------------------------------------------------- scripts inside a distro
def run_script(
    distro: str, script: str, user: str | None = None, timeout: float = 60
) -> tuple[int, str]:
    args = ["-d", distro, *(["-u", user] if user else []), "--", "bash", "-s"]
    return _run(args, input_text=script, timeout=timeout)


def stream_script(
    distro: str, script: str, on_line: Callable[[str], None], user: str | None = None
) -> int:
    """Run a script and report output lines as they arrive. Returns the exit code."""
    exe = wsl_exe()
    if exe is None:
        raise WslError("WSL ist nicht installiert.")
    args = [exe, "-d", distro, *(["-u", user] if user else []), "--", "bash", "-s"]
    proc = subprocess.Popen(
        args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=CREATE_NO_WINDOW,
    )
    assert proc.stdin is not None and proc.stdout is not None
    proc.stdin.write(script.encode("utf-8"))
    proc.stdin.close()
    for raw in proc.stdout:
        on_line(decode(raw).rstrip("\r\n"))
    return proc.wait()


ENV_SCRIPT = r"""
PY=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null)
echo "python=$PY"
if python3 -c 'import venv, ensurepip' 2>/dev/null; then echo "venv=1"; else echo "venv=0"; fi
if command -v bwrap >/dev/null 2>&1; then echo "bwrap=1"; else echo "bwrap=0"; fi
if bwrap --ro-bind / / --unshare-net --dev /dev true >/dev/null 2>&1; then
  echo "bwrap_ok=1"
else
  echo "bwrap_ok=0"
fi
if command -v socat >/dev/null 2>&1; then echo "socat=1"; else echo "socat=0"; fi
if command -v git >/dev/null 2>&1; then echo "git=1"; else echo "git=0"; fi
T=""
command -v curl >/dev/null 2>&1 || T="$T curl"
command -v gh >/dev/null 2>&1 || T="$T gh"
python3 -c 'import tkinter' 2>/dev/null || T="$T python3-tk"
echo "tools_missing=$T"
if command -v apt-get >/dev/null 2>&1; then echo "apt=1"; else echo "apt=0"; fi
S="$HOME/.local/share/saca/venv/bin/saca"
if [ -x "$S" ]; then echo "saca=$("$S" version 2>/dev/null)"; else echo "saca="; fi
""".strip()


def parse_report(text: str) -> dict[str, str]:
    report: dict[str, str] = {}
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        if sep and re.fullmatch(r"[a-z_]+", key.strip()):
            report[key.strip()] = value.strip()
    return report


def python_ok(version: str) -> bool:
    match = re.fullmatch(r"(\d+)\.(\d+)", version or "")
    return bool(match) and (int(match.group(1)), int(match.group(2))) >= (3, 10)


def check_environment(distro: str) -> dict[str, Any]:
    code, out = run_script(distro, ENV_SCRIPT, timeout=60)
    if code != 0 and "python=" not in out:
        raise WslError(
            tr(
                "The distribution could not be checked.",
                "Die Distribution konnte nicht geprüft werden.",
            )
        )
    r = parse_report(out)
    return {
        "python": r.get("python", ""),
        "python_ok": python_ok(r.get("python", "")),
        "venv": r.get("venv") == "1",
        "bwrap": r.get("bwrap") == "1" and r.get("bwrap_ok") == "1",
        "bwrap_installed": r.get("bwrap") == "1",
        "socat": r.get("socat") == "1",
        "git": r.get("git") == "1",
        "tools_missing": r.get("tools_missing", "").split(),
        "apt": r.get("apt") == "1",
        "saca": r.get("saca", ""),
    }


PACKAGES_SCRIPT = r"""
set -e
if ! command -v apt-get >/dev/null 2>&1; then
  echo "No apt-based distribution. Please install python3, venv, bubblewrap and socat manually."
  exit 3
fi
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y python3 python3-venv python3-pip bubblewrap socat git
# Optional for the agent: Tk (importable for logic tests), curl, GitHub CLI for pull requests.
# No xvfb: the sandbox blocks Unix sockets, so no X display works inside it (realtest 14.12.).
apt-get install -y python3-tk curl || echo "Test tools missing (optional)."
apt-get install -y gh || echo "GitHub CLI (gh) not available (optional)."
echo "Packages installed."
""".strip()


def install_saca_script(wheel_wsl_path: str) -> str:
    wheel = shlex.quote(wheel_wsl_path)
    return f"""
set -e
VENV="{SACA_VENV}"
mkdir -p "$HOME/.local/share/saca"
if [ ! -x "$VENV/bin/python" ]; then python3 -m venv "$VENV"; fi
"$VENV/bin/pip" install --upgrade --disable-pip-version-check {wheel}
"$VENV/bin/saca" version
""".strip()


# ---------------------------------------------------------------- paths
def windows_to_wsl_path(path: str) -> tuple[str | None, str]:
    """Return (distro or None, linux path). UNC paths into a distro carry the distro name."""
    text = str(path)
    unc = re.match(r"^\\\\(?:wsl\$|wsl\.localhost)\\([^\\]+)(\\.*)?$", text, re.IGNORECASE)
    if unc:
        rest = (unc.group(2) or "\\").replace("\\", "/")
        return unc.group(1), rest
    win = PureWindowsPath(text)
    drive = win.drive
    if re.fullmatch(r"[A-Za-z]:", drive or ""):
        tail = "/".join(win.parts[1:])
        return None, f"/mnt/{drive[0].lower()}" + (f"/{tail}" if tail else "")
    raise WslError(
        tr(
            "This path is not on a drive and cannot be opened in WSL.",
            "Dieser Pfad liegt nicht auf einem Laufwerk und kann in WSL nicht geöffnet werden.",
        )
    )


def is_on_windows_drive(wsl_path: str) -> bool:
    return wsl_path.startswith("/mnt/")


# ---------------------------------------------------------------- sessions
def saca_argv(distro: str, wsl_cwd: str, extra_args: tuple[str, ...] = ()) -> list[str]:
    exe = wsl_exe() or "wsl.exe"
    args = "".join(" " + shlex.quote(a) for a in extra_args)
    command = f'export TERM=xterm-256color COLORTERM=truecolor; exec "{SACA_VENV}/bin/saca"{args}'
    return [exe, "-d", distro, "--cd", wsl_cwd, "--", "bash", "-c", command]


def session_env(
    base: dict[str, str],
    key: str | None,
    model: str | None,
    budget: float | None,
    *,
    autonomous: bool = False,
    github_token: str | None = None,
    allowed_domains: str = "",
    git_identity: tuple[str, str] | None = None,
    lang: str | None = None,
) -> dict[str, str]:
    """Environment for the terminal process. WSLENV forwards the names into the distro, so the
    key and the GitHub token exist only in this process and in the agent inside WSL, never in a
    file. A GitHub token from the Windows environment is never forwarded on its own."""
    env = {k: v for k, v in base.items() if k not in SESSION_ENV_NAMES}
    forwarded = []
    if key:
        env["ANTHROPIC_API_KEY"] = key
        forwarded.append("ANTHROPIC_API_KEY")
    if model:
        env["SACA_MODEL"] = model
        forwarded.append("SACA_MODEL")
    if budget:
        env["SACA_BUDGET_USD"] = str(budget)
        forwarded.append("SACA_BUDGET_USD")
    if autonomous:
        env["SACA_AUTONOMOUS"] = "1"
        forwarded.append("SACA_AUTONOMOUS")
    if github_token:
        env["SACA_GITHUB"] = "1"
        env["GH_TOKEN"] = github_token
        forwarded += ["SACA_GITHUB", "GH_TOKEN"]
    if allowed_domains:
        env["SACA_ALLOWED_DOMAINS"] = allowed_domains
        forwarded.append("SACA_ALLOWED_DOMAINS")
    if git_identity:
        env["SACA_GIT_NAME"], env["SACA_GIT_EMAIL"] = git_identity
        forwarded += ["SACA_GIT_NAME", "SACA_GIT_EMAIL"]
    if lang in ("en", "de"):
        env["SACA_LANG"] = lang
        forwarded.append("SACA_LANG")
    existing = [n for n in env.get("WSLENV", "").split(":") if n and n not in SESSION_ENV_NAMES]
    env["WSLENV"] = ":".join([*existing, *forwarded])
    return env


def stream_command(args: list[str], on_line: Callable[[str], None]) -> int:
    """Run `wsl.exe <args>` and report its (UTF-16) output line by line."""
    exe = wsl_exe()
    if exe is None:
        raise WslError("WSL ist nicht installiert.")
    proc = subprocess.run(
        [exe, *args], capture_output=True, timeout=1800, creationflags=CREATE_NO_WINDOW
    )
    for line in (decode(proc.stdout) + decode(proc.stderr)).splitlines():
        if line.strip():
            on_line(line.rstrip())
    return proc.returncode


def register_distro(on_line: Callable[[str], None]) -> bool:
    """Complete the installation of the downloaded Ubuntu app without asking for a user."""
    for launcher in ("ubuntu.exe", "ubuntu2404.exe", "ubuntu2204.exe", "ubuntu"):
        path = shutil.which(launcher)
        if not path:
            continue
        try:
            proc = subprocess.run(
                [path, "install", "--root"],
                capture_output=True,
                timeout=900,
                creationflags=CREATE_NO_WINDOW,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        for line in (decode(proc.stdout) + decode(proc.stderr)).splitlines():
            if line.strip():
                on_line(line.rstrip())
        if proc.returncode == 0 or choose_distro(list_distros(), None):
            return True
    return bool(choose_distro(list_distros(), None))


def shutdown() -> None:
    """Stop the WSL VM completely (needed for a changed default user in /etc/wsl.conf)."""
    try:
        _run(["--shutdown"], timeout=60)
    except WslError:
        pass


def login_user(distro: str) -> str:
    try:
        code, out = _run(["-d", distro, "--", "whoami"], timeout=60)
    except WslError:
        return ""
    return out.strip().splitlines()[-1].strip() if code == 0 and out.strip() else ""


def saca_installed(distro: str) -> bool:
    try:
        code, _ = run_script(distro, f'test -x "{SACA_VENV}/bin/saca"', timeout=60)
    except WslError:
        return False
    return code == 0


def terminate(distro: str) -> None:
    try:
        _run(["--terminate", distro], timeout=30)
    except WslError:
        pass
