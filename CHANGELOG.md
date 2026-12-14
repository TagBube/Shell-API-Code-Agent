# Changelog

Older entries were originally written in German and are translated here.

## [Unreleased]

## [0.3.0] - 2026-12-14
First public release (not marked as a pre-release).
- feat: complete English translation. The terminal agent (prompts, messages, commands, demo, CLI help) is English by default; `SACA_LANG=de` switches it to German. The launcher in English and German: it asks on first start, can be changed under Settings › Language, passes the choice on to the agent and its installer offers both languages
- feat: command `/autonomous [on|off]` (the old `/autonom [an|aus]` keeps working); `y` is accepted next to `j` in prompts
- change: the hint appended to the system prompt and the reasons of denied tool calls are English now, with the instruction to answer in the language the user writes in
- docs: English README as default view (`README.md`), German version in `README.de.md`; new notes on local operation and keys in the README and the LICENSE (no telemetry, no keys in files)
- docs: only essential files stay in the repository (README, LICENSE, SECURITY, CHANGELOG, `docs/security*.md`, `docs/architecture.md`); the internal project brief, decision log, real-test log and release drafts are no longer tracked
- docs: `SECURITY.md` points to GitHub's private vulnerability reporting

## [0.2.5] - 2026-12-14
- fix: the `gh` guard rails did not take effect in the real test (`gh pr merge` and deleting a branch via `gh api` got through to GitHub). Detection now checks the command text instead of single tokens and also recognises `gh -R o/r pr merge`, `GH_PAGER=cat gh …`, `timeout 30 gh …`, `bash -c "gh …"` and `-X delete`
- feat: with GitHub access and no git identity of its own in WSL, the agent commits as the GitHub account (login and `…@users.noreply.github.com`), because `.git/config` is read-only in the sandbox

## [0.2.4] - 2026-12-14
- fix: removed the hint about `xvfb-run`: in the sandbox every X display, even a virtual one, hangs because Unix sockets are blocked. The model tests GUI logic without a window; `xvfb` is no longer installed
- feat: GitHub guard rails also for the GitHub CLI: `gh pr merge`, `gh repo delete`, changing/deleting branches via `gh api`, creating `main`/`master` via the API and changing branch protection are blocked
- feat: note to the model: create new repositories with `gh repo create --private --add-readme` so `main` exists; open pull requests against the default branch

## [0.2.3] - 2026-12-14
- fix: Ctrl+C during an answer also ended the agent process (same process group), after which every input failed with `CLIConnectionError: Cannot write to terminated process`. During an answer saca now reads Ctrl+C as a key (terminal signal keys off) and interrupts via `interrupt()`
- fix: if the agent process has ended anyway, saca reconnects on the next input and continues the conversation
- feat: note to the model: limit hanging commands (servers, GUI, network) with `timeout` and end background processes in the same command

## [0.2.2] - 2026-12-14
- fix: the sandbox network list is now strict (`strictAllowlist`): in the real test `example.com` was reachable despite the list, because unknown hosts went into the approval flow and "Autonomous" let them through
- fix: the CLI's `CLAUDE_CODE_MESSAGING_TOKEN` is hidden from sandbox commands
- feat: the launcher shows whether GitHub is connected through the CLI login (all repositories) or an own token

## [0.2.1] - 2026-12-14
- fix: switches in the settings were far too wide (label column)
- fix: "Log in to GitHub" takes over the CLI login automatically afterwards; if the CLI is already logged in, it connects right away
- feat: optional setup step "Tools for tests" (xvfb, curl, gh, python3-tk), does not block the setup
- feat: note to the model: GUI tests and screenshots via `xvfb-run` in the same command, `git init` if there is no repository, new GitHub repository only after asking

