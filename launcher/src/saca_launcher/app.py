"""Window and entry point of the launcher."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import APP_ID, APP_NAME
from .api import Api
from .i18n import tr
from .paths import data_dir, icon_path, ui_index
from .winui import set_app_id, style_window

BACKGROUND = "#12171b"


def build_url() -> str:
    return ui_index().as_uri()


def selftest() -> int:
    """Start the demo terminal without a window; the result goes to selftest.txt (diagnostics)."""
    import time

    from . import wsl
    from .terminal import PtySession

    result = data_dir() / "selftest.txt"
    result.parent.mkdir(parents=True, exist_ok=True)
    exits: list[tuple[str, int | None]] = []
    distro = wsl.choose_distro(wsl.list_distros(), None) or "?"
    argv = wsl.saca_argv(distro, "~", ("demo",))
    session = PtySession(
        argv,
        wsl.session_env(dict(os.environ), None, None, None),
        30,
        100,
        on_output=lambda sid, text: None,
        on_exit=lambda sid, code: exits.append((sid, code)),
    )
    time.sleep(10)
    lines = [
        f"argv: {argv}",
        f"exit: {exits or 'still running'}",
        f"seconds: {time.monotonic() - session.started:.1f}",
        "output:",
        session.tail or "(none)",
    ]
    session.close()
    result.write_text("\n".join(lines), encoding="utf-8")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="saca-launcher")
    parser.add_argument("--page", choices=["projects", "settings", "setup", "about"])
    parser.add_argument("--debug", action="store_true", help="enable the web inspector")
    parser.add_argument("--selftest", action="store_true", help="start the demo session headless")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)

    if args.selftest:
        return selftest()

    import webview

    set_app_id(APP_ID)
    api = Api()
    api.initial_page = args.page
    window = webview.create_window(
        APP_NAME,
        url=build_url(),
        js_api=api,
        width=1220,
        height=800,
        min_size=(960, 620),
        background_color=BACKGROUND,
    )
    api.attach(window)

    def on_shown() -> None:
        style_window(window, icon_path())

    def on_closing() -> bool:
        if api.open_session_count() > 0:
            keep_going = window.create_confirmation_dialog(
                APP_NAME,
                tr(
                    "Sessions are still running. They are ended when you close the window. "
                    "Continue?",
                    "Es laufen noch Sitzungen. Beim Schließen werden sie beendet. Fortfahren?",
                ),
            )
            if not keep_going:
                return False
        api.shutdown()
        return True

    window.events.shown += on_shown
    window.events.closing += on_closing

    storage = Path(os.environ.get("SACA_WEBVIEW_DIR") or data_dir() / "webview")
    storage.mkdir(parents=True, exist_ok=True)
    webview.start(debug=args.debug, private_mode=False, storage_path=str(storage))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
