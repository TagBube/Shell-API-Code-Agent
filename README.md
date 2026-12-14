<p align="center"><img src="assets/logo.svg" alt="saca – Shell API Code Agent" width="420"></p>

# Shell API Code Agent (`saca`)

**English** · [Deutsch](README.de.md)

A terminal interface for the Claude Agent SDK, running on your own API key.

> **Unofficial project, not developed or endorsed by Anthropic.**
> `saca` is a working name (Shell API Code Agent) and may still change.

> **Status: version 0.3.0, the first public release.** The protection layers (sandbox, key protection, network allowlist, "Autonomous" mode, GitHub access and its guard rails) passed a test with a real API key on 14 Dec 2026 with version 0.2.5. Version 0.3.0 adds the English translation, which has so far been checked with automated tests and the demo only. The project is young, so please try it with a test folder and a small budget first.
>
> **Language:** the interface is English by default. The Windows launcher asks on first start whether you prefer English or German and passes the choice to the terminal agent. Without the launcher set `SACA_LANG=de` for German.

<p align="center"><img src="docs/img/en/projects.png" alt="Project overview in the launcher" width="780"></p>

You open a project folder, `CLAUDE.md` is read, and you work interactively with the model. Answers and tool calls appear live, and the spend is always visible. Changes and commands are asked about first, or you switch on "Autonomous" mode: then the agent creates files and folders in the project folder on its own, tests its changes, keeps the docs up to date and, if you wish, works with GitHub (commit, push to feature branches, pull requests).

