# Architektur

Stand: nach Meilenstein 5. Leitidee: eine dünne Terminal-Schicht über `ClaudeSDKClient`. Keine eigene Agent-Schleife, keine eigenen Datei- oder Shell-Tools (Projektauftrag 1).

## Module (`src/saca/`)

| Modul | Aufgabe |
|---|---|
| `cli.py` | Einstieg: Unterbefehle (`add`, `list`, `remove`, `demo`, `version`), Projekt auflösen, Key holen, Vertrauensabfrage, Sandbox-Prüfung, REPL starten |
| `auth.py` | Key finden (Env, `keyring`, Abfrage), Format prüfen, Env für den Agent-Prozess bereinigen, Key aus Texten entfernen, Wächter für `apiKeySource` |
| `config.py` | Konstanten (Modelle, Budget, Netzliste), Umgebungsvariablen (`SACA_MODEL`, `SACA_BUDGET_USD`, `SACA_AUTONOMOUS`, `SACA_GITHUB`, `SACA_ALLOWED_DOMAINS`, `SACA_GIT_NAME/EMAIL`), Projekt-Shortcuts und Vertrauensliste in `~/.config/saca/` (`SACA_CONFIG_DIR` überschreibt) |
| `agent.py` | **SDK-Adapter**: eigene Event-Typen, `translate()` (SDK-Nachricht zu Events), `SdkBackend` (baut `ClaudeAgentOptions`), `Session` (Auth-Wächter, Budget, Fehler ohne Key), Sitzungsliste |
| `permissions.py` | `PermissionManager` (`can_use_tool`, `AskUserQuestion`, Pfadwächter, Sitzungsfreigaben nach Befehlsanfang, Modus „Autonom“), Push- und `gh`-Geländer (`PreToolUse`), `TerminalPrompter`, Vertrauens-Dateiliste |
| `keyboard.py` | Ctrl+C während einer Antwort als Taste lesen (Signaltasten des Terminals aus), damit der Agent-Prozess in derselben Prozessgruppe kein SIGINT bekommt |
| `sandbox.py` | Prüft `bubblewrap` und `socat` (Linux) mit verständlicher Meldung |
| `costs.py` | `CostTracker`: Sitzungsbudget, 80-%-Warnung, Sperre bei 100 %, Modellzeilen für `/cost` |
| `repl.py` | Eingabeschleife (`prompt_toolkit`), Statuszeile mit Balken und Schaltern, Streaming-Ausgabe, Ctrl+C = `interrupt()` |
| `ui.py` | Darstellung (`rich`): Theme, Banner, Tool-Zeilen, Rückfragen, Tabellen, Balken |
| `commands/` | `registry.py` (Dispatch, Kontext) und `builtin.py` (`/help /model /clear /cost /status /budget /compact /resume /autonom /exit`) |
| `demo.py` | Skript-Backend für `saca demo`: echte Oberfläche und Rückfragen, kein Modell, kein Netz |

## Datenfluss
```
Eingabe (repl) -> Session.send -> Backend.send -> SDK/CLI-Prozess
                      |                               |
   Auth-Wächter, Budget, Fehlerfilter        Nachrichten (init, Stream, Tool, Ergebnis)
                      |                               |
Ausgabe (ui) <- Events (TextDelta, ToolCall, Notice, ErrorEvent, TurnEnd) <- translate()
```
Tool-Rückfragen laufen als Callback vom SDK: `can_use_tool` im `PermissionManager`, der über den `Prompter` (Terminal) den Nutzer fragt.

## Adapter und Tests
Alles SDK-Spezifische liegt in `agent.py`. Der Rest kennt nur die eigenen Events. Tests ersetzen das Backend durch `tests/fakes.py` (spielt Events ab) oder durch `DemoBackend`. So braucht kein Test einen Key oder Netz. Zusätzlich konstruieren Tests echte SDK-Typen (`ResultMessage`, `StreamEvent`, `SystemMessage`) und schicken sie durch `translate()`, damit der Fake nicht vom SDK wegdriftet. Die SDK-Optionen (Sandbox, Hooks, Budget) sind per Test abgesichert.

## Anmeldung
1. Key-Reihenfolge: `ANTHROPIC_API_KEY`, `keyring`, Abfrage (nur mit Terminal). Ohne Key kein Start.
2. Für den Agent-Prozess werden `ANTHROPIC_AUTH_TOKEN`, `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CODE_USE_BEDROCK/VERTEX/FOUNDRY/ANTHROPIC_AWS` und `ANTHROPIC_BASE_URL` geleert.
3. Laufzeitwächter: Die `init`-Nachricht enthält `apiKeySource`. Ist der Wert nicht `ANTHROPIC_API_KEY`, bricht `Session` ab, bevor weitere Nachrichten verarbeitet werden. Das SDK dokumentiert keinen Schalter gegen den Login-Fallback, deshalb diese Prüfung.
4. Der Key wird nie geloggt, nie in Fehlertexten gezeigt und ist für Sandbox-Befehle versteckt.

