"""Window and entry point of the launcher."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import APP_ID, APP_NAME
from .api import Api
from .paths import data_dir, icon_path, ui_index
from .winui import set_app_id, style_window

BACKGROUND = "#12171b"


def build_url() -> str:
    return ui_index().as_uri()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="saca-launcher")
    parser.add_argument("--page", choices=["projects", "settings", "setup", "about"])
    parser.add_argument("--debug", action="store_true", help="enable the web inspector")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)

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
                APP_NAME, "Es laufen noch Sitzungen. Beim Schließen werden sie beendet. Fortfahren?"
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
