# Security

[Deutsch](security.de.md)

Status: 0.3.0 (14 Dec 2026). All protection layers are covered by tests (fake backend) and were confirmed once with a real key (see below).

## Layers
| Layer | Protection | Limit |
|---|---|---|
| Sandbox (`bubblewrap`/`socat` on Linux) | Shell commands run confined. `failIfUnavailable=True`, `allowUnsandboxedCommands=False` | Covers shell commands only |
| `can_use_tool` (`permissions.py`) | Nothing is pre-approved (`allowed_tools=[]`). Every change asks: once / for the session / refuse with a reason. In "Autonomous" mode the question inside the project folder is skipped | If the user says yes carelessly, or "Autonomous" is on, it is allowed |
| Path guard | File tools outside the project folder always ask, with no remembering for the session. Symlinks are resolved | Only for tools with a path argument |
| `git push` hook | Without GitHub access: blocks every `git push` (also `git -C x push`, in chains, in `sh -c "..."`). With access: blocks force pushes (`-f`, `--force*`, `+ref`), deleting (`--delete`, `-d`, `:ref`, `--prune`), `--mirror`, `--all`, pushes to `main`/`master` (also via the current branch) and nested pushes | Best effort. The real boundary for `main` is branch protection on GitHub and a token limited to selected repos |
| `gh` guard rails | With GitHub access: blocks `gh pr merge`, `gh repo delete`, `gh api` with DELETE/PATCH on `git/refs`, creating `refs/heads/main`/`master` through the API, any change to `…/protection` | Best effort (e.g. not when hidden in `bash -c`). The token itself can do more; the real boundary is token permissions and branch protection on GitHub |
| Network allowlist | `sandbox.network.allowedDomains` with `strictAllowlist: true`: pip, npm, GitHub with GitHub access, plus your own entries; everything else is refused without a prompt | Applies to shell commands; `WebFetch` runs outside the sandbox and therefore always asks |
| Trust prompt | `CLAUDE.md`, hooks and approvals of a folder are loaded only after consent | Remembered per folder |
| Key protection | The key and `CLAUDE_CODE_MESSAGING_TOKEN` are hidden from sandbox commands via `credentials.envVars` (`deny`), stripped from error texts and never written to files | The agent process itself knows the key |
| GitHub token | Passed to the agent as `GH_TOKEN` only when the switch is on, otherwise `GH_TOKEN`/`GITHUB_TOKEN` are cleared. git reads it through a credential helper from the environment, no file. GitHub tokens are stripped from error texts | Visible to sandbox commands (intended, otherwise no push). Hence a fine-grained token for selected repos only |
| Login guard | Abort if `apiKeySource` is not `ANTHROPIC_API_KEY` | See `architecture.md` |

Further decisions:
- `autoAllowBashIfSandboxed`: off in "Ask" mode, on in "Autonomous" mode. `failIfUnavailable` and `allowUnsandboxedCommands=False` apply in both modes.
- "Allow for this session" applies to the beginning of a `Bash` command (`pytest`, `git status`, `python -m pytest`). For chains (`&&`, `;`, `|`) every part must be approved. Commands with `$(…)`, backticks or wrappers (`bash -c`, `eval`, `sudo`, `env`, `xargs` …) are never remembered. File tools share one approval. Outside the project nothing is remembered.
- `bypassPermissions` is not offered (`permission_mode="default"`, covered by a test).

## Local operation and secrets
- There is no project server and no telemetry in `saca` or the launcher.
- API keys and GitHub tokens are never written to files, logs or session files by saca. The launcher keeps keys you add only in the Windows Credential Manager. The terminal agent reads `ANTHROPIC_API_KEY` or the system keyring and stores a key there only on request.
- Settings and the project list (`settings.json`, `projects.json`) contain no secrets.
- The Claude Agent SDK and the CLI it ships are third-party components with their own terms. This document describes what `saca` does, not what those components do on their own.

## Launcher
- API keys live only in the Windows Credential Manager and are passed to WSL as an environment variable per session. They appear neither in files, nor in the web UI, nor in the diagnostics text.
- External links open only for a fixed list of Anthropic and project addresses.
- The GitHub token lives in the Windows Credential Manager (`saca-launcher` / `github-token`). Only the login name is stored. A `GH_TOKEN` from the Windows environment is never passed on to WSL by itself.
- The exe is not signed; check the source before running it.

## Checked with a real key (14 Dec 2026, 0.2.5)
Key invisible in the sandbox, strict network allowlist (`403`), push guard rails (`main`, force, delete), `gh` guard rails (merge, delete branch via API, with dummy targets), Ctrl+C without a crash.

## Known gaps
- Other file access of the sandbox (e.g. reading `~/.ssh`) is not restricted. Possible hardening: `sandbox.filesystem.denyRead`. Open whether it is wanted.
- `GH_TOKEN` is visible in plain text to sandbox commands. `credentials.envVars` with `mask` would show only a placeholder but requires TLS termination in the proxy; whether git push over HTTPS works with it is not documented. Until tested: a fine-grained token for selected repos only.
- The pip cache `~/.cache/saca/pip` is writable for sandbox commands (`filesystem.allowWrite`).
