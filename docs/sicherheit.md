# Sicherheit

Grundlage: Projektauftrag Abschnitt 3.3. Stand: nach Meilenstein 5. Alle Schutzschichten sind per Test (Fake-Backend) abgesichert, aber noch nicht mit echtem Key bestätigt.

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

## Launcher
- API-Schlüssel liegen nur im Windows-Anmeldeinformationsspeicher und werden pro Sitzung als Umgebungsvariable an WSL übergeben. Sie erscheinen weder in Dateien noch in der Weboberfläche noch im Diagnosetext.
- Externe Links öffnen nur für eine feste Liste von Anthropic- und Projektadressen.
- Die Exe ist nicht signiert; Quelle prüfen, bevor man sie startet.

## Noch nicht geprüft
Es fehlt der Test mit echtem Key: Sandbox gegen echte Ausbrüche, `env` im Agenten, `git push`-Hook im echten Ablauf, Login-Fallback. Die Schritte mit erwarteten Ergebnissen stehen in `realtest.md`. Bis dahin gilt die Sicherheit nur für die Logik als geprüft, nicht für die Sandbox selbst.

## Bekannte Lücken
- Weitere Datei-Zugriffe der Sandbox (z. B. Lesen von `~/.ssh`) sind nicht eingeschränkt. Mögliche Härtung: `sandbox.filesystem.denyRead`. Offen, ob gewünscht.
- Netzwerk der Sandbox ist nicht eingeschränkt (`network`-Optionen). Offen.
