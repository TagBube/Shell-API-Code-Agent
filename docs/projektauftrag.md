# Shell-API-Code-Agent
A code agent for the shell powered by the api of your choice



# Projektauftrag: Terminal-Coding-Agent auf Basis des Claude Agent SDK

Shell API Code Agent ist ein Platzhalter für den Projektnamen. Er darf weder "Claude Code" noch "Claude Code Agent" enthalten.

## 1. Ziel

Eine eigene, quelloffene Terminal-Oberfläche für das Claude Agent SDK. Sie läuft über den API-Key der jeweiligen Person und fühlt sich in der Bedienung vertraut an:

- Projektordner öffnen, `CLAUDE.md` und Dokumentation einlesen
- interaktiv arbeiten, mit Rückfragen vor Änderungen (abschaltbar, siehe 3.3a)
- gestreamte Antworten und sichtbare Tool-Aufrufe
- Kosten jederzeit im Blick <- Vielleicht sogar mit einem Limit Balken wie in der Claude app in den einstellungen

Nicht-Ziele für Version 1: IDE-Plugin, Web-Oberfläche, eigene Agent-Schleife, eigene Datei- oder Shell-Tools.

## 2. Rechtliche Leitplanken (verbindlich)

Stand 11.12.2026. Keine Rechtsberatung.

1. Anthropic verbietet mit ihren sachen Konkurrenzprodukte zu entwickeln. Erwähnung das man eine Offizielles Abo bei Anthropic braucht welches Api Tokens besitzt. <- Nicht Verbindlich geklärt aber extra anmerkung
2. Das Projekt wird nicht als "Clone", "Ersatz" oder "Alternative" zu Claude Code beschrieben.
3. Eigener Name, eigenes Logo, eigene Farben und Texte. Keine ASCII-Art oder Gestaltung, die Claude Code nachahmt.
4. Erlaubt ist ein Zusatz wie "Powered by Claude".
5. Nur API-Key. Kein claude.ai-Login und keine Nutzung von Abo-Limits. Automatisches Erweitern von API tokens (automatisches Nachkaufen) ist standartmäßig aus. Auch wenn der nutzer das auf der Claude Console so eingerichtet hat. (Absicherung das wegen uns keine Kosten enstehen)
6. Kein Reverse Engineering, kein Code aus Claude Code übernehmen. Grundlage ist ausschließlich die öffentliche SDK-Dokumentation.
7. Das SDK und das mitgelieferte CLI nicht ins Repo kopieren, sondern nur als Abhängigkeit installieren. Für ihre Nutzung gelten Anthropics Commercial Terms.
8. Keys und Guthaben werden nicht an Dritte weitergegeben. Jede Person nutzt ihren eigenen Key.

Quellen:
- https://www.anthropic.com/legal/commercial-terms
- https://www.anthropic.com/legal/credit-terms
- https://code.claude.com/docs/en/agent-sdk/overview

## 3. Technik

- Python 3.10+, Paket `claude-agent-sdk`, `ClaudeSDKClient`
- Vorschlag für die Oberfläche: `prompt_toolkit` (Eingabe) und `rich` (Ausgabe)
- Plattformen: Linux, macOS, Windows nur über WSL2
- Vor dem Programmieren die aktuelle SDK-Doku prüfen. Wo sie diesem Auftrag widerspricht, nachfragen.

### 3.1 Anmeldung
- Reihenfolge: Umgebungsvariable `ANTHROPIC_API_KEY`, sonst System-Schlüsselbund (`keyring`), sonst beim Start abfragen.
- **Ohne gültigen API-Key startet das Programm nicht.** Es darf nie auf einen vorhandenen claude.ai-Login zurückfallen, sonst gehen die Chat-Limits drauf.
- `ANTHROPIC_AUTH_TOKEN`, `CLAUDE_CODE_OAUTH_TOKEN` und `CLAUDE_CODE_USE_BEDROCK/VERTEX/FOUNDRY` für den Agent-Prozess neutralisieren, weil sie die Anmeldung verändern können.
- `/status` zeigt, welche Anmeldung aktiv ist. Dafür einen Test schreiben.
- Der Key erscheint nie in Logs, Fehlermeldungen oder Sitzungsdateien.

### 3.2 SDK-Konfiguration
- `system_prompt={"type": "preset", "preset": "claude_code"}`
- `setting_sources=["project"]`, damit `CLAUDE.md` geladen wird
- `include_partial_messages=True` für Streaming
- `permission_mode="default"`, `bypassPermissions` wird nicht angeboten
- `docs/` wird nicht automatisch gelesen: In `CLAUDE.md` darauf verweisen.

