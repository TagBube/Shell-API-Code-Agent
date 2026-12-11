<p align="center"><img src="assets/logo.svg" alt="saca – Shell API Code Agent" width="420"></p>

# Shell API Code Agent (`saca`)

Eine Terminal-Oberfläche für das Claude Agent SDK.

> **Inoffizielles Projekt, nicht von Anthropic entwickelt oder unterstützt.**
> `saca` ist ein Arbeitsname (Shell API Code Agent) und kann sich noch ändern.

> **Status: Vorabversion 0.0.1.** Alle Funktionen sind mit Fake-Tests und einer Demo geprüft, aber noch nicht mit einem echten API-Key. Der Realtest steht aus ([docs/realtest.md](docs/realtest.md)). Bitte nur mit einem Testordner und kleinem Budget ausprobieren.

Du öffnest einen Projektordner, `CLAUDE.md` wird gelesen, und du arbeitest interaktiv mit dem Modell. Änderungen und Befehle werden vorher abgefragt, Antworten und Tool-Aufrufe erscheinen live, und der Verbrauch ist immer sichtbar.

## Voraussetzungen
- Python 3.10 oder neuer
- ein **eigener** Anthropic API-Key (kein claude.ai-Login, keine Abo-Limits) und ein Konto mit API-Guthaben
- Linux oder macOS. Unter Windows nur über **WSL2**.
- Unter Linux/WSL2: `bubblewrap` und `socat` für die Sandbox
  (`sudo apt-get install bubblewrap socat`)

## Installation und erster Start
Aus dem Release (empfohlen):
```bash
pipx install https://github.com/TagBube/Shell-API-Code-Agent/releases/download/v0.0.1/saca-0.0.1-py3-none-any.whl
```

Oder aus dem Quellcode:
```bash
git clone https://github.com/TagBube/Shell-API-Code-Agent.git && cd Shell-API-Code-Agent
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
saca demo        # Oberfläche ohne Key ausprobieren (Skript, kein Netz)
cd /pfad/zu/deinem/projekt
saca             # echter Start
```
Unter Windows alles innerhalb von WSL2 ausführen. Beim ersten Öffnen eines Ordners fragt `saca`, ob du ihm vertraust. Erst dann werden `CLAUDE.md` und Projekteinstellungen geladen.

**Projekt-Shortcuts**
```bash
saca add meinprojekt ~/code/projekt   # registrieren (ohne Pfad: aktueller Ordner)
saca meinprojekt                      # startet direkt im Projekt-Root
saca list                             # alle Projekte
saca remove meinprojekt
```

## Windows-Launcher (Vorschau)
Für Windows gibt es einen Installer mit eigenem Fenster, Projektübersicht und Schlüsselverwaltung (`dist/saca-setup-<version>.exe`, siehe `launcher/`). Er richtet WSL2 und die Sandbox ein, der Agent selbst läuft weiterhin in WSL2. Der Installer ist nicht signiert, Windows zeigt daher eine SmartScreen-Warnung.