## SDK-Konfiguration
`system_prompt` Preset `claude_code` mit `append` (kurzer Hinweis: Modell, Restbudget, Freigabemodus, Sandbox-Grenzen, Netzliste, GitHub, „nach Änderungen testen, Doku pflegen“), `setting_sources=["project"]` nur nach Vertrauen (sonst `[]`), `include_partial_messages=True`, `permission_mode="default"` (`bypassPermissions` gibt es nicht), `allowed_tools=[]`, `can_use_tool` und `PreToolUse`-Hook, Sandbox strikt (`autoAllowBashIfSandboxed` nur im Modus „Autonom“, `network.allowedDomains`, `filesystem.allowWrite` für den pip-Cache), `max_budget_usd` mit Restbudget, `resume` für `/resume` und Budgetwechsel. Details und Begründungen: `sicherheit.md`, `entscheidungen.md`.

## Kosten
Das Budget zählt über den ganzen Programmlauf (auch über `/clear`). `total_cost_usd` ist je SDK-Client kumuliert: immer den letzten Wert nehmen. Beim Neustart des Clients wird das Bisherige als Segment übernommen. Alles sind Schätzungen, die harte Grenze ist das Workspace-Limit in der Console.

## Startverhalten
`saca` startet im aktuellen Ordner. Pro Ordner gibt es eine Vertrauensabfrage; nur nach Zustimmung werden `CLAUDE.md`, Hooks und Freigaben geladen. Projekt-Shortcuts (`saca add/list/remove/<name>`) starten direkt im Projekt-Root.

## Plattform
Linux, macOS, Windows über WSL2. Unter Linux braucht die Sandbox `bubblewrap` und `socat`.

## Windows-Launcher (`launcher/`)
Eigenständiges Programm (pywebview mit WebView2, xterm.js, pywinpty). Es ist **nur** Fenster und Einrichtung: der Agent läuft weiter in WSL2, weil die Sandbox (bubblewrap) nur unter Linux existiert und der Projektauftrag (3.3) einen Start ohne Sandbox verbietet.
- `wsl.py`: Distributionen erkennen, Umgebung prüfen, Pakete und saca (aus dem mitgelieferten Wheel) in `~/.local/share/saca/venv` installieren, Windows- in WSL-Pfade umrechnen.
- `terminal.py`: startet `wsl.exe ... saca` in einem ConPTY und reicht die Ausgabe an xterm.js weiter.
- `keystore.py`: Schlüsselprofile im Windows-Anmeldeinformationsspeicher. Der Schlüssel geht nur als Umgebungsvariable (`WSLENV`) in die Sitzung, nie in Dateien, nie in die Oberfläche (diese sieht nur die letzten vier Zeichen).
- `api.py`: einzige Brücke zwischen Oberfläche und Python. `store.py`: Einstellungen und Projekte als JSON unter `%APPDATA%\saca-launcher`.
- `updater.py`: fragt `api.github.com/repos/TagBube/Shell-API-Code-Agent/releases` ab (ohne Login, solange das Repo privat ist kommt 404 und die Oberfläche meldet es freundlich), akzeptiert nur Assets `saca-setup-<version>.exe` unter `github.com/TagBube/.../releases/download/`, prüft die SHA-256 (`digest` der API) und startet den Installer; derselbe `AppId` aktualisiert die Installation an Ort und Stelle.
- Das Claude Agent SDK und die CLI sind nicht Teil der Exe, sie kommen beim Einrichten per pip aus PyPI.
- Einrichtung (frisches Windows): WSL-Feature aktivieren (Admin) → Neustart → Ubuntu ohne interaktive Abfrage installieren (`wsl --install -d Ubuntu --no-launch`, `ubuntu.exe install --root`, Benutzer `saca` per `/etc/wsl.conf`, danach `wsl --shutdown`) → Sandbox-Pakete → saca. Der Zustand „Neustart nötig“ steht in den Einstellungen (`reboot_pending`).
- PyInstaller muss `winpty` komplett einsammeln (`OpenConsole.exe`, `winpty-agent.exe`), sonst endet jede Sitzung mit `0xC000013A`. `build.ps1` prüft das; `saca-launcher.exe --selftest` startet die Demo ohne Fenster und schreibt `selftest.txt`.
- Bauen: `launcher/packaging/build.ps1` (PyInstaller, danach Inno Setup). Ausgabe `dist/saca-setup-<version>.exe`, unsigniert (SmartScreen-Warnung).
