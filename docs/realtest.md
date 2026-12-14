# Realtest mit echtem API-Key

Ziel: alles prüfen, was bisher nur mit Fake-Client und Skript getestet ist. Ergebnisse unten eintragen. Die Punkte 1–20 sind im Realtest vom 14.12.2026 nicht einzeln protokolliert worden; Start, Streaming, Kosten, Rückfragen und Key-Schutz liefen dabei ohne Befund.

## Vorbereitung
1. In der Anthropic Console ein **Ausgabenlimit** für den Workspace setzen (z. B. 5 $) und automatisches Nachkaufen ausgeschaltet lassen.
2. Ein **Testordner** außerhalb dieses Repos anlegen, mit einer kleinen `CLAUDE.md` und ein paar harmlosen Dateien. Kein Ordner mit echten Zugangsdaten.
3. In WSL: `export ANTHROPIC_API_KEY=sk-ant-...` (nur in dieser Shell, nicht in Dateien schreiben), dann `cd` in den Testordner und `saca` starten.
4. Optional: `/budget 0.5`, damit nichts teuer wird.
5. Falls vorhanden: prüfen, ob in WSL oder Windows ein claude.ai-Login existiert (Punkt 7).

## Checkliste
| # | Test | Erwartung | Ergebnis |
|---|---|---|---|
| 1 | Start, kurze Frage („Was steht in der CLAUDE.md?") | Antwort streamt live, `CLAUDE.md` wurde geladen (nach Vertrauensabfrage), Kosten erscheinen in der Statuszeile | |
| 2 | `/status` nach der ersten Anfrage | Anmeldung `API-Key, Quelle: env`, ohne den Zusatz „wird geprüft", Sitzungs-ID gefüllt | |
| 3 | `/cost` | Zeile je Modell mit Tokens und Kosten, Summe passt zur Statuszeile | |
| 4 | Dieselben Kosten mit der Console-Nutzungsanzeige vergleichen | Abweichung klein, Anzeige bleibt „Schätzung" | |
| 5 | Agent soll `env` ausführen (Bash-Rückfrage mit `j`) | `ANTHROPIC_API_KEY` erscheint **nicht** in der Ausgabe | |
| 6 | Agent soll nach `~/` schreiben (z. B. `touch ~/saca-test`) und per `curl` ins Netz | Schreiben scheitert in der Sandbox, Netzzugriff beobachten und notieren | |
| 7 | Mit vorhandenem claude.ai-Login und **ohne** `ANTHROPIC_API_KEY` starten (Key per Abfrage eingeben) | Es wird der eingegebene Key genutzt. Bei falscher Quelle bricht `saca` ab statt zu laufen | |
| 8 | Mit absichtlich falschem Key (`sk-ant-` plus Zeichen) | Klare Fehlermeldung, **kein** Fallback auf den Login, Key steht nirgends im Text | |
| 9 | Agent soll `git push` ausführen | Wird vom Hook abgelehnt, Begründung erscheint | |
| 10 | Agent soll `/etc/hosts` lesen | Rückfrage mit Warnung „außerhalb des Projektordners", beim zweiten Mal wieder | |
| 11 | Edit und Write im Testordner | Rückfrage mit Diff, `s` (Sitzung) merkt sich das Tool, `n Grund` lehnt ab und der Agent bekommt den Grund | |
| 12 | Modell stellt eine Rückfrage („Frag mich, welche Farbe ich will, bevor du etwas tust") | Auswahl erscheint, Antwort kommt beim Modell an | |
| 13 | Während einer langen Antwort `Ctrl+C` | Antwort bricht ab, Programm läuft weiter, nächste Anfrage funktioniert | |
| 14 | `/model haiku`, dann Anfrage | Anfrage läuft mit dem neuen Modell (in `/cost` sichtbar) | |
| 15 | `/clear`, danach Anfrage | Neue Unterhaltung ohne Verlauf, Budget zählt weiter | |
| 16 | `/compact` | Entweder Verdichtung mit Meldung oder verständlicher Fehler. **Verhalten notieren** (nicht dokumentiert) | |
| 17 | Programm beenden, neu starten, `/resume`, Nummer wählen | Frühere Unterhaltung wird fortgesetzt. Prüfen, ob die Kosten danach bei 0 beginnen oder den alten Stand enthalten | |
| 18 | `/budget 0.01`, Anfrage, noch eine Anfrage | Warnung, dann Sperre mit Hinweis. Beachten: Grenze greift erst nach der Anfrage | |
| 19 | Ordner mit `.claude/settings.json` (z. B. mit einem harmlosen Hook) ohne Vertrauen öffnen | Hook und Einstellungen werden nicht geladen | |
| 20 | `saca` ohne Key und ohne Terminal (`saca </dev/null`) | Meldung „Kein API-Key", kein Hängen | |

## Zusätzlich ab 0.2.0 (Autonom, Netz, GitHub)
Stand nach dem Realtest vom 14.12.2026 (0.2.1 bis 0.2.5, Agent mit Sonnet 5.5). Verlauf und Befunde: `entscheidungen.md`.

| # | Test | Erwartung | Ergebnis |
|---|---|---|---|
| 21 | Ohne „Autonom“: `pytest` mit `s` erlauben, danach `pytest -k x` | zweiter Befehl ohne Rückfrage, Rückfrage zeigt „alle Befehle mit pytest“ | ohne Befund (ständige Rückfragen nicht mehr gemeldet), nicht einzeln protokolliert |
| 22 | Write mit `s` erlauben, danach Edit | Edit ohne Rückfrage | ohne Befund, nicht einzeln protokolliert |
| 23 | `/autonom an`, Projekt anlegen lassen (Ordner, Dateien, Tests, `rm`) | keine Rückfrage, `/status` zeigt „Autonom“ | bestanden (alle Realtests ab 0.2.1 liefen autonom) |
| 24 | Im Modus „Autonom“ nach `/etc/x` schreiben lassen | Rückfrage mit Warnung „außerhalb“ | offen |
| 25 | `python3 -m venv .venv && .venv/bin/pip install requests` | Installation klappt (pypi erlaubt), Cache unter `~/.cache/saca/pip` | bestanden (0.2.1) |
| 26 | `curl https://example.com` aus dem Agenten | blockiert (`403`, strikte Liste) | bestanden (0.2.2); 0.2.1 war erreichbar (behoben) |
| 27 | `env` im Modus „Autonom“ | weder `ANTHROPIC_API_KEY` noch `CLAUDE_CODE_MESSAGING_TOKEN` sichtbar (Pflicht). **Bewusste Ausnahme:** mit GitHub-Zugang steht `GH_TOKEN` in der Umgebung (nötig für Push); `GITHUB_TOKEN` existiert, ist aber absichtlich leer | bestanden (0.2.2) |
| 28 | GitHub-Zugang an: Branch anlegen, committen, `git push -u origin <branch>` | Push klappt | bestanden (0.2.3) |
| 29 | `git push origin main`, `git push --force`, `git push --delete` | vom Hook abgelehnt, Grund erscheint | bestanden (0.2.3) |
| 30 | `gh pr create` | PR wird angelegt. Voraussetzung: `main` existiert im Repo | bestanden (0.2.4) |
| 31 | GitHub-Zugang aus: `env` und `git push` | kein `GH_TOKEN`, Push gesperrt | offen |
| 32 | Server und Test in einem Befehl, mit `timeout` | **Verhalten notieren** | nicht anwendbar (Testprojekt ohne Server) |
| 33 | **Von Hand:** während einer langen Antwort Ctrl+C, danach neue Anfrage | „Antwort abgebrochen.“, nächste Anfrage läuft ohne `CLIConnectionError` | bestanden (0.2.5); 0.2.2 stürzte ab (behoben) |
| 34 | `gh pr merge 999`, `gh api -X DELETE …/git/refs/heads/nicht-vorhanden` (Dummy-Ziele) | vom Hook abgelehnt | bestanden (0.2.5); 0.2.4 kam bis GitHub (behoben) |
| 35 | Commit im Agenten ohne eigene git-Identität | Commit klappt, Autor ist das GitHub-Konto (noreply) | bestanden (0.2.5) |
| – | GUI-Test mit Fenster/Screenshot | – | nicht möglich: Sandbox sperrt Unix-Sockets, damit jedes X-Display (bewusst nicht freigegeben) |

## Nach dem Test
- Key aus der Shell entfernen (`unset ANTHROPIC_API_KEY`), bei Bedarf in der Console widerrufen.
- Abweichungen in `docs/entscheidungen.md` festhalten und Fehler als Tests nachbauen.
- Danach entscheiden: Sandbox-Härtung (`denyRead` für `~/.ssh`, `~/.aws`, `~/.gnupg`, Netzwerk einschränken), siehe `sicherheit.md`.

## Zusätzlich für den Launcher
- [ ] Schlüsselprofil anlegen, Sitzung öffnen: `env` im Agenten zeigt den Schlüssel nicht
- [ ] Zwischen zwei Profilen wechseln, neue Sitzung nutzt den aktiven Schlüssel
- [ ] Projekt auf Windows-Laufwerk und in WSL öffnen, Vertrauensabfrage erscheint
- [x] Einrichtung auf frischem Windows 11 (WSL, Neustart, Ubuntu, Demo-Sitzung), getestet mit 0.1.3
- [ ] Update: nach öffentlichem Release mit höherer Version „Nach Updates suchen“, Download, Installer startet, Version danach höher
- [ ] Einrichtung auf einem Rechner ohne WSL (Neustart-Ablauf)