## [0.2.0] - 2026-12-14
- feat: "Allow for this session" applies to the beginning of shell commands (e.g. all `pytest …`), file tools share one approval. Commands with `$(…)`, backticks or wrappers (`bash -c`, `sudo` …) are never remembered
- feat: "Autonomous" mode (`/autonom an|aus`, `SACA_AUTONOMOUS=1`, switch in the launcher): no questions inside the project folder, sandbox stays strict, outside paths and `WebFetch` still ask
- feat: network list for the sandbox (pip, npm, optionally GitHub, extendable with `SACA_ALLOWED_DOMAINS`) and writable pip cache `~/.cache/saca/pip`
- feat: note to the model (model, remaining budget, approval mode, sandbox limits, test and keep docs up to date)
- feat: GitHub access (`SACA_GITHUB=1` + `GH_TOKEN`, launcher: "Take over from GitHub CLI", "Log in to GitHub", enter token): push to feature branches allowed; force push, deleting remote branches and push to `main`/`master` stay blocked
- feat: `/status` and the status line show approval mode and GitHub access
- feat: launcher setup additionally installs `git` (required) as well as `python3-tk` and `gh` (optional)

## [0.1.3] - 2026-12-11
- fix: the packaged exe did not start a terminal session (exit code `0xC000013A`) because `OpenConsole.exe` and `winpty-agent.exe` of pywinpty were missing from the package. The build now includes them and checks the package; new self test `saca-launcher.exe --selftest` (writes `selftest.txt` in the settings folder)
- fix: if the process ended before the UI knew the session ID, the terminal stayed empty with no message; the end is now delivered afterwards
- feat: diagnostics for sessions that end immediately (exit code, output, `wsl --version`); "Copy diagnostics" button in the end banner; one silent second start attempt in case WSL is still booting

## [0.1.2] - 2026-12-11
- fix: demo and sessions ended immediately when `saca` was installed under a different Linux user than the later default user. After the Ubuntu installation WSL is now fully restarted (`wsl --shutdown`) and the user is checked; if that does not help, the assistant shows "Restart now". Before every session it is checked that `saca` exists in the distribution
- feat: the restart dialog appears automatically after enabling WSL; the end banner shows the exit code

## [0.1.1] - 2026-12-11
- fix: launcher setup on a fresh Windows: WSL feature, restart ("Restart now" button) and Ubuntu installation are separate steps; after the restart setup continues at the distribution instead of showing "Install WSL" again. Ubuntu is set up without an interactive user prompt (user `saca`)

## [0.1.0] - 2026-12-11
- feat: launcher: updater in the settings (looks for `saca-setup-<version>.exe` on the GitHub releases page, downloads only from there, verifies the SHA-256 checksum if GitHub provides it, starts the installer); credits for the TagBube organisation in the About tab
- feat: Windows launcher (`launcher/`): own window with project overview, settings with API key profiles (Windows Credential Manager), setup assistant for WSL2 and terminal tabs; installer `saca-setup-<version>.exe` (Inno Setup, per user)
- feat: start model and budget via `SACA_MODEL` and `SACA_BUDGET_USD`
- chore: version 0.1.0
- feat: `/compact` and `/resume`, README as specified (milestone 5)
- fix: without a terminal no key or trust prompt, but a clear error message
- feat: commands `/help /model /clear /cost /status /budget /exit` with a suggestion for typos (milestone 4)
- feat: session budget (default $2) with a warning at 80 %, block at 100 % and a progress bar in the status line
- feat: `saca demo`: try the interface without an API key (script, no network)
- feat: permission layer with questions, path guard, `AskUserQuestion`, `git push` hook, sandbox options and trust prompt with a file list (milestone 3)
- feat: key resolution (env, keyring, prompt), env cleaning and check of `apiKeySource` (milestone 2)
- feat: SDK adapter with a fake backend for tests, streaming REPL, calm interface (`ui.py`)
- feat: project shortcuts (`saca add/list/remove/<name>`) and a trust prompt per folder
- chore: repository scaffold created (milestone 1)
