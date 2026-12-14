# Changelog

## [Unreleased]

## [0.2.5] - 2026-12-14
- fix: `gh`-Geländer griffen im Realtest nicht (`gh pr merge`, Branch löschen per `gh api` kamen bis GitHub durch). Die Erkennung prüft jetzt den Befehlstext statt einzelner Tokens und erkennt auch `gh -R o/r pr merge`, `GH_PAGER=cat gh …`, `timeout 30 gh …`, `bash -c "gh …"` und `-X delete`
- feat: Mit GitHub-Zugang und ohne eigene git-Identität in WSL committet der Agent als GitHub-Konto (Login und `…@users.noreply.github.com`), weil `.git/config` in der Sandbox schreibgeschützt ist

## [0.2.4] - 2026-12-14
- fix: Hinweis auf `xvfb-run` entfernt: In der Sandbox hängt jedes X-Display, auch ein virtuelles, weil Unix-Sockets gesperrt sind. Das Modell testet GUI-Logik ohne Fenster; `xvfb` wird nicht mehr installiert
- feat: GitHub-Geländer auch für die GitHub-CLI: `gh pr merge`, `gh repo delete`, Branches über `gh api` ändern/löschen, `main`/`master` per API anlegen und Branch-Schutz ändern sind gesperrt
- feat: Hinweis an das Modell: neue Repositories mit `gh repo create --private --add-readme`, damit `main` existiert; Pull Requests gegen den Standard-Branch

## [0.2.3] - 2026-12-14
- fix: Ctrl+C während einer Antwort beendete auch den Agent-Prozess (gleiche Prozessgruppe), danach scheiterte jede Eingabe mit `CLIConnectionError: Cannot write to terminated process`. Während einer Antwort liest saca Ctrl+C jetzt als Taste (Signaltasten des Terminals aus) und unterbricht über `interrupt()`
- fix: Ist der Agent-Prozess trotzdem beendet, verbindet saca bei der nächsten Eingabe neu und setzt die Unterhaltung fort
- feat: Hinweis an das Modell: hängende Befehle (Server, GUI, Netz) mit `timeout` begrenzen, Hintergrundprozesse im selben Befehl beenden

## [0.2.2] - 2026-12-14
- fix: Netzliste der Sandbox ist jetzt strikt (`strictAllowlist`): im Realtest war `example.com` trotz Liste erreichbar, weil unbekannte Hosts in den Freigabeablauf gingen und „Autonom“ sie durchließ
- fix: `CLAUDE_CODE_MESSAGING_TOKEN` der CLI ist für Sandbox-Befehle ausgeblendet
- feat: Launcher zeigt, ob GitHub über den CLI-Login (alle Repositories) oder ein eigenes Token verbunden ist

## [0.2.1] - 2026-12-14
- fix: Schalter in den Einstellungen waren viel zu breit (Label-Spalte)
- fix: „Bei GitHub anmelden“ übernimmt die CLI-Anmeldung danach automatisch; ist die CLI schon angemeldet, wird sofort verbunden
- feat: optionaler Einrichtungsschritt „Werkzeuge für Tests“ (xvfb, curl, gh, python3-tk), blockiert die Einrichtung nicht
- feat: Hinweis an das Modell: GUI-Tests und Screenshots über `xvfb-run` im selben Befehl, `git init` bei fehlendem Repository, neues GitHub-Repository nur nach Rückfrage

## [0.2.0] - 2026-12-14
- feat: „Für diese Sitzung erlauben“ gilt bei Shell-Befehlen für den Befehlsanfang (z. B. alle `pytest …`), Datei-Tools teilen sich eine Freigabe. Befehle mit `$(…)`, Backticks oder Wrappern (`bash -c`, `sudo` …) werden nie gemerkt
- feat: Modus „Autonom“ (`/autonom an|aus`, `SACA_AUTONOMOUS=1`, Schalter im Launcher): keine Rückfragen im Projektordner, Sandbox bleibt strikt, außerhalb und `WebFetch` fragen weiter
- feat: Netzliste für die Sandbox (pip, npm, optional GitHub, erweiterbar mit `SACA_ALLOWED_DOMAINS`) und beschreibbarer pip-Cache `~/.cache/saca/pip`
- feat: Hinweis an das Modell (Modell, Restbudget, Freigabemodus, Sandbox-Grenzen, testen und Doku pflegen)
- feat: GitHub-Zugang (`SACA_GITHUB=1` + `GH_TOKEN`, Launcher: „Von GitHub-CLI übernehmen“, „Bei GitHub anmelden“, Token eingeben): Push auf Feature-Branches erlaubt; Force-Push, Löschen von Remote-Branches und Push auf `main`/`master` bleiben gesperrt
- feat: `/status` und Statuszeile zeigen Freigabemodus und GitHub-Zugang
- feat: Launcher-Einrichtung installiert zusätzlich `git` (Pflicht) sowie `python3-tk` und `gh` (optional)
- docs: Projektauftrag um Modus „Autonom“ (3.3a), GitHub-Zugang (3.3b) und Meilensteine 6–8 erweitert; Realtest-Befunde vom 14.12.2026 in `docs/entscheidungen.md`