### 3.3 Rechte und Sicherheit
- Rückfragen laufen über `can_use_tool`. Tools, die nachfragen sollen, dürfen **nicht** in `allowed_tools` stehen.
- Auch die Rückfragen des Modells (`AskUserQuestion`) dort beantworten.
- Auswahl bei Rückfragen: einmal erlauben, für diese Sitzung erlauben, ablehnen mit Begründung.
- "Für diese Sitzung erlauben" gilt bei Shell-Befehlen für den Befehlsanfang (z. B. `pytest`, `python -m pytest`), nicht nur für den exakten Text. Verkettete Befehle brauchen eine Freigabe für jeden Teil, Befehle mit `$(…)` oder Backticks fragen immer. Datei-Tools (`Edit`, `MultiEdit`, `Write`, `NotebookEdit`) bilden eine gemeinsame Gruppe.
- `git push` zusätzlich per `PreToolUse`-Hook abfangen. Das ist nur ein Komfortschutz, die eigentliche Grenze ist die Sandbox. Ausnahme: GitHub-Zugang (3.3b).

### 3.3a Modus „Autonom“ (Schalter, Standard aus)
Entscheidung vom 14.12.2026: Wer will, kann den Agenten ohne Rückfragen arbeiten lassen.
- Schalter in den Einstellungen (Launcher) und per Umgebungsvariable `SACA_AUTONOMOUS=1`, zur Laufzeit mit `/autonom an|aus`.
- Shell-Befehle laufen ohne Rückfrage, solange sie in der Sandbox laufen (`autoAllowBashIfSandboxed: true`). Datei-Tools im Projektordner laufen ohne Rückfrage, auch Anlegen und Löschen.
- Bleibt immer: Sandbox (`failIfUnavailable`, kein `allowUnsandboxedCommands`), Rückfrage bei Datei-Tools außerhalb des Projektordners, Vertrauensabfrage, Budget. `bypassPermissions` wird weiterhin nicht verwendet.
- Netz: Liste erlaubter Domains (`sandbox.network.allowedDomains`), Standard pip und npm, erweiterbar. Beschreibbarer pip-Cache unter `~/.cache/saca/pip`.
- Das Modell bekommt per `system_prompt.append` einen kurzen Hinweis: Modell, Budget, Grenzen der Sandbox, nach Änderungen testen und Doku mitpflegen.

### 3.3b GitHub-Zugang (Schalter, Standard aus)
- Einstellungen: „GitHub verbinden“ über die GitHub-CLI (`gh auth login`). Empfohlen wird ein fein granulierter Token nur für ausgewählte Repos; gespeichert im Windows-Anmeldeinformationsspeicher wie die API-Keys.
- Nur bei eingeschaltetem Schalter: Token als `GH_TOKEN` an den Agenten, `github.com` und `api.github.com` in der Netzliste, `git push` und `gh pr create` ohne Rückfrage.
- Geländer per `PreToolUse`-Hook, auch mit Schalter: kein `push --force`/`--force-with-lease`, kein Löschen von Remote-Branches (`push --delete`, `:branch`), kein Push direkt auf `main`/`master`. Ebenso für die GitHub-CLI: kein `gh pr merge`, kein `gh repo delete`, keine Branch- oder Branch-Schutz-Änderungen über `gh api`.
- Der Token erscheint nie in Logs, Fehlermeldungen oder Sitzungsdateien. `ANTHROPIC_API_KEY` bleibt in der Sandbox unsichtbar.
- Sandbox aktivieren mit `failIfUnavailable: true` und `allowUnsandboxedCommands: false`. Prüfen, wie das Python-SDK diese Optionen durchreicht.
- `ANTHROPIC_API_KEY` für Sandbox-Befehle ausblenden (`sandbox.credentials.envVars`, Modus `deny`). Testen, dass `env` im Agenten den Key nicht zeigt.
- Die Sandbox deckt nur Shell-Befehle ab. Datei-Tools außerhalb des Projektordners müssen nachfragen oder blockiert werden.
- **Fremde Repos:** Projekteinstellungen können Hooks und Freigaben enthalten. Beim ersten Öffnen eines Ordners nach Vertrauen fragen und ohne Zustimmung nichts daraus laden.

### 3.4 Befehle

| Befehl | Funktion | Umsetzung |
|---|---|---|
| `/help` | Befehle anzeigen | eigene Liste |
| `/model` | Modell anzeigen und wechseln | `set_model()` |
| `/clear` | neue Unterhaltung | neue SDK-Sitzung |
| `/cost` | Verbrauch und Schätzung | `ResultMessage` (`model_usage`, `total_cost_usd`) |
| `/status` | Ordner, Modell, Anmeldung, Budget | eigene Anzeige |
| `/compact` | Kontext verdichten | Befehl ans SDK weiterreichen |
| `/resume` | Sitzung fortsetzen | Option `resume` |
| `/autonom` | Modus „Autonom“ an/aus (3.3a) | neue SDK-Sitzung mit fortgesetzter Unterhaltung |
| `/exit` | beenden | |

`Ctrl+C` bricht die laufende Antwort ab (`interrupt()`), ohne das Programm zu beenden.

