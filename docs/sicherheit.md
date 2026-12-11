# Sicherheit

Grundlage: Projektauftrag Abschnitt 3.3. Stand: Meilenstein 3.

## Schichten
| Schicht | Schutz | Grenze |
|---|---|---|
| Sandbox (`bubblewrap`/`socat` unter Linux) | Shell-Befehle laufen eingesperrt. `failIfUnavailable=True`, `allowUnsandboxedCommands=False` | Gilt nur für Shell-Befehle |
| `can_use_tool` (`permissions.py`) | Nichts ist vorab erlaubt (`allowed_tools=[]`). Jede Änderung fragt: einmal / Sitzung / ablehnen mit Begründung | Fragt der Nutzer unbedacht ja, ist es erlaubt |
| Pfadwächter | Datei-Tools außerhalb des Projektordners fragen immer, ohne Merken für die Sitzung. Symlinks werden aufgelöst | Nur für Tools mit Pfad-Argument |
| `git push`-Hook | Blockiert `git push` (auch `git -C x push`, in Ketten, in `sh -c "..."`) | Nur Komfort. Die Grenze ist die Sandbox |
| Vertrauensabfrage | `CLAUDE.md`, Hooks und Freigaben eines Ordners werden erst nach Zustimmung geladen | Pro Ordner gemerkt |
| Key-Schutz | Key per `credentials.envVars` (`deny`) vor Sandbox-Befehlen versteckt, aus Fehlertexten entfernt, nie in Dateien | Der Agent-Prozess selbst kennt den Key |
| Anmelde-Wächter | Abbruch, wenn `apiKeySource` nicht `ANTHROPIC_API_KEY` ist | Siehe `architektur.md` |

Weitere Entscheidungen:
- `autoAllowBashIfSandboxed=False`: Auch sandboxed Befehle fragen erst, sonst würde die Sandbox die Rückfrage ersetzen.
- „Für diese Sitzung erlauben“ gilt bei `Bash` nur für den exakt gleichen Befehl, bei anderen Tools für das Tool. Außerhalb des Projekts wird nie gemerkt.
- `bypassPermissions` wird nicht angeboten (`permission_mode="default"`, per Test abgesichert).

## Noch nicht geprüft (braucht echten Key)
Manueller Test, sobald ein Key da ist. Erst danach gilt Meilenstein 3 als bestätigt:
1. `env` im Agenten ausführen lassen: `ANTHROPIC_API_KEY` darf nicht erscheinen.
2. Befehl, der aus der Sandbox ausbrechen soll (z. B. Schreiben nach `~/` oder Netzzugriff): muss scheitern.
3. `git push` anfordern: wird vom Hook abgelehnt.
4. `Read` auf `/etc/hosts`: fragt nach, auch beim zweiten Mal.
5. Modell stellt eine Rückfrage (`AskUserQuestion`): Auswahl kommt zurück.
6. Ob die CLI Lesezugriffe im Projekt selbst freigibt oder über `can_use_tool` schickt (beides ist abgedeckt).
7. Ob ein vorhandener claude.ai-Login ignoriert wird (sonst bricht der Wächter ab).
8. Fremder Ordner mit `.claude/settings.json`: ohne Vertrauen wird nichts daraus geladen.

## Bekannte Lücken
- Weitere Datei-Zugriffe der Sandbox (z. B. Lesen von `~/.ssh`) sind nicht eingeschränkt. Mögliche Härtung: `sandbox.filesystem.denyRead`. Offen, ob gewünscht.
- Netzwerk der Sandbox ist nicht eingeschränkt (`network`-Optionen). Offen.
