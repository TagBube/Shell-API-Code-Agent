# Sicherheit

Stand: 0.3.0 (14.12.2026). Alle Schutzschichten sind per Test (Fake-Backend) abgesichert, aber noch nicht mit echtem Key bestätigt.

## Schichten
| Schicht | Schutz | Grenze |
|---|---|---|
| Sandbox (`bubblewrap`/`socat` unter Linux) | Shell-Befehle laufen eingesperrt. `failIfUnavailable=True`, `allowUnsandboxedCommands=False` | Gilt nur für Shell-Befehle |
| `can_use_tool` (`permissions.py`) | Nichts ist vorab erlaubt (`allowed_tools=[]`). Jede Änderung fragt: einmal / Sitzung / ablehnen mit Begründung. Im Modus „Autonom“ entfällt die Frage im Projektordner | Fragt der Nutzer unbedacht ja oder ist „Autonom“ an, ist es erlaubt |
| Pfadwächter | Datei-Tools außerhalb des Projektordners fragen immer, ohne Merken für die Sitzung. Symlinks werden aufgelöst | Nur für Tools mit Pfad-Argument |
| `git push`-Hook | Ohne GitHub-Zugang: blockiert jeden `git push` (auch `git -C x push`, in Ketten, in `sh -c "..."`). Mit Zugang: blockiert Force-Push (`-f`, `--force*`, `+ref`), Löschen (`--delete`, `-d`, `:ref`, `--prune`), `--mirror`, `--all`, Push auf `main`/`master` (auch über den aktuellen Branch) und verschachtelte Pushes | Best effort. Echte Grenze für `main`: Branch-Schutz auf GitHub und ein Token nur für ausgewählte Repos |
| `gh`-Geländer | Mit GitHub-Zugang: blockiert `gh pr merge`, `gh repo delete`, `gh api` mit DELETE/PATCH auf `git/refs`, Anlegen von `refs/heads/main`/`master` per API, jede Änderung an `…/protection` | Best effort (z. B. nicht in `bash -c` versteckt). Der Token selbst kann mehr; echte Grenze: Token-Rechte und Branch-Schutz auf GitHub |
| Netzliste | `sandbox.network.allowedDomains` mit `strictAllowlist: true`: pip, npm, mit GitHub-Zugang GitHub, plus eigene Einträge; alles andere wird ohne Rückfrage abgelehnt | Gilt für Shell-Befehle; `WebFetch` läuft außerhalb der Sandbox und fragt deshalb immer |
| Vertrauensabfrage | `CLAUDE.md`, Hooks und Freigaben eines Ordners werden erst nach Zustimmung geladen | Pro Ordner gemerkt |
| Key-Schutz | Key und `CLAUDE_CODE_MESSAGING_TOKEN` per `credentials.envVars` (`deny`) vor Sandbox-Befehlen versteckt, aus Fehlertexten entfernt, nie in Dateien | Der Agent-Prozess selbst kennt den Key |
| GitHub-Token | Nur mit Schalter als `GH_TOKEN` an den Agenten, sonst `GH_TOKEN`/`GITHUB_TOKEN` geleert. git liest es über einen Credential-Helper aus der Umgebung, keine Datei. GitHub-Tokens werden aus Fehlertexten entfernt | Für Sandbox-Befehle sichtbar (gewollt, sonst kein Push). Darum ein fein granuliertes Token nur für ausgewählte Repos |
| Anmelde-Wächter | Abbruch, wenn `apiKeySource` nicht `ANTHROPIC_API_KEY` ist | Siehe `architecture.md` |

Weitere Entscheidungen:
- `autoAllowBashIfSandboxed`: aus im Modus „Nachfragen“, an im Modus „Autonom“. `failIfUnavailable` und `allowUnsandboxedCommands=False` gelten in beiden Modi.
- „Für diese Sitzung erlauben“ gilt bei `Bash` für den Befehlsanfang (`pytest`, `git status`, `python -m pytest`). Bei Ketten (`&&`, `;`, `|`) muss jeder Teil freigegeben sein. Nie gemerkt werden Befehle mit `$(…)`, Backticks oder Wrappern (`bash -c`, `eval`, `sudo`, `env`, `xargs` …). Datei-Tools teilen sich eine Freigabe. Außerhalb des Projekts wird nie gemerkt.
- `bypassPermissions` wird nicht angeboten (`permission_mode="default"`, per Test abgesichert).

## Launcher
- Der Launcher hat keinen Server und keine Telemetrie. Einstellungen und Projektliste (`settings.json`, `projects.json`) enthalten keine Geheimnisse.
- API-Schlüssel liegen nur im Windows-Anmeldeinformationsspeicher und werden pro Sitzung als Umgebungsvariable an WSL übergeben. Sie erscheinen weder in Dateien noch in der Weboberfläche noch im Diagnosetext.
- Externe Links öffnen nur für eine feste Liste von Anthropic- und Projektadressen.
- Das GitHub-Token liegt im Windows-Anmeldeinformationsspeicher (`saca-launcher` / `github-token`). Gespeichert wird nur der Login-Name. Ein `GH_TOKEN` aus der Windows-Umgebung wird nie von selbst an WSL weitergegeben.
- Die Exe ist nicht signiert; Quelle prüfen, bevor man sie startet.

## Mit echtem Key geprüft (14.12.2026, 0.2.5)
Key in der Sandbox unsichtbar, strikte Netzliste (`403`), Push-Geländer (`main`, Force, Löschen), `gh`-Geländer (Merge, Branch löschen per API, mit Dummy-Zielen), Ctrl+C ohne Absturz.

## Bekannte Lücken
- Weitere Datei-Zugriffe der Sandbox (z. B. Lesen von `~/.ssh`) sind nicht eingeschränkt. Mögliche Härtung: `sandbox.filesystem.denyRead`. Offen, ob gewünscht.
- `GH_TOKEN` ist für Sandbox-Befehle im Klartext sichtbar. `credentials.envVars` mit `mask` würde nur einen Platzhalter zeigen, setzt aber TLS-Terminierung im Proxy voraus; ob git-Push über HTTPS damit klappt, ist nicht dokumentiert. Bis zu einem Test: fein granuliertes Token nur für ausgewählte Repos.
- Der pip-Cache `~/.cache/saca/pip` ist für Sandbox-Befehle beschreibbar (`filesystem.allowWrite`).
