# Shell API Code Agent 0.2.5 (Vorabversion)

Ergebnis des ersten Realtests mit echtem Key: weniger Rückfragen, ein Agent, der selbst testen kann, und optionaler GitHub-Zugang.

**Neu**
- „Für diese Sitzung erlauben“ gilt bei Shell-Befehlen für den Befehlsanfang (z. B. alle `pytest …`), Datei-Tools teilen sich eine Freigabe.
- Modus „Autonom“ (Schalter in den Einstellungen, `/autonom an|aus`): keine Rückfragen im Projektordner. Die Sandbox bleibt strikt.
- Netzliste für die Sandbox (pip, npm, optional GitHub, erweiterbar) und beschreibbarer pip-Cache.
- Das Modell erfährt Modell, Budget und Sandbox-Grenzen und soll nach Änderungen testen und die Doku pflegen.
- GitHub-Zugang (Schalter): Verbindung über die GitHub-CLI oder ein Token. Push auf Feature-Branches und Pull Requests; Force-Push, Löschen von Remote-Branches und Push auf `main`/`master` bleiben gesperrt.
- Einrichtung installiert `git` (sowie optional `python3-tk`, `curl` und `gh`) in der Linux-Umgebung. GUI-Tests mit Fenster sind in der Sandbox nicht möglich.

**Dateien:** `saca-setup-0.2.5.exe` (Windows-Installer, unsigniert, SmartScreen-Warnung) und `saca-0.2.5-py3-none-any.whl`.
Die neuen Schalter sind **noch nicht mit echtem Key geprüft** (Realtest Punkte 21–32 in `docs/realtest.md`). Inoffizielles Projekt, nicht von Anthropic.
