"""Bridge between the web UI and the Python side (exposed to JavaScript by pywebview).

Every public method is callable from JS as `pywebview.api.<name>(...)`. Return values are
JSON. Secrets never leave this module: keys are only handed to the terminal process.
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any

from . import APP_NAME, __version__, github, i18n, keystore, updater, wsl
from .i18n import tr
from .paths import bundled_wheel, data_dir, wheel_version
from .store import MODELS, Store, StoreError
from .terminal import PtySession
from .winui import clipboard_get, clipboard_set

ALLOWED_URL_PREFIXES = (
    "https://code.claude.com/",
    "https://www.anthropic.com/",
    "https://console.anthropic.com/",
    "https://github.com/TagBube/",
    github.FINE_GRAINED_URL,
)
HUES = 6  # number of avatar colours in the UI


class Api:
    def __init__(self, store: Store | None = None) -> None:
        self.initial_page: str | None = None
        self._store = store or Store()
        i18n.set_lang(self._store.settings().get("lang"))
        self._window: Any = None
        self._sessions: dict[str, PtySession] = {}
        self._setup_busy = threading.Lock()
        self._ready = False
        self._update: dict[str, Any] | None = None
        self._updating = False
        self._last_failure: dict[str, Any] | None = None

    # ------------------------------------------------------------ plumbing
    def attach(self, window: Any) -> None:
        self._window = window

    def _emit(self, name: str, payload: Any) -> None:
        if self._window is None:
            return
        try:
            self._window.evaluate_js(
                f"window.sacaEvent && window.sacaEvent({json.dumps(name)}, {json.dumps(payload)})"
            )
        except Exception:
            pass  # window already closing

    def shutdown(self) -> None:
        for session in list(self._sessions.values()):
            session.close()
        self._sessions.clear()

    def open_session_count(self) -> int:
        return sum(1 for s in self._sessions.values() if s.alive)

    # ------------------------------------------------------------ state
    def start_page(self) -> str:
        return self.initial_page or "projects"

    def state(self) -> dict[str, Any]:
        settings = self._store.settings()
        keys = settings.pop("keys")
        active = settings.get("active_key")
        projects = [self._project_view(p) for p in self._store.projects()]
        projects.sort(key=lambda p: (not p["pinned"], -(p["last_opened"] or 0), p["name"].lower()))
        return {
            "version": __version__,
            "app_name": APP_NAME,
            "settings": settings,
            "models": list(MODELS),
            "keys": [{**k, "active": k["id"] == active} for k in keys],
            "projects": projects,
            "wheel_version": wheel_version(bundled_wheel()),
            "data_dir": str(data_dir()),
        }

    def _project_view(self, project: dict[str, Any]) -> dict[str, Any]:
        folder = Path(project["path"])
        exists = folder.is_dir()
        try:
            _, linux_path = wsl.windows_to_wsl_path(project["path"])
            location = "windows" if wsl.is_on_windows_drive(linux_path) else "wsl"
        except wsl.WslError:
            linux_path, location = "", "unsupported"
        return {
            **project,
            "exists": exists,
            "has_claude_md": exists and (folder / "CLAUDE.md").is_file(),
            "wsl_path": linux_path,
            "location": location,
            "hue": sum(map(ord, project["id"])) % HUES,
        }

    # ------------------------------------------------------------ setup
    def setup_check(self) -> dict[str, Any]:
        settings = self._store.settings()
        distros = wsl.list_distros()
        feature_ok = wsl.wsl_works()
        installed = feature_ok
        marker = settings.get("reboot_pending")
        if feature_ok and marker == "wsl":
            self._store.update_settings({"reboot_pending": False})
            marker = False
        pending = marker == "wsl" and not feature_ok
        usable = wsl.usable_distros(distros)
        distro = wsl.choose_distro(distros, settings.get("distro"))
        wheel_ver = wheel_version(bundled_wheel())
        if marker == "distro" and distro and wsl.login_user(distro) == wsl.DEFAULT_USER:
            self._store.update_settings({"reboot_pending": False})
            marker = False
        env: dict[str, Any] | None = None
        env_error = ""
        if distro and marker != "distro":
            try:
                env = wsl.check_environment(distro)
            except wsl.WslError as exc:
                env_error = str(exc)

        items: list[dict[str, Any]] = []

        def item(
            item_id: str,
            title: str,
            ok: bool,
            detail: str,
            action: str | None = None,
            optional: bool = False,
        ):
            items.append(
                {
                    "id": item_id,
                    "title": title,
                    "status": "ok" if ok else "todo",
                    "detail": detail,
                    "action": None if ok else action,
                    "optional": optional,
                }
            )

        if pending:
            wsl_detail = tr(
                "Installed. Windows has to restart once, then setup continues here.",
                "Installiert. Windows muss einmal neu starten, danach geht es hier weiter.",
            )
            wsl_action = "reboot"
        elif feature_ok:
            wsl_detail = tr("ready", "bereit")
            wsl_action = None
        else:
            wsl_detail = tr(
                "WSL2 is missing. Installing it needs administrator rights and a restart.",
                "WSL2 fehlt. Die Installation braucht Administratorrechte und einen Neustart.",
            )
            wsl_action = "wsl_install"
        item(
            "wsl",
            tr("WSL2 is installed", "WSL2 ist installiert"),
            feature_ok,
            wsl_detail,
            wsl_action,
        )
        if feature_ok or distro:
            if marker == "distro" and distro:
                item(
                    "distro",
                    tr("Linux distribution", "Linux-Distribution"),
                    False,
                    tr(
                        "Ubuntu is installed. Windows has to restart once more.",
                        "Ubuntu ist installiert. Windows muss noch einmal neu starten.",
                    ),
                    "reboot",
                )
                distro = None  # the later steps would run as the wrong user
            else:
                item(
                    "distro",
                    tr("Linux distribution", "Linux-Distribution"),
                    bool(distro),
                    distro
                    or tr(
                        "Ubuntu will be downloaded and set up (a few minutes).",
                        "Ubuntu wird heruntergeladen und eingerichtet (einige Minuten).",
                    ),
                    "distro_install",
                )
        if env is not None:
            packages_ok = (
                env["python_ok"] and env["venv"] and env["bwrap"] and env["socat"] and env["git"]
            )
            missing = []
            if not env["python_ok"]:
                missing.append("Python 3.10+")
            if not env["venv"]:
                missing.append("python3-venv")
            if not env["bwrap"]:
                missing.append(tr("bubblewrap (sandbox)", "bubblewrap (Sandbox)"))
            if not env["socat"]:
                missing.append("socat")
            if not env["git"]:
                missing.append("git")
            item(
                "packages",
                tr("Sandbox and Python", "Sandbox und Python"),
                packages_ok,
                tr(
                    f"Python {env['python']}, sandbox active",
                    f"Python {env['python']}, Sandbox aktiv",
                )
                if packages_ok
                else tr("Missing: ", "Es fehlt: ") + ", ".join(missing),
                "packages" if env["apt"] else None,
            )
            tools = env.get("tools_missing", [])
            item(
                "tools",
                tr("Tools for tests (optional)", "Werkzeuge für Tests (optional)"),
                not tools,
                tr("curl, gh, python3-tk present", "curl, gh, python3-tk vorhanden")
                if not tools
                else tr("Missing: ", "Fehlt: ")
                + ", ".join(tools)
                + tr(". For tests and pull requests.", ". Für Tests und Pull Requests."),
                "packages" if env["apt"] and packages_ok else None,
                optional=True,
            )
            installed_ver = env["saca"]
            saca_ok = bool(installed_ver) and (wheel_ver is None or installed_ver == wheel_ver)
            if not installed_ver:
                detail = tr("not installed yet", "noch nicht installiert")
            elif saca_ok:
                detail = tr(f"Version {installed_ver}", f"Version {installed_ver}")
            else:
                detail = tr(
                    f"Update from {installed_ver} to {wheel_ver}",
                    f"Update von {installed_ver} auf {wheel_ver}",
                )
            item(
                "saca",
                tr("saca in the Linux part", "saca im Linux-Teil"),
                saca_ok,
                detail,
                "saca" if wheel_ver else None,
            )
        elif distro:
            item(
                "packages",
                tr("Sandbox and Python", "Sandbox und Python"),
                False,
                env_error or tr("cannot be checked", "nicht prüfbar"),
                None,
            )

        ready = all(i["status"] == "ok" or i.get("optional") for i in items) and bool(items)
        self._ready = ready
        if distro and distro != settings.get("distro"):
            self._store.update_settings({"distro": distro})
        return {
            "wsl_installed": installed,
            "distros": [d["name"] for d in usable],
            "distro": distro,
            "items": items,
            "ready": ready,
            "has_key": bool(self._store.settings()["keys"]),
            "wheel_version": wheel_ver,
        }

    def set_distro(self, name: str) -> dict[str, Any]:
        self._store.update_settings({"distro": name})
        return self.setup_check()

    def setup_run(self, step: str) -> dict[str, Any]:
        if step not in ("wsl_install", "distro_install", "packages", "saca"):
            return {"started": False, "error": tr("Unknown step.", "Unbekannter Schritt.")}
        if not self._setup_busy.acquire(blocking=False):
            return {
                "started": False,
                "error": tr("A step is already running.", "Es läuft bereits ein Schritt."),
            }
        threading.Thread(target=self._setup_worker, args=(step,), daemon=True).start()
        return {"started": True}

    def _log(self, step: str, line: str) -> None:
        self._emit("setup_log", {"step": step, "line": line})

    def _setup_worker(self, step: str) -> None:
        ok = False
        try:
            distro = wsl.choose_distro(wsl.list_distros(), self._store.settings().get("distro"))
            if step == "wsl_install":
                ok = self._install_wsl()
            elif step == "distro_install":
                ok = self._install_distro()
            elif step == "packages" and distro:
                self._log(
                    step,
                    tr(
                        "Installing packages (this can take a few minutes) …",
                        "Installiere Pakete (das kann einige Minuten dauern) …",
                    ),
                )
                code = wsl.stream_script(
                    distro, wsl.PACKAGES_SCRIPT, lambda line: self._log(step, line), user="root"
                )
                ok = code == 0
            elif step == "saca" and distro:
                wheel = bundled_wheel()
                if wheel is None:
                    self._log(
                        step,
                        tr(
                            "The bundled saca package was not found.",
                            "Das mitgelieferte saca-Paket wurde nicht gefunden.",
                        ),
                    )
                else:
                    _, linux_wheel = wsl.windows_to_wsl_path(str(wheel))
                    self._log(step, tr(f"Installing {wheel.name} …", f"Installiere {wheel.name} …"))
                    code = wsl.stream_script(
                        distro,
                        wsl.install_saca_script(linux_wheel),
                        lambda line: self._log(step, line),
                    )
                    ok = code == 0
            else:
                self._log(
                    step,
                    tr("No Linux distribution available.", "Keine Linux-Distribution verfügbar."),
                )
        except Exception as exc:  # report instead of dying silently in a thread
            self._log(step, tr("Error: ", "Fehler: ") + f"{type(exc).__name__}: {exc}")
        finally:
            self._setup_busy.release()
            self._emit("setup_done", {"step": step, "ok": ok})

    def _install_wsl(self) -> bool:
        """Enable the WSL feature (needs admin). A reboot is required afterwards."""
        step = "wsl_install"
        self._log(
            step,
            tr(
                "Enabling WSL with administrator rights. Confirm the Windows prompt …",
                "Aktiviere WSL mit Administratorrechten. Bestätige die Windows-Rückfrage …",
            ),
        )
        command = (
            "$p = Start-Process wsl.exe -ArgumentList '--install','--no-distribution' "
            "-Verb RunAs -Wait -PassThru; exit $p.ExitCode"
        )
        try:
            proc = subprocess.run(
                ["powershell.exe", "-NoProfile", "-Command", command],
                capture_output=True,
                creationflags=wsl.CREATE_NO_WINDOW,
                timeout=1800,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            self._log(
                step,
                tr(
                    f"The installation could not be completed: {exc}",
                    f"Die Installation konnte nicht abgeschlossen werden: {exc}",
                ),
            )
            return False
        if proc.returncode not in (0, 3010):
            self._log(
                step,
                tr(
                    f"The installation was cancelled (code {proc.returncode}).",
                    f"Die Installation wurde abgebrochen (Code {proc.returncode}).",
                ),
            )
            return False
        if wsl.wsl_works():
            self._log(
                step,
                tr(
                    "WSL is already active, no restart needed.",
                    "WSL ist bereits aktiv, kein Neustart nötig.",
                ),
            )
            return True
        self._store.update_settings({"reboot_pending": "wsl"})
        self._log(
            step,
            tr(
                "Done. Windows has to restart once now.",
                "Fertig. Windows muss jetzt einmal neu starten.",
            ),
        )
        return True

    def _install_distro(self) -> bool:
        """Install Ubuntu without the interactive first-run and create a normal user."""
        step = "distro_install"
        emit = lambda line: self._log(step, line)  # noqa: E731
        emit(
            tr(
                "Downloading Ubuntu (this can take a few minutes) …",
                "Lade Ubuntu herunter (das kann einige Minuten dauern) …",
            )
        )
        code = wsl.stream_command(["--install", "-d", wsl.DISTRO_APP, "--no-launch"], emit)
        if code != 0:
            emit(
                tr(
                    f"The download failed (code {code}).",
                    f"Der Download ist fehlgeschlagen (Code {code}).",
                )
            )
            return False
        emit(tr("Setting up Ubuntu …", "Richte Ubuntu ein …"))
        if not wsl.register_distro(emit):
            emit(
                tr(
                    "Ubuntu could not be set up. Open Ubuntu once from the Start menu.",
                    "Ubuntu ließ sich nicht einrichten. Öffne Ubuntu einmal über das Startmenü.",
                )
            )
            return False
        distro = wsl.choose_distro(wsl.list_distros(), None)
        if not distro:
            emit(tr("Ubuntu was not found.", "Ubuntu wurde nicht gefunden."))
            return False
        code = wsl.stream_script(distro, wsl.FIRST_USER_SCRIPT, emit, user="root")
        if code != 0:
            return False
        wsl.shutdown()  # a changed default user only applies after the VM restarted
        user = wsl.login_user(distro)
        if user != wsl.DEFAULT_USER:
            emit(
                tr(
                    f"The default user is still '{user or '?'}'. Windows has to restart.",
                    f"Der Standardbenutzer ist noch '{user or '?'}'. Windows muss neu starten.",
                )
            )
            self._store.update_settings({"reboot_pending": "distro"})
            return True
        self._store.update_settings({"reboot_pending": False})
        emit(tr("Ubuntu is ready.", "Ubuntu ist bereit."))
        return True

    def restart_windows(self) -> bool:
        try:
            subprocess.run(
                [
                    "shutdown.exe",
                    "/r",
                    "/t",
                    "30",
                    "/c",
                    tr("Restart for the WSL setup", "Neustart für die WSL-Einrichtung"),
                ],
                check=True,
                creationflags=wsl.CREATE_NO_WINDOW,
            )
        except (OSError, subprocess.CalledProcessError):
            return False
        return True

    # ------------------------------------------------------------ settings and keys
    def settings_update(self, changes: dict[str, Any]) -> dict[str, Any]:
        if changes.get("github") and github.get_token() is None:
            return {"ok": False, "error": tr("Connect GitHub first.", "Zuerst GitHub verbinden.")}
        try:
            self._store.update_settings(changes)
            if "lang" in changes:
                i18n.set_lang(self._store.settings().get("lang"))
            return {"ok": True, **self.state()}
        except StoreError as exc:
            return {"ok": False, "error": str(exc)}

    def key_add(self, name: str, key: str) -> dict[str, Any]:
        try:
            profile = keystore.create_profile(name, key)
        except keystore.KeyError_ as exc:
            return {"ok": False, "error": str(exc)}
        settings = self._store.settings()
        keys = [*settings["keys"], profile]
        active = settings["active_key"] or profile["id"]
        self._store.save_keys(keys, active)
        return {"ok": True, **self.state()}

    def key_activate(self, key_id: str) -> dict[str, Any]:
        settings = self._store.settings()
        if key_id in {k["id"] for k in settings["keys"]}:
            self._store.save_keys(settings["keys"], key_id)
        return self.state()

    def key_remove(self, key_id: str) -> dict[str, Any]:
        settings = self._store.settings()
        keystore.delete_key(key_id)
        keys = [k for k in settings["keys"] if k["id"] != key_id]
        active = settings["active_key"]
        if active == key_id:
            active = keys[0]["id"] if keys else None
        self._store.save_keys(keys, active)
        return self.state()

    # ------------------------------------------------------------ GitHub (3.3b)
    def _github_connected(self, token: str) -> dict[str, Any]:
        try:
            info = github.user_info(token)
            login = info["login"]
            github.save_token(token)
        except github.GithubError as exc:
            return {"ok": False, "error": str(exc)}
        # gho_ = OAuth token of the GitHub CLI: access to all repositories of the account.
        kind = "cli" if token.startswith("gho_") else "token"
        self._store.update_settings(
            {"github_login": login, "github_kind": kind, "github_id": info.get("id")}
        )
        return {"ok": True, **self.state()}

    def github_status(self) -> dict[str, Any]:
        return {
            "connected": github.get_token() is not None,
            "login": self._store.settings().get("github_login"),
            "cli": github.find_gh() is not None,
        }

    def github_from_cli(self) -> dict[str, Any]:
        """Take over the login of the GitHub CLI on Windows."""
        gh = github.find_gh()
        if gh is None:
            return {
                "ok": False,
                "error": tr(
                    "The GitHub CLI (gh) is not installed.",
                    "Die GitHub-CLI (gh) ist nicht installiert.",
                ),
            }
        token = github.token_from_cli(gh)
        if token is None:
            return {
                "ok": False,
                "need_login": True,
                "error": tr(
                    "The GitHub CLI is not logged in. Use “Log in to GitHub” first.",
                    "Die GitHub-CLI ist nicht angemeldet. Erst „Bei GitHub anmelden“.",
                ),
            }
        return self._github_connected(token)

    def github_cli_login(self) -> dict[str, Any]:
        """Log in with the GitHub CLI and take the login over as soon as it is done.
        Already logged in: connect right away. Otherwise the result arrives as event
        `github_done` when the console window closes."""
        gh = github.find_gh()
        if gh is None:
            return {"ok": False, "error": "Die GitHub-CLI (gh) ist nicht installiert."}
        token = github.token_from_cli(gh)
        if token is not None:
            return {**self._github_connected(token), "done": True}
        try:
            proc = github.open_cli_login(gh)
        except OSError:
            return {"ok": False, "error": "Die GitHub-CLI konnte nicht gestartet werden."}
        threading.Thread(target=self._github_login_worker, args=(gh, proc), daemon=True).start()
        return {"ok": True, "done": False}

    def _github_login_worker(self, gh: str, proc: Any) -> None:
        try:
            proc.wait(timeout=900)
        except Exception:
            pass  # window left open: try anyway
        token = github.token_from_cli(gh)
        if token is None:
            result: dict[str, Any] = {
                "ok": False,
                "error": "Die Anmeldung bei GitHub wurde nicht abgeschlossen.",
            }
        else:
            result = self._github_connected(token)
        self._emit("github_done", result)

    def github_set_token(self, token: str) -> dict[str, Any]:
        token = (token or "").strip()
        if not github.is_valid_token(token):
            return {
                "ok": False,
                "error": tr(
                    "That is not a valid GitHub token (github_pat_… or ghp_…).",
                    "Das ist kein gültiges GitHub-Token (github_pat_… oder ghp_…).",
                ),
            }
        return self._github_connected(token)

    def github_disconnect(self) -> dict[str, Any]:
        github.delete_token()
        self._store.update_settings({"github": False, "github_login": None, "github_kind": None})
        return self.state()

    # ------------------------------------------------------------ projects
    def project_pick(self) -> dict[str, Any]:
        import webview

        if self._window is None:
            return {"ok": False, "error": "Kein Fenster."}
        chosen = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        if not chosen:
            return {"ok": False, "cancelled": True}
        return self.project_add(chosen[0])

    def project_add(self, path: str, name: str | None = None) -> dict[str, Any]:
        try:
            wsl.windows_to_wsl_path(path)
            project = self._store.add_project(path, name)
        except (StoreError, wsl.WslError) as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "project_id": project["id"], **self.state()}

    def project_rename(self, project_id: str, name: str) -> dict[str, Any]:
        try:
            self._store.rename_project(project_id, name)
        except StoreError as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, **self.state()}

    def project_pin(self, project_id: str, pinned: bool) -> dict[str, Any]:
        try:
            self._store.pin_project(project_id, pinned)
        except StoreError:
            pass
        return self.state()

    def project_remove(self, project_id: str) -> dict[str, Any]:
        try:
            self._store.remove_project(project_id)
        except StoreError:
            pass
        return self.state()

    def project_reveal(self, project_id: str) -> None:
        project = self._store.get_project(project_id)
        if project and Path(project["path"]).is_dir():
            os.startfile(project["path"])  # type: ignore[attr-defined]  # Windows only

    # ------------------------------------------------------------ terminal sessions
    def session_start(
        self, project_id: str | None, rows: int, cols: int, kind: str = "saca"
    ) -> dict[str, Any]:
        settings = self._store.settings()
        distro = wsl.choose_distro(wsl.list_distros(), settings.get("distro"))
        if not distro or not self._ready:
            return {"ok": False, "error": "setup_required"}
        if not wsl.saca_installed(distro):
            self._ready = False
            return {"ok": False, "error": "setup_required"}
        title = "Demo"
        wsl_cwd = "~"
        extra: tuple[str, ...] = ("demo",) if kind == "demo" else ()
        if kind != "demo":
            project = self._store.get_project(project_id or "")
            if not project or not Path(project["path"]).is_dir():
                return {
                    "ok": False,
                    "error": tr(
                        "The project folder no longer exists.",
                        "Der Projektordner existiert nicht mehr.",
                    ),
                }
            try:
                unc_distro, wsl_cwd = wsl.windows_to_wsl_path(project["path"])
            except wsl.WslError as exc:
                return {"ok": False, "error": str(exc)}
            distro = unc_distro or distro
            title = project["name"]
            self._store.touch_project(project["id"])

        key = None
        if kind != "demo" and settings.get("active_key"):
            key = keystore.get_key(settings["active_key"])
            if key is None:
                return {
                    "ok": False,
                    "error": tr(
                        "The stored key can no longer be read. "
                        "Please add it again in the settings.",
                        "Der gespeicherte Schlüssel ist nicht mehr lesbar. "
                        "Bitte in den Einstellungen neu hinterlegen.",
                    ),
                }
        gh_token = None
        if kind != "demo" and settings.get("github"):
            gh_token = github.get_token()
            if gh_token is None:
                return {
                    "ok": False,
                    "error": tr(
                        "The GitHub token can no longer be read. "
                        "Please reconnect GitHub in the settings.",
                        "Das GitHub-Token ist nicht mehr lesbar. "
                        "Bitte GitHub in den Einstellungen neu verbinden.",
                    ),
                }
        env = wsl.session_env(
            dict(os.environ),
            key,
            settings.get("model"),
            settings.get("budget"),
            autonomous=kind != "demo" and bool(settings.get("autonomous")),
            github_token=gh_token,
            allowed_domains=settings.get("allowed_domains") or "",
            lang=settings.get("lang") or i18n.get_lang(),
            git_identity=(
                settings["github_login"],
                github.noreply_email(settings["github_login"], settings.get("github_id")),
            )
            if gh_token and settings.get("github_login")
            else None,
        )
        argv = wsl.saca_argv(distro, wsl_cwd, extra)
        session = PtySession(
            argv,
            env,
            max(rows, 5),
            max(cols, 20),
            on_output=lambda sid, text: self._emit("term", {"id": sid, "data": text}),
            on_exit=self._session_exit,
        )
        self._sessions[session.id] = session
        return {"ok": True, "session_id": session.id, "title": title}

    def _session_exit(self, sid: str, code: int | None) -> None:
        session = self._sessions.get(sid)
        if session is not None:
            elapsed = time.monotonic() - session.started
            if elapsed < 30 and code:
                self._last_failure = {
                    "code": code,
                    "hex": f"0x{code & 0xFFFFFFFF:08X}",
                    "seconds": round(elapsed, 1),
                    "argv": [
                        "<Projektordner>" if prev == "--cd" else a
                        for prev, a in zip(["", *session.argv], session.argv, strict=False)
                    ],
                    "output": session.tail[-1500:],
                }
        self._emit("term_exit", {"id": sid, "code": code})

    def session_input(self, session_id: str, data: str) -> None:
        session = self._sessions.get(session_id)
        if session:
            session.write(data)

    def session_resize(self, session_id: str, rows: int, cols: int) -> None:
        session = self._sessions.get(session_id)
        if session:
            session.resize(rows, cols)

    def session_close(self, session_id: str) -> None:
        session = self._sessions.pop(session_id, None)
        if session:
            session.close()

    # ------------------------------------------------------------ utilities
    def clipboard_read(self) -> str:
        return clipboard_get()

    def clipboard_write(self, text: str) -> bool:
        return clipboard_set(text)

    # ------------------------------------------------------------ updates
    def update_check(self) -> dict[str, Any]:
        try:
            result = updater.check(__version__)
        except updater.UpdateError as exc:
            return {"ok": False, "error": str(exc)}
        self._update = result["update"]
        return {"ok": True, "current": __version__, "update": self._update}

    def update_install(self) -> dict[str, Any]:
        info = self._update
        if not info:
            return {
                "ok": False,
                "error": tr("No update selected.", "Es ist kein Update ausgewählt."),
            }
        if self._updating:
            return {
                "ok": False,
                "error": tr("The download is already running.", "Der Download läuft bereits."),
            }
        self._updating = True
        threading.Thread(target=self._update_worker, args=(info,), daemon=True).start()
        return {"ok": True}

    def _update_worker(self, info: dict[str, Any]) -> None:
        try:
            dest = data_dir() / "updates" / info["name"]
            updater.download(
                info["url"],
                dest,
                info.get("sha256"),
                progress=lambda done, total: self._emit(
                    "update_progress", {"done": done, "total": total}
                ),
            )
            self.shutdown()
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0
            )
            subprocess.Popen([str(dest)], creationflags=flags, close_fds=True)  # noqa: S603
            self._emit("update_ready", {})
            if self._window is not None:
                self._window.destroy()
        except updater.UpdateError as exc:
            self._emit("update_failed", {"error": str(exc)})
        except OSError:
            self._emit(
                "update_failed",
                {
                    "error": tr(
                        "The installer could not be started.",
                        "Der Installer konnte nicht gestartet werden.",
                    )
                },
            )
        finally:
            self._updating = False

    def open_url(self, url: str) -> bool:
        if url.startswith(ALLOWED_URL_PREFIXES):
            webbrowser.open(url)
            return True
        return False

    def open_data_dir(self) -> None:
        folder = data_dir()
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(str(folder))  # type: ignore[attr-defined]

    def diagnostics(self) -> str:
        """Plain text for bug reports. Contains no keys and no project paths."""
        lines = [
            f"{APP_NAME} Launcher {__version__}",
            f"saca package in the launcher: {wheel_version(bundled_wheel())}",
            f"Windows: {platform.platform()}",
            f"Python: {platform.python_version()}",
            f"Open sessions: {self.open_session_count()}",
        ]
        try:
            check = self.setup_check()
            lines.append(f"WSL distribution: {check['distro']}")
            for entry in check["items"]:
                lines.append(f"- {entry['title']}: {entry['status']} ({entry['detail']})")
        except Exception as exc:
            lines.append(f"Check failed: {type(exc).__name__}")
        fail = self._last_failure
        if fail:
            lines.append(
                f"Last session exit: code {fail['code']} ({fail['hex']}), {fail['seconds']} s"
            )
            lines.append("Command: " + " ".join(fail["argv"]))
            lines.append("Output: " + (fail["output"].strip() or "(none)"))
        try:
            code, out = wsl._run(["--version"], timeout=15)
            lines.append(
                "wsl --version: " + " | ".join(out.split()[:12])
                if code == 0
                else f"wsl --version: Code {code}"
            )
        except Exception:
            pass
        return "\n".join(lines)
