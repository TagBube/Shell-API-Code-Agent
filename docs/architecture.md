# Architecture

State: after milestone 5, plus the Windows launcher. Guiding idea: a thin terminal layer over `ClaudeSDKClient`. No agent loop of its own, no file or shell tools of its own.

## Modules (`src/saca/`)

| Module | Purpose |
|---|---|
| `cli.py` | Entry point: subcommands (`add`, `list`, `remove`, `demo`, `version`), resolve project, get key, trust prompt, sandbox check, start the REPL |
| `auth.py` | Find the key (env, `keyring`, prompt), check the format, clean the env for the agent process, strip the key from texts, guard for `apiKeySource` |
| `config.py` | Constants (models, budget, network list), environment variables (`SACA_MODEL`, `SACA_BUDGET_USD`, `SACA_AUTONOMOUS`, `SACA_GITHUB`, `SACA_ALLOWED_DOMAINS`, `SACA_GIT_NAME/EMAIL`), project shortcuts and trust list in `~/.config/saca/` (`SACA_CONFIG_DIR` overrides) |
| `agent.py` | **SDK adapter**: own event types, `translate()` (SDK message to events), `SdkBackend` (builds `ClaudeAgentOptions`), `Session` (auth guard, budget, errors without the key), session list |
| `permissions.py` | `PermissionManager` (`can_use_tool`, `AskUserQuestion`, path guard, session approvals by command beginning, "Autonomous" mode), push and `gh` guard rails (`PreToolUse`), `TerminalPrompter`, trust file list |
| `keyboard.py` | Read Ctrl+C during an answer as a key (terminal signal keys off) so the agent process in the same process group gets no SIGINT |
| `i18n.py` | Interface language: `tr(en, de)`, English default, German with `SACA_LANG=de`. Text for the model (system prompt hint, reasons of denied calls) is always English |
| `sandbox.py` | Checks `bubblewrap` and `socat` (Linux) with a clear message |
| `costs.py` | `CostTracker`: session budget, 80 % warning, block at 100 %, model lines for `/cost` |
| `repl.py` | Input loop (`prompt_toolkit`), status line with bar and switches, streaming output, Ctrl+C = `interrupt()` |
| `ui.py` | Presentation (`rich`): theme, banner, tool lines, questions, tables, bars |
| `commands/` | `registry.py` (dispatch, context) and `builtin.py` (`/help /model /clear /cost /status /budget /compact /resume /autonom /exit`) |
| `demo.py` | Script backend for `saca demo`: real interface and questions, no model, no network |

## Data flow
```
input (repl) -> Session.send -> Backend.send -> SDK/CLI process
                    |                                |
  auth guard, budget, error filter       messages (init, stream, tool, result)
                    |                                |
output (ui) <- events (TextDelta, ToolCall, Notice, ErrorEvent, TurnEnd) <- translate()
```
Tool questions arrive as a callback from the SDK: `can_use_tool` in the `PermissionManager`, which asks the user through the `Prompter` (terminal).

## Adapter and tests
Everything SDK-specific lives in `agent.py`. The rest knows only its own events. Tests replace the backend with `tests/fakes.py` (plays back events) or with `DemoBackend`, so no test needs a key or network. In addition, tests construct real SDK types (`ResultMessage`, `StreamEvent`, `SystemMessage`) and push them through `translate()` so the fake does not drift away from the SDK. The SDK options (sandbox, hooks, budget) are covered by tests.

## Login
1. Key order: `ANTHROPIC_API_KEY`, `keyring`, prompt (only with a terminal). Without a key there is no start.
2. For the agent process `ANTHROPIC_AUTH_TOKEN`, `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CODE_USE_BEDROCK/VERTEX/FOUNDRY/ANTHROPIC_AWS` and `ANTHROPIC_BASE_URL` are cleared.
3. Runtime guard: the `init` message contains `apiKeySource`. If the value is not `ANTHROPIC_API_KEY`, `Session` aborts before processing further messages. The SDK documents no switch against the login fallback, hence this check.
4. The key is never logged, never shown in error texts and is hidden from sandbox commands.

