<p align="center"><img src="assets/logo.svg" alt="saca – Shell API Code Agent" width="420"></p>

# Shell API Code Agent (`saca`)

[English](README.md) · **Deutsch**

Eine Terminal-Oberfläche für das Claude Agent SDK.

> **Inoffizielles Projekt, nicht von Anthropic entwickelt oder unterstützt.**
> `saca` ist ein Arbeitsname (Shell API Code Agent) und kann sich noch ändern.

> **Status: Version 0.3.0, der erste öffentliche Release.** Die Schutzschichten (Sandbox, Key-Schutz, Netzliste, Modus „Autonom“, GitHub-Zugang und seine Sperren) haben am 14.12.2026 mit Version 0.2.5 einen Test mit echtem API-Key bestanden. Version 0.3.0 bringt die englische Übersetzung, die bisher nur mit automatischen Tests und der Demo geprüft ist. Das Projekt ist jung, bitte zuerst mit einem Testordner und kleinem Budget ausprobieren.
>
> **Sprache:** Die Oberfläche ist standardmäßig Englisch. Der Windows-Launcher fragt beim ersten Start, ob du Englisch oder Deutsch möchtest, und gibt die Wahl an den Terminal-Agenten weiter. Ohne Launcher setzt du `SACA_LANG=de` für Deutsch.

<p align="center"><img src="docs/img/de/projects.png" alt="Projektübersicht im Launcher" width="780"></p>

Du öffnest einen Projektordner, `CLAUDE.md` wird gelesen, und du arbeitest interaktiv mit dem Modell. Antworten und Tool-Aufrufe erscheinen live, der Verbrauch ist immer sichtbar. Änderungen und Befehle werden vorher abgefragt, oder du schaltest den Modus „Autonom“ ein: Dann legt der Agent im Projektordner selbst Dateien und Ordner an, testet seine Änderungen, pflegt die Doku und arbeitet auf Wunsch mit GitHub (Commit, Push auf Feature-Branches, Pull Requests).

