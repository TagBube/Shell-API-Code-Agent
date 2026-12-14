# Shell API Code Agent 0.2.5 (Vorabversion)

Ergebnis des ersten Realtests mit echtem API-Key (14.12.2026): weniger Rückfragen, ein Agent, der selbst testet, und optionaler GitHub-Zugang mit Geländern.

**Neu**
- „Für diese Sitzung erlauben“ gilt bei Shell-Befehlen für den Befehlsanfang (z. B. alle `pytest …`), Datei-Tools teilen sich eine Freigabe.
- Modus „Autonom“ (Schalter in den Einstellungen, `/autonom an|aus`): keine Rückfragen im Projektordner. Die Sandbox bleibt strikt, Pfade außerhalb und Webabrufe fragen weiter.
- Strikte Netzliste für die Sandbox (pip, npm, optional GitHub, erweiterbar) und beschreibbarer pip-Cache.
- Das Modell erfährt Modell, Budget und Sandbox-Grenzen und soll nach Änderungen testen und die Doku pflegen.
- GitHub-Zugang (Schalter): Verbindung über die GitHub-CLI oder ein Token. Commit, Push auf Feature-Branches und Pull Requests ohne Rückfrage. Gesperrt bleiben Force-Push, Löschen von Remote-Branches, Push auf `main`/`master`, `gh pr merge`, `gh repo delete` und Branch-/Branch-Schutz-Änderungen per `gh api`. Ohne eigene git-Identität wird als GitHub-Konto (noreply) committet.
- Einrichtung installiert `git` und optional `python3-tk`, `curl`, `gh`.

**Behoben**
- Ctrl+C während einer Antwort beendete auch den Agent-Prozess; danach scheiterte jede Eingabe. Ctrl+C wird jetzt als Taste gelesen, ein beendeter Agent-Prozess wird neu verbunden.
- Schalter in den Einstellungen waren viel zu breit; „Bei GitHub anmelden“ übernimmt die Anmeldung jetzt automatisch.

**Grenzen**
- GUI-Tests mit Fenster und Screenshots sind in der Sandbox nicht möglich (keine Unix-Sockets, bewusst).
- Mit GitHub-Zugang ist `GH_TOKEN` für Sandbox-Befehle sichtbar. Empfohlen: ein fein granuliertes Token nur für ausgewählte Repos und ein Branch-Schutz für `main` auf GitHub.

**Dateien:** `saca-setup-0.2.5.exe` (Windows-Installer, unsigniert, SmartScreen-Warnung) und `saca-0.2.5-py3-none-any.whl`.
Realtest-Stand: `docs/realtest.md`. Inoffizielles Projekt, nicht von Anthropic.