## [0.1.3] - 2026-12-11
- fix: Die gepackte Exe startete keine Terminal-Sitzung (Exit-Code `0xC000013A`), weil `OpenConsole.exe` und `winpty-agent.exe` von pywinpty im Paket fehlten. Der Build nimmt sie jetzt mit auf und prüft das Paket; neuer Selbsttest `saca-launcher.exe --selftest` (schreibt `selftest.txt` im Einstellungsordner)
- fix: Endet der Prozess, bevor die Oberfläche die Sitzungs-ID kennt, blieb das Terminal leer und ohne Meldung; das Ende wird jetzt nachgeliefert
- feat: Diagnose für Sitzungen, die sofort enden (Exit-Code, Ausgabe, `wsl --version`); Knopf „Diagnose kopieren“ im Ende-Banner; ein stiller zweiter Startversuch, falls WSL noch hochfährt

## [0.1.2] - 2026-12-11
- fix: Demo und Sitzungen endeten sofort, wenn `saca` unter einem anderen Linux-Benutzer installiert war als dem späteren Standardbenutzer. Nach der Ubuntu-Installation wird WSL jetzt komplett neu gestartet (`wsl --shutdown`) und der Benutzer geprüft; greift das nicht, zeigt der Assistent „Jetzt neu starten“. Vor jeder Sitzung wird geprüft, ob `saca` in der Distribution vorhanden ist
- feat: der Neustart-Dialog erscheint nach der WSL-Aktivierung automatisch; das Ende-Banner zeigt den Exit-Code

## [0.1.1] - 2026-12-11
- fix: Launcher-Einrichtung auf frischem Windows: WSL-Feature, Neustart (Knopf „Jetzt neu starten“) und Ubuntu-Installation sind getrennte Schritte; nach dem Neustart geht es bei der Distribution weiter, statt wieder „WSL installieren“ zu zeigen. Ubuntu wird ohne interaktive Benutzerabfrage eingerichtet (Benutzer `saca`)

## [0.1.0] - 2026-12-11
- feat: Launcher: Updater in den Einstellungen (sucht auf der GitHub-Releases-Seite nach `saca-setup-<version>.exe`, lädt nur von dort, prüft die SHA-256-Prüfsumme sofern GitHub sie liefert, startet den Installer); Credits für die TagBube-Organisation im Über-Tab
- feat: Windows-Launcher (`launcher/`): eigenes Fenster mit Projekte-Übersicht, Einstellungen mit API-Schlüsselprofilen (Windows-Anmeldeinformationsspeicher), Einrichtungs-Assistent für WSL2 und Terminal-Tabs; Installer `saca-setup-<version>.exe` (Inno Setup, pro Benutzer)
- feat: Startmodell und Budget über `SACA_MODEL` und `SACA_BUDGET_USD`
- chore: Version 0.1.0
- feat: `/compact` und `/resume`, README nach Auftrag (Projektauftrag liegt jetzt in `docs/projektauftrag.md`) (Meilenstein 5)
- fix: ohne Terminal keine Key- oder Vertrauensabfrage, sondern klare Fehlermeldung
- feat: Befehle `/help /model /clear /cost /status /budget /exit` mit Vorschlag bei Tippfehlern (Meilenstein 4)
- feat: Sitzungsbudget (Standard 2 $) mit Warnung bei 80 %, Sperre bei 100 % und Fortschrittsbalken in der Statuszeile
- feat: `saca demo`: Oberfläche ohne API-Key ausprobieren (Skript, kein Netz)
- feat: Rechteschicht mit Rückfragen, Pfadwächter, `AskUserQuestion`, `git push`-Hook, Sandbox-Optionen und Vertrauensabfrage mit Dateiliste (Meilenstein 3)
- feat: Key-Auflösung (Env, Schlüsselbund, Abfrage), Env-Bereinigung und Prüfung von `apiKeySource` (Meilenstein 2)
- feat: SDK-Adapter mit Fake-Backend für Tests, Streaming-REPL, ruhige Oberfläche (`ui.py`)
- feat: Projekt-Shortcuts (`saca add/list/remove/<name>`) und Vertrauensabfrage pro Ordner
- chore: Repo-Gerüst angelegt (Meilenstein 1)