## Alles bleibt lokal
- `saca` und der Launcher laufen auf deinem Computer. Es gibt **keinen Projektserver und keine Telemetrie**.
- **API-Schlüssel und GitHub-Token schreibt saca nie in Dateien, Logs oder Sitzungsdateien.** Schlüssel, die du im Launcher hinzufügst, liegen nur im Windows-Anmeldeinformationsspeicher; der Terminal-Agent liest `ANTHROPIC_API_KEY` oder deinen System-Schlüsselbund und legt einen Key dort nur ab, wenn du es willst. Ein Key erreicht den Agenten nur als Umgebungsvariable für die laufende Sitzung.
- Einstellungen und Projektliste sind einfache JSON-Dateien in deinem Benutzerordner ohne Geheimnisse.
- Netzverkehr: Deine Eingaben, gelesene Dateien und Befehlsausgaben gehen mit **deinem** Key an die Anthropic API. Der Launcher spricht GitHub nur für die optionale Update-Suche an und, wenn du ihn einschaltest, für den GitHub-Zugang des Agenten.
- Das Claude Agent SDK und die mitgelieferte CLI sind Drittkomponenten (siehe [Bedingungen](#bedingungen)). Was sie selbst tun, regeln deren Bedingungen.

Der volle Wortlaut steht in den Hinweisen der [LICENSE](LICENSE) (englisch) und in [docs/security.de.md](docs/security.de.md).

## Windows: Installer (empfohlen)
Lade aus den [Releases](https://github.com/TagBube/Shell-API-Code-Agent/releases) die Datei `saca-setup-<version>.exe` und führe sie aus. Sie installiert pro Benutzer, ohne Administratorrechte. Windows zeigt eine SmartScreen-Warnung („Weitere Informationen“, „Trotzdem ausführen“), weil der Installer nicht signiert ist.

Beim ersten Start prüft der Assistent, was fehlt, und richtet es mit einem Klick pro Schritt ein: WSL2 (mit Ubuntu, falls noch nicht vorhanden; dafür sind Administratorrechte und ein Neustart nötig), Python, `git`, die Sandbox (`bubblewrap`, `socat`) und `saca` selbst. Optional kommen Werkzeuge für Tests und Pull Requests dazu (`curl`, `gh`, `python3-tk`). Danach legst du in den Einstellungen deinen API-Schlüssel an und fügst Projekte hinzu.

| Einrichtung | Terminal |
|---|---|
| <img src="docs/img/de/setup.png" alt="Einrichtungs-Assistent"> | <img src="docs/img/de/terminal.png" alt="Terminal-Tab"> |

Was der Launcher kann:
- **Projekte:** Ordner hinzufügen, umbenennen, anheften, suchen. `CLAUDE.md` wird erkannt. Jede Sitzung öffnet sich als Tab.
- **Einstellungen:** mehrere API-Schlüssel als Profile (Windows-Anmeldeinformationsspeicher, nie in Dateien), Sprache, Modell, Budget, Schriftgröße, WSL-Distribution.
- **Arbeitsweise:** Schalter „Autonom arbeiten“ (keine Rückfragen im Projektordner, Sandbox bleibt aktiv) und weitere erlaubte Domains für die Sandbox.
- **GitHub:** Verbindung über die GitHub-CLI („Von GitHub-CLI übernehmen“, „Bei GitHub anmelden“) oder per Token. Mit eingeschaltetem Zugang committet und pusht der Agent auf Feature-Branches und öffnet Pull Requests. Ist in WSL keine eigene git-Identität eingerichtet, committet er als dein GitHub-Konto (`…@users.noreply.github.com`).
- **Updates:** „Nach Updates suchen“ nutzt die GitHub-Releases dieses Repos und installiert über denselben Installer.

<p align="center"><img src="docs/img/de/settings.png" alt="Einstellungen" width="780"></p>

Der Agent läuft aus Sicherheitsgründen weiterhin in einer Linux-Sandbox unter WSL2, der Launcher ist Fenster und Einrichtung. Technik: [docs/architecture.md](docs/architecture.md) (englisch).

## Voraussetzungen (ohne Launcher)
- Python 3.10 oder neuer
- ein **eigener** Anthropic API-Key (kein claude.ai-Login, keine Abo-Limits) und ein Konto mit API-Guthaben
- Linux oder macOS. Unter Windows nur über **WSL2**.
- Unter Linux/WSL2: `bubblewrap` und `socat` für die Sandbox
  (`sudo apt-get install bubblewrap socat`)

## Installation und erster Start (Linux, macOS, WSL2 von Hand)
Aus dem Release:
```bash
pipx install https://github.com/TagBube/Shell-API-Code-Agent/releases/download/v0.3.0/saca-0.3.0-py3-none-any.whl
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
| `/status` | Ordner, Modell, Anmeldung, Budget, Freigabe-Modus, GitHub-Zugang |
| `/budget [usd]` | Sitzungsbudget anzeigen oder setzen |
| `/compact [Hinweise]` | Kontext verdichten |
| `/resume [Nummer]` | frühere Sitzung dieses Ordners fortsetzen |
| `/autonomous [on\|off]` | ohne Rückfragen im Projektordner arbeiten (Sandbox bleibt aktiv; `/autonom` und `an\|aus` funktionieren weiter) |
| `/exit` | beenden |

`Ctrl+C` bricht die laufende Antwort ab, ohne das Programm zu beenden; danach geht es mit der nächsten Eingabe normal weiter. Die Statuszeile zeigt neben Modell und Budget, ob „autonom“ und „github“ aktiv sind.

**Was der Agent erfährt:** Modell, Restbudget, Freigabe-Modus, Sandbox-Grenzen und erlaubte Domains. Er soll nach Änderungen testen (in einer venv, mit Zeitlimit für Befehle, die hängen können) und Doku und `CHANGELOG.md` mitpflegen.

**Grenze:** In der Sandbox gibt es kein Display, auch kein virtuelles (`xvfb`), weil Unix-Sockets gesperrt sind. GUI-Logik testet der Agent ohne Fenster; Screenshots und Klicktests machst du selbst.

## Kosten
Abgerechnet wird über deinen eigenen Key. Standardmodell ist `claude-sonnet-5-5`. Das Sitzungsbudget (Standard 2 $) warnt bei 80 % und sperrt weitere Anfragen bei 100 %. Der Balken in der Statuszeile zeigt den Stand. **Alle Anzeigen sind clientseitige Schätzungen** und können abweichen oder überschritten werden. Die verbindliche Grenze ist das Ausgabenlimit deines Workspace in der Console. Automatisches Nachkaufen von Guthaben solltest du dort deaktiviert lassen, `saca` löst es nie aus.

## Sicherheit
- **Sandbox:** Shell-Befehle laufen eingesperrt. Ohne verfügbare Sandbox startet `saca` nicht.
- **Rückfragen:** Standardmäßig fragt jede Änderung und jeder Befehl: einmal erlauben, für diese Sitzung oder ablehnen (mit Begründung). „Für diese Sitzung“ gilt bei Shell-Befehlen für den Befehlsanfang (z. B. alle `pytest …`), bei Datei-Tools für alle Dateiänderungen.
- **Modus „Autonom“** (Schalter, Standard aus): Shell-Befehle und Dateiänderungen im Projektordner laufen ohne Rückfrage. Die Sandbox bleibt aktiv, Pfade außerhalb und Webabrufe fragen weiter.
- **Projektordner:** Datei-Zugriffe außerhalb des Ordners fragen immer.
- **Netz:** Shell-Befehle erreichen nur erlaubte Domains (pip, npm, mit GitHub-Zugang auch GitHub; erweiterbar mit `SACA_ALLOWED_DOMAINS` oder in den Einstellungen).
- **`git push`** ist ohne GitHub-Zugang gesperrt. Mit Zugang erlaubt, aber nie als Force-Push, nie zum Löschen von Remote-Branches und nie direkt auf `main`/`master`.
- **GitHub-CLI:** Auch mit Zugang gesperrt sind `gh pr merge` (mergen entscheidest du), `gh repo delete` sowie Branches und Branch-Schutz über `gh api` ändern oder löschen.
- **Token:** Mit GitHub-Zugang ist `GH_TOKEN` für Shell-Befehle des Agenten sichtbar (nötig für den Push). Nimm ein fein granuliertes Token nur für ausgewählte Repos und schütze `main` zusätzlich mit einer Branch-Regel auf GitHub; die Sperren in `saca` sind eine zusätzliche Absicherung, keine Garantie.

Was die Sandbox **nicht** schützt: Sie deckt nur Shell-Befehle ab. Wer unbedacht „ja" sagt, erlaubt die Aktion. Lies Rückfragen, vor allem bei fremden Ordnern. Details: [docs/security.de.md](docs/security.de.md).

## Datenschutz
Deine Eingaben, gelesene Dateien und Befehlsausgaben werden an die Anthropic API gesendet. Frühere Sitzungen speichert das SDK lokal. `saca` selbst schreibt keine Verlaufsdatei der Eingaben. Siehe auch [Alles bleibt lokal](#alles-bleibt-lokal).

## Bedingungen
Die Nutzung unterliegt Anthropics [Commercial Terms](https://www.anthropic.com/legal/commercial-terms) und der Usage Policy. Du brauchst ein Anthropic-Konto mit API-Zugang. Das Claude Agent SDK und das mitgelieferte CLI sind nicht Teil dieses Repos, sondern werden als Abhängigkeit installiert und stehen unter deren eigenen Bedingungen.

## Lizenz und Mitmachen
Eigener Code unter MIT-Lizenz (siehe [LICENSE](LICENSE), mit Hinweisen zu lokalem Betrieb und Schlüsseln); Drittkomponenten des Launchers: [launcher/THIRD_PARTY.md](launcher/THIRD_PARTY.md). Den Installer baust du selbst mit `launcher/packaging/build.ps1` (Windows, Python, Inno Setup). Änderungen bitte über Feature-Branch und Pull Request mit Review, kleine Commits mit Präfix (`feat:`, `fix:`, `docs:`, `test:`, `chore:`). Entwicklung: `pip install -e ".[dev]"`, dann `pytest` und `ruff check .`. Sicherheitslücken bitte gemäß [SECURITY.md](SECURITY.md) melden.

## Credits und Richtlinien
`saca` ist ein eigenständiges Projekt und steht in keiner Verbindung zu Anthropic. Es nutzt das Claude Agent SDK und läuft über den API-Key der jeweiligen Person. Powered by Claude.

Namensgebung, Gestaltung und Nutzung orientieren sich an diesen Anthropic-Quellen:
- [Branding guidelines des Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview#branding-guidelines): eigener Name und eigene Gestaltung, kein „Claude Code", keine nachgeahmte Optik; „Powered by Claude" ist als Zusatz erlaubt
- [Commercial Terms](https://www.anthropic.com/legal/commercial-terms) und [Credit Terms](https://www.anthropic.com/legal/credit-terms)
- [Usage Policy](https://www.anthropic.com/legal/aup)
- [Claude Agent SDK Überblick](https://code.claude.com/docs/en/agent-sdk/overview)

Claude ist eine Marke von Anthropic.

## Umgebungsvariablen
| Variable | Wirkung |
|---|---|
| `SACA_LANG` | Sprache der Oberfläche: `en` (Standard) oder `de` (setzt der Launcher) |
| `SACA_MODEL` | Startmodell (`sonnet`, `opus`, `haiku`) |
| `SACA_BUDGET_USD` | Sitzungsbudget |
| `SACA_AUTONOMOUS=1` | mit Modus „Autonom“ starten |
| `SACA_GITHUB=1` und `GH_TOKEN` | GitHub-Zugang für den Agenten (beides nötig) |
| `SACA_ALLOWED_DOMAINS` | weitere Domains für die Sandbox, mit Komma getrennt |
| `SACA_GIT_NAME`, `SACA_GIT_EMAIL` | git-Identität für Commits des Agenten, wenn keine eigene konfiguriert ist (setzt der Launcher aus dem GitHub-Konto) |