## Everything stays local
- `saca` and the launcher run on your computer. There is **no project server and no telemetry**.
- **API keys and GitHub tokens are never written to files, logs or session files by saca.** Keys you add in the launcher live only in the Windows Credential Manager; the terminal agent reads `ANTHROPIC_API_KEY` or your system keyring and stores a key there only if you ask it to. A key reaches the agent as an environment variable for the running session only.
- Settings and the project list are plain JSON files in your user folder without secrets.
- Network traffic: your prompts, the files the agent reads and command output go to the Anthropic API under **your** key. The launcher talks to GitHub only for the optional update check and, if you enable it, for the agent's GitHub access.
- The Claude Agent SDK and the CLI it ships are third-party components (see [Terms](#terms)). What they do on their own is governed by their terms.

The full wording is in the [LICENSE](LICENSE) notes and in [docs/security.md](docs/security.md).

## Windows: installer (recommended)
Download `saca-setup-<version>.exe` from the [Releases](https://github.com/TagBube/Shell-API-Code-Agent/releases) and run it. It installs per user, without administrator rights. Windows shows a SmartScreen warning ("More info", "Run anyway") because the installer is not signed.

On first start the assistant checks what is missing and sets it up with one click per step: WSL2 (with Ubuntu if you have none yet; this needs administrator rights and a restart), Python, `git`, the sandbox (`bubblewrap`, `socat`) and `saca` itself. Optional tools for tests and pull requests (`curl`, `gh`, `python3-tk`) can be added. Afterwards you add your API key in the settings and add projects.

| Setup | Terminal |
|---|---|
| <img src="docs/img/en/setup.png" alt="Setup assistant"> | <img src="docs/img/en/terminal.png" alt="Terminal tab"> |

What the launcher does:
- **Projects:** add, rename, pin and search folders. `CLAUDE.md` is detected. Every session opens as a tab.
- **Settings:** several API keys as profiles (Windows Credential Manager, never in files), language, model, budget, font size, WSL distribution.
- **Way of working:** "Work autonomously" switch (no questions inside the project folder, sandbox stays on) and extra allowed domains for the sandbox.
- **GitHub:** connect through the GitHub CLI ("Take over from GitHub CLI", "Log in to GitHub") or with a token. With access on, the agent commits, pushes to feature branches and opens pull requests. If no git identity is set up in WSL it commits as your GitHub account (`…@users.noreply.github.com`).
- **Updates:** "Check for updates" uses the GitHub releases of this repo and installs through the same installer.

<p align="center"><img src="docs/img/en/settings.png" alt="Settings" width="780"></p>

For security the agent still runs in a Linux sandbox under WSL2; the launcher is the window and the setup. Technical overview: [docs/architecture.md](docs/architecture.md).

## Requirements (without the launcher)
- Python 3.10 or newer
- your **own** Anthropic API key (no claude.ai login, no subscription limits) and an account with API credit
- Linux or macOS. On Windows only through **WSL2**.
- On Linux/WSL2: `bubblewrap` and `socat` for the sandbox
  (`sudo apt-get install bubblewrap socat`)

## Installation and first start (Linux, macOS, WSL2 by hand)
From a release:
```bash
pipx install https://github.com/TagBube/Shell-API-Code-Agent/releases/download/v0.3.0/saca-0.3.0-py3-none-any.whl
```

Or from source:
```bash
git clone https://github.com/TagBube/Shell-API-Code-Agent.git && cd Shell-API-Code-Agent
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
saca demo        # try the interface without a key (script, no network)
cd /path/to/your/project
saca             # real start
```
On Windows run everything inside WSL2. When you open a folder for the first time, `saca` asks whether you trust it. Only then are `CLAUDE.md` and project settings loaded.

**Project shortcuts**
```bash
saca add myproject ~/code/project   # register (without a path: current folder)
saca myproject                      # starts directly in the project root
saca list                           # all projects
saca remove myproject
```

## API key
Create the key in the [Anthropic Console](https://console.anthropic.com/). Order at startup:
1. environment variable `ANTHROPIC_API_KEY`
2. system keyring (`keyring`)
3. prompt at startup (optionally saved to the keyring)

Without a valid key the program does not start. It never falls back to an existing claude.ai login: `saca` checks at session start that the key is being used and aborts otherwise. The key does not appear in logs, error messages or session files and is invisible to the agent's shell commands. Everyone uses their own key.

## Commands
Commands are typed in the terminal agent.

| Command | Function |
|---|---|
| `/help` | show commands |
| `/model [sonnet\|opus\|haiku]` | show or switch the model |
| `/clear` | new conversation (the budget keeps running) |
| `/cost` | spend per model and estimate |
| `/status` | folder, model, login, budget, approval mode, GitHub access |
| `/budget [usd]` | show or set the session budget |
| `/compact [hints]` | condense the context |
| `/resume [number]` | continue an earlier session of this folder |
| `/autonomous [on\|off]` | work without questions inside the project folder (sandbox stays on; `/autonom` and `an\|aus` still work) |
| `/exit` | quit |

`Ctrl+C` cancels the running answer without ending the program; the next input continues normally. The status line shows model and budget and whether "autonom" and "github" are active.

**What the agent is told:** model, remaining budget, approval mode, sandbox limits and allowed domains. It is supposed to test after changes (in a venv, with time limits for commands that may hang) and keep docs and `CHANGELOG.md` up to date.

**Limit:** there is no display in the sandbox, not even a virtual one (`xvfb`), because Unix sockets are blocked. The agent tests GUI logic without a window; screenshots and click tests are up to you.

## Costs
Billing runs through your own key. The default model is `claude-sonnet-5-5`. The session budget (default $2) warns at 80 % and blocks further requests at 100 %. The bar in the status line shows the state. **All figures are client-side estimates** and can deviate or be exceeded. The binding limit is the spend limit of your workspace in the Console. Keep automatic credit top-up switched off there; `saca` never triggers it.

## Security
- **Sandbox:** shell commands run confined. Without an available sandbox `saca` does not start.
- **Questions:** by default every change and command asks: allow once, for this session, or refuse (with a reason). "For this session" applies to the beginning of a shell command (e.g. all `pytest …`) and to all file changes for file tools.
- **"Autonomous" mode** (switch, off by default): shell commands and file changes inside the project folder run without asking. The sandbox stays on; paths outside and web requests still ask.
- **Project folder:** file access outside the folder always asks.
- **Network:** shell commands reach only allowed domains (pip, npm, with GitHub access also GitHub; extend with `SACA_ALLOWED_DOMAINS` or in the settings).
- **`git push`** is blocked without GitHub access. With access it is allowed, but never as a force push, never to delete remote branches and never straight to `main`/`master`.
- **GitHub CLI:** even with access, `gh pr merge` (you decide on merging), `gh repo delete` and changing or deleting branches and branch protection through `gh api` are blocked.
- **Token:** with GitHub access `GH_TOKEN` is visible to the agent's shell commands (needed for the push). Use a fine-grained token for selected repos only and protect `main` with a branch rule on GitHub as well; the blocks in `saca` are an additional safeguard, not a guarantee.

What the sandbox does **not** protect: it covers shell commands only. Anyone who says "yes" without thinking allows the action. Read the questions, especially in folders you do not know. Details: [docs/security.md](docs/security.md).

## Privacy
Your inputs, files read and command output are sent to the Anthropic API. The SDK stores earlier sessions locally. `saca` itself writes no history file of your inputs. See also [Everything stays local](#everything-stays-local).

## Terms
Use is subject to Anthropic's [Commercial Terms](https://www.anthropic.com/legal/commercial-terms) and Usage Policy. You need an Anthropic account with API access. The Claude Agent SDK and the CLI it ships are not part of this repo; they are installed as a dependency and are subject to their own terms.

## License and contributing
Own code under the MIT licence (see [LICENSE](LICENSE), including notes on local operation and keys); third-party components of the launcher: [launcher/THIRD_PARTY.md](launcher/THIRD_PARTY.md). Build the installer yourself with `launcher/packaging/build.ps1` (Windows, Python, Inno Setup). Please make changes through a feature branch and a pull request with review, small commits with a prefix (`feat:`, `fix:`, `docs:`, `test:`, `chore:`). Development: `pip install -e ".[dev]"`, then `pytest` and `ruff check .`. Report security issues as described in [SECURITY.md](SECURITY.md).

## Credits and guidelines
`saca` is an independent project and is not affiliated with Anthropic. It uses the Claude Agent SDK and runs on each person's own API key. Powered by Claude.

Naming, design and use follow these Anthropic sources:
- [Branding guidelines of the Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview#branding-guidelines): own name and own design, no "Claude Code", no imitated look; "Powered by Claude" is allowed as an addition
- [Commercial Terms](https://www.anthropic.com/legal/commercial-terms) and [Credit Terms](https://www.anthropic.com/legal/credit-terms)
- [Usage Policy](https://www.anthropic.com/legal/aup)
- [Claude Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)

Claude is a trademark of Anthropic.

## Environment variables
| Variable | Effect |
|---|---|
| `SACA_LANG` | interface language: `en` (default) or `de` (set by the launcher) |
| `SACA_MODEL` | start model (`sonnet`, `opus`, `haiku`) |
| `SACA_BUDGET_USD` | session budget |
| `SACA_AUTONOMOUS=1` | start in "Autonomous" mode |
| `SACA_GITHUB=1` and `GH_TOKEN` | GitHub access for the agent (both needed) |
| `SACA_ALLOWED_DOMAINS` | more domains for the sandbox, comma separated |
| `SACA_GIT_NAME`, `SACA_GIT_EMAIL` | git identity for the agent's commits if none is configured (the launcher sets them from the GitHub account) |