### 3.5 Modelle und Kosten
- Standard: `claude-sonnet-5-5`. Wählbar: `claude-opus-5-5`, `claude-haiku-5-5`.
- Budget pro Sitzung, einstellbar, Standard 2 $. Bei 80 % warnen, bei 100 % stoppen.
- `max_budget_usd` und die angezeigten Kosten sind clientseitige Schätzungen und können überschritten werden. Die harte Grenze ist das Ausgabenlimit des Workspace in der Console.
- `total_cost_usd` ist im Streaming-Modus kumuliert, Werte also nicht aufaddieren.

## 4. Meilensteine

Nach jedem Meilenstein anhalten, kurz berichten und auf Freigabe warten.

| Nr. | Inhalt | Fertig, wenn |
|---|---|---|
| 1 | Architektur und Repo-Gerüst | Plan freigegeben, Tests laufen in CI |
| 2 | Key, Projektordner, REPL, Streaming | Gespräch über mehrere Runden funktioniert |
| 3 | Rückfragen, Sandbox, Vertrauensabfrage | Sicherheitstests grün |
| 4 | `/help`, `/model`, `/clear`, `/cost`, `/status`, Budget | alle Befehle getestet |
| 5 | `/compact`, `/resume`, Feinschliff, README | frische Installation klappt nach README |
| 6 | Freigaben nach Befehlsanfang, Modus „Autonom“, Hinweis ans Modell (3.3, 3.3a) | Tests grün, Realtest: Projekt ohne Rückfragen anlegen und testen |
| 7 | Netzliste und pip-Cache (3.3a) | `pip install` im Agenten klappt im Realtest |
| 8 | GitHub-Zugang mit Geländern (3.3b) | Push und PR aus dem Agenten im Realtest, Geländer-Tests grün |

## 5. Regeln fürs Repository

### Struktur
```
README.md  CLAUDE.md  LICENSE  SECURITY.md  CHANGELOG.md
pyproject.toml  .gitignore
src/<name>/    cli.py  repl.py  commands/  permissions.py  auth.py  costs.py  config.py
tests/
docs/          architektur.md  sicherheit.md  entscheidungen.md
.github/workflows/ci.yml
```

### Git
- `main` bleibt lauffähig. Änderungen über Feature-Branch und Pull Request, mit Review durch eine zweite Person.
- Kleine Commits mit Präfix `feat:`, `fix:`, `docs:`, `test:`, `chore:`.
- Kein Push ohne ausdrückliche Bestätigung.
- `.gitignore`: `.env*`, virtuelle Umgebungen, Caches, Sitzungs- und Logdateien.
- Landet doch ein Key im Repo: sofort in der Console widerrufen.

### Qualität
- Tests mit `pytest`, Linting und Format mit `ruff`.
- Tests und CI machen keine echten API-Aufrufe, das SDK wird gemockt.
- Eigener Code unter MIT-Lizenz (Vorschlag), mit Hinweis, dass Abhängigkeiten eigene Bedingungen haben.

### Inhalt der CLAUDE.md
- Zweck des Projekts in zwei Sätzen
- Befehle für Installation, Test und Lint
- Verweis auf `docs/` und diesen Auftrag
- die Regeln aus den Abschnitten 2, 3.3 und 5
- Doku und CHANGELOG bei jeder Verhaltensänderung mitpflegen
- Antworten und Doku auf Deutsch, Code und Bezeichner auf Englisch
-Offene Frage: Startet das Programm jedesmal im projektordner um zum Kontext die Claudemd einzulesen, oder wird es gespeichert damit Nutzer direkt in ihrem Projektordner Starten können. (Bei Claude Code kann man ja direkt im Projektordner startenS)

## 6. README

1. Name und ein Satz: "Eine Terminal-Oberfläche für das Claude Agent SDK. Powered by Claude."
2. Hinweis: "Inoffizielles Projekt, nicht von Anthropic entwickelt oder unterstützt."
3. Voraussetzungen: Python 3.10+, eigener API-Key, unter Linux `bubblewrap` und `socat`
4. Installation und erster Start
5. API-Key: wo man ihn bekommt, wie er gespeichert wird
6. Befehle (Tabelle)
7. Kosten: Abrechnung über den eigenen Key, Anzeigen sind Schätzungen
8. Sicherheit: was die Sandbox schützt und was nicht
9. Datenschutz: Eingaben, gelesene Dateien und Befehlsausgaben gehen an die Anthropic API
10. Bedingungen: Nutzung unterliegt Anthropics Commercial Terms und Usage Policy
11. Lizenz und Mitmachen

## 7. Arbeitsweise für den Agenten, der das baut

- Erst planen, dann auf Freigabe warten, dann Meilenstein für Meilenstein.
- Bei Unklarheiten fragen, nichts erfinden. Unbekannte SDK-Funktionen in der Doku nachschlagen.
- Nichts als fertig melden, was nicht getestet wurde.