## API-Key
Den Key erzeugst du in der [Anthropic Console](https://console.anthropic.com/). Reihenfolge beim Start:
1. Umgebungsvariable `ANTHROPIC_API_KEY`
2. System-Schlüsselbund (`keyring`)
3. Abfrage beim Start (optional im Schlüsselbund speichern)

Ohne gültigen Key startet das Programm nicht. Es fällt nie auf einen vorhandenen claude.ai-Login zurück: `saca` prüft beim Start der Sitzung, dass der Key verwendet wird, und bricht sonst ab. Der Key erscheint nicht in Logs, Fehlermeldungen oder Sitzungsdateien und ist für Shell-Befehle des Agenten unsichtbar. Jede Person nutzt ihren eigenen Key.

## Befehle
| Befehl | Funktion |
|---|---|
| `/help` | Befehle anzeigen |
| `/model [sonnet\|opus\|haiku]` | Modell anzeigen oder wechseln |
| `/clear` | neue Unterhaltung (das Budget läuft weiter) |
| `/cost` | Verbrauch je Modell und Schätzung |
| `/status` | Ordner, Modell, Anmeldung, Budget |
| `/budget [usd]` | Sitzungsbudget anzeigen oder setzen |
| `/compact [Hinweise]` | Kontext verdichten |
| `/resume [Nummer]` | frühere Sitzung dieses Ordners fortsetzen |
| `/exit` | beenden |

`Ctrl+C` bricht die laufende Antwort ab, ohne das Programm zu beenden.

## Kosten
Abgerechnet wird über deinen eigenen Key. Standardmodell ist `claude-sonnet-5-5`. Das Sitzungsbudget (Standard 2 $) warnt bei 80 % und sperrt weitere Anfragen bei 100 %. Der Balken in der Statuszeile zeigt den Stand. **Alle Anzeigen sind clientseitige Schätzungen** und können abweichen oder überschritten werden. Die verbindliche Grenze ist das Ausgabenlimit deines Workspace in der Console. Automatisches Nachkaufen von Guthaben solltest du dort deaktiviert lassen, `saca` löst es nie aus.

## Sicherheit
- **Sandbox:** Shell-Befehle laufen eingesperrt. Ohne verfügbare Sandbox startet `saca` nicht.
- **Rückfragen:** Nichts wird vorab erlaubt. Jede Änderung und jeder Befehl fragt: einmal erlauben, für diese Sitzung oder ablehnen (mit Begründung).
- **Projektordner:** Datei-Zugriffe außerhalb des Ordners fragen immer.
- **`git push`** wird blockiert (Komfortschutz, nicht die eigentliche Grenze).

Was die Sandbox **nicht** schützt: Sie deckt nur Shell-Befehle ab. Wer unbedacht „ja" sagt, erlaubt die Aktion. Lies Rückfragen, vor allem bei fremden Ordnern. Details: [docs/sicherheit.md](docs/sicherheit.md).

## Datenschutz
Deine Eingaben, gelesene Dateien und Befehlsausgaben werden an die Anthropic API gesendet. Frühere Sitzungen speichert das SDK lokal. `saca` selbst schreibt keine Verlaufsdatei der Eingaben.

## Bedingungen
Die Nutzung unterliegt Anthropics [Commercial Terms](https://www.anthropic.com/legal/commercial-terms) und der Usage Policy. Du brauchst ein Anthropic-Konto mit API-Zugang. Das Claude Agent SDK und das mitgelieferte CLI sind nicht Teil dieses Repos, sondern werden als Abhängigkeit installiert und stehen unter deren eigenen Bedingungen.

## Lizenz und Mitmachen
Eigener Code unter MIT-Lizenz (siehe [LICENSE](LICENSE)). Änderungen bitte über Feature-Branch und Pull Request mit Review, kleine Commits mit Präfix (`feat:`, `fix:`, `docs:`, `test:`, `chore:`). Entwicklung: `pip install -e ".[dev]"`, dann `pytest` und `ruff check .`. Der ursprüngliche Projektauftrag liegt in [docs/projektauftrag.md](docs/projektauftrag.md). Sicherheitslücken bitte gemäß [SECURITY.md](SECURITY.md) melden.

## Credits und Richtlinien
`saca` ist ein eigenständiges Projekt und steht in keiner Verbindung zu Anthropic. Es nutzt das Claude Agent SDK und läuft über den API-Key der jeweiligen Person. Powered by Claude.

Namensgebung, Gestaltung und Nutzung orientieren sich an diesen Anthropic-Quellen:
- [Branding guidelines des Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview#branding-guidelines): eigener Name und eigene Gestaltung, kein „Claude Code", keine nachgeahmte Optik; „Powered by Claude" ist als Zusatz erlaubt
- [Commercial Terms](https://www.anthropic.com/legal/commercial-terms) und [Credit Terms](https://www.anthropic.com/legal/credit-terms)
- [Usage Policy](https://www.anthropic.com/legal/aup)
- [Claude Agent SDK Überblick](https://code.claude.com/docs/en/agent-sdk/overview)

Claude ist eine Marke von Anthropic.
