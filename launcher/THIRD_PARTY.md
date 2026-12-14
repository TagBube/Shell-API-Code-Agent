# Third-party components in the launcher

| Component | Licence | Note |
| --- | --- | --- |
| xterm.js 5.5.0 (+ addon-fit, addon-web-links) | MIT | Terminal display, licence text in `ui/vendor/LICENSE-xterm.txt` |
| pywebview | BSD-3-Clause | Window with WebView2 |
| pywinpty | MIT | Windows pseudo terminal (ConPTY) |
| keyring | MIT | Windows Credential Manager |
| Python / PyInstaller | PSF / GPL with bootloader exception | Runtime of the exe |

The Claude Agent SDK and the Claude CLI are **not** included. They are installed during setup
in the Linux environment (WSL2) with pip from PyPI and are subject to Anthropic's Commercial Terms.
Unofficial project, not by Anthropic.