## SDK configuration
`system_prompt` preset `claude_code` with `append` (a short note: model, remaining budget, approval mode, sandbox limits, network list, GitHub, "test after changes, keep docs up to date"), `setting_sources=["project"]` only after trust (otherwise `[]`), `include_partial_messages=True`, `permission_mode="default"` (there is no `bypassPermissions`), `allowed_tools=[]`, `can_use_tool` and a `PreToolUse` hook, strict sandbox (`autoAllowBashIfSandboxed` only in "Autonomous" mode, `network.allowedDomains`, `filesystem.allowWrite` for the pip cache), `max_budget_usd` with the remaining budget, `resume` for `/resume` and budget changes. Details and reasons: [security.md](security.md).

## Costs
The budget counts over the whole program run (also across `/clear`). `total_cost_usd` is cumulative per SDK client: always take the latest value. When the client restarts, what came before is carried over as a segment. Everything is an estimate; the hard limit is the workspace limit in the Console.

## Startup behaviour
`saca` starts in the current folder. There is a trust prompt per folder; only after consent are `CLAUDE.md`, hooks and approvals loaded. Project shortcuts (`saca add/list/remove/<name>`) start directly in the project root.

## Platform
Linux, macOS, Windows through WSL2. On Linux the sandbox needs `bubblewrap` and `socat`.

## Windows launcher (`launcher/`)
A standalone program (pywebview with WebView2, xterm.js, pywinpty). It is **only** the window and the setup: the agent still runs in WSL2, because the sandbox (bubblewrap) exists only on Linux and the project rules forbid starting without a sandbox.
- `wsl.py`: detect distributions, check the environment, install packages and saca (from the bundled wheel) into `~/.local/share/saca/venv`, convert Windows paths to WSL paths.
- `terminal.py`: starts `wsl.exe ... saca` in a ConPTY and passes the output on to xterm.js.
- `keystore.py`: key profiles in the Windows Credential Manager. The key goes into the session only as an environment variable (`WSLENV`), never into files, never into the UI (which sees only the last four characters).
- `api.py`: the only bridge between UI and Python. `store.py`: settings and projects as JSON under `%APPDATA%\saca-launcher` (no secrets).
- `i18n.py` and `ui/i18n.js`: launcher language (English default, German). `lang` is stored in `settings.json`; on first start the user is asked once. Python-side messages use `tr(en, de)`, the UI uses `data-i18n` attributes and `t(key)`. The choice is passed to the terminal agent as `SACA_LANG`.
- `updater.py`: queries `api.github.com/repos/TagBube/Shell-API-Code-Agent/releases` (no login), accepts only assets `saca-setup-<version>.exe` under `github.com/TagBube/.../releases/download/`, verifies the SHA-256 (`digest` of the API) and starts the installer; the same `AppId` updates the installation in place.
- The Claude Agent SDK and the CLI are not part of the exe; they come from PyPI via pip during setup.
- Setup (fresh Windows): enable the WSL feature (admin) → restart → install Ubuntu without an interactive prompt (`wsl --install -d Ubuntu --no-launch`, `ubuntu.exe install --root`, user `saca` via `/etc/wsl.conf`, then `wsl --shutdown`) → sandbox packages → saca. The "restart needed" state is kept in the settings (`reboot_pending`).
- PyInstaller must collect `winpty` completely (`OpenConsole.exe`, `winpty-agent.exe`), otherwise every session ends with `0xC000013A`. `build.ps1` checks this; `saca-launcher.exe --selftest` starts the demo without a window and writes `selftest.txt`.
- Build: `launcher/packaging/build.ps1` (PyInstaller, then Inno Setup). Output `dist/saca-setup-<version>.exe`, unsigned (SmartScreen warning). The installer offers English and German.
