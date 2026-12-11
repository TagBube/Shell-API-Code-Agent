# Architektur (Entwurf für Meilenstein 1, wartet auf Freigabe)

Leitidee: eine dünne Terminal-Schicht über `ClaudeSDKClient`. Keine eigene Agent-Schleife, keine eigenen Datei- oder Shell-Tools (Projektauftrag 1).

## Module (`src/saca/`)

| Modul | Aufgabe | Meilenstein |
|---|---|---|
| `cli.py` | Einstieg: Argumente, Startprüfungen, Ordner wählen, REPL starten | 2 |
| `auth.py` | Key finden (Env, `keyring`, Abfrage), Env für Agent-Prozess bereinigen, Key maskieren | 2 |
| `config.py` | Modelle, Budget, Pfade, Vertrauensliste (`~/.config/saca/`) | 2 |
| `agent.py` | **Adapter** um `ClaudeSDKClient`: baut `ClaudeAgentOptions`, liefert eigene Events | 2 |
| `repl.py` | Eingabeschleife (`prompt_toolkit`), Ausgabe (`rich`), Ctrl+C = `interrupt()` | 2 |
| `ui.py` | Darstellung: Theme, Tool-Zeilen, Fußzeile, Kostenbalken | 2 |
| `permissions.py` | `can_use_tool`, `AskUserQuestion`, `PreToolUse`-Hook für `git push`, Vertrauensabfrage | 3 |
| `costs.py` | Sitzungsbudget, 80-%-Warnung, Stopp bei 100 % | 4 |
| `commands/` | Registry (`registry.py`) und Befehle (`builtin.py`): `/help /model /clear /cost /status /budget /exit`; `/compact /resume` folgen | 4/5 |
| `demo.py` | Skript-Backend für `saca demo` (Oberfläche ohne Key testen) | 4 |

## Adapter und Tests
`agent.py` kapselt alles SDK-Spezifische. Der Rest des Programms sieht nur eigene, kleine Event-Typen (`TextDelta`, `ToolCall`, `Question`, `TurnResult`, `SessionInfo`). Tests ersetzen den Adapter durch einen Fake, der Events aus Listen abspielt. So braucht kein Test einen Key oder Netz (Projektauftrag 5). Zusätzlich ein dünner Test-Satz, der die echten SDK-Typen (`ResultMessage`, `StreamEvent`, `SystemMessage`) konstruiert und durch die Übersetzung im Adapter schickt, damit der Fake nicht vom SDK wegdriftet.

## Anmeldung und Absicherung gegen Login-Fallback
1. Key-Reihenfolge: `ANTHROPIC_API_KEY`, dann `keyring`, dann Abfrage. Ohne Key kein Start.
2. Für den Agent-Prozess per `options.env`: `ANTHROPIC_AUTH_TOKEN`, `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CODE_USE_BEDROCK/VERTEX/FOUNDRY/ANTHROPIC_AWS` auf leer setzen.
3. **Laufzeitprüfung:** Die `SystemMessage` vom Typ `init` enthält `apiKeySource`. Ist der Wert nicht `ANTHROPIC_API_KEY` (z. B. `none` bei Login), brechen wir sofort ab, bevor eine Anfrage Limits verbraucht. `/status` zeigt diesen Wert an. Das ist die belastbare Absicherung, weil das SDK keinen Schalter gegen den Fallback dokumentiert.
4. Key nie in Logs, Fehlern oder Sitzungsdateien: zentrale Maskierung, Test mit Fake-Key.

## SDK-Konfiguration (gegen installierte Version 0.2.192 geprüft)
- `system_prompt={"type": "preset", "preset": "claude_code"}`, `setting_sources=["project"]` (nur nach Vertrauen), `include_partial_messages=True`, `permission_mode="default"`.
- Sandbox: `{"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False, "credentials": {"envVars": [...ANTHROPIC_API_KEY, deny]}}`. Die installierte Version kennt diese Schlüssel (`SandboxSettings`, `SandboxCredentialsConfig`); die Online-Doku war an dieser Stelle veraltet. Genaues Format von `SandboxCredentialEnvVarEntry` wird in Meilenstein 3 gelesen und per Test (`env` im Agenten) belegt.
- Rückfragen: Tools, die fragen sollen, stehen **nicht** in `allowed_tools`. Dummy-`PreToolUse`-Hook hält den Stream für `can_use_tool` offen.

## Oberfläche
Siehe Design-Leitlinie in `entscheidungen.md`. Kurz: ruhig, wenig Farben, einzeilige Tool-Zeilen, dezente Fußzeile mit Modell, Ordner, Kostenbalken. Eigener Name und eigene Akzentfarbe, keine nachgeahmte Optik.

## Kosten
Sitzungsbudget führen wir selbst (`max_budget_usd` zählt nur die laufende Anfrage). `total_cost_usd` ist kumuliert: immer den letzten Wert übernehmen. Alles sind Schätzungen; harte Grenze ist das Workspace-Limit in der Console.

## Startverhalten (entschieden 2026-12-11)
- `saca` startet im aktuellen Ordner. Beim ersten Mal pro Ordner Vertrauensabfrage; nur nach Zustimmung werden Projekteinstellungen (`CLAUDE.md`, Hooks, Freigaben) geladen. Vertrauensstatus liegt in `config.py` (`~/.config/saca/`).
- **Projekt-Shortcuts:** Ordner lassen sich unter einem Namen registrieren (`saca add <name> [pfad]`, `saca list`, `saca open <name>` bzw. `saca <name>`). Der Start erfolgt dann direkt im Projekt-Root, wo die `CLAUDE.md` liegt, egal von wo man aufruft. Ohne Argument ohne Projektordner-Treffer: Auswahlliste der registrierten Projekte. Ein Shortcut ersetzt die Vertrauensabfrage nicht. Umsetzung in Meilenstein 2 (`cli.py`, `config.py`).

## Plattform
Linux, macOS, Windows über WSL2. Unter Linux braucht die Sandbox `bubblewrap` und `socat`. Beim Start prüfen und verständlich melden, wenn sie fehlen.
