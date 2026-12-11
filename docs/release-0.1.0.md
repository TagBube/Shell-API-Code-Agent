# Shell API Code Agent 0.1.0 (Vorabversion)

Erste Version mit **Windows-Installer**. Weiterhin nicht mit einem echten API-Key geprüft (Realtest ab 14.12., siehe `docs/realtest.md`).

**Neu**
- Windows-Launcher: eigenes Fenster, Projektübersicht, Terminal-Tabs, Einstellungen mit mehreren API-Schlüsselprofilen, Einrichtungs-Assistent für WSL2 und Sandbox, Updater über die GitHub-Releases.
- Startmodell und Budget per `SACA_MODEL` und `SACA_BUDGET_USD`.

**Dateien**
- `saca-setup-0.1.0.exe`: Installer für Windows (pro Benutzer, unsigniert, SmartScreen-Warnung).
- `saca-0.1.0-py3-none-any.whl`: Python-Paket für Linux, macOS und WSL2.

**Hinweise**
- Inoffizielles Projekt, nicht von Anthropic. Eigener API-Key nötig.
- Der Agent läuft aus Sicherheitsgründen in WSL2, der Launcher ist Fenster und Einrichtung.
- Bitte zuerst mit Testordner und kleinem Budget ausprobieren.
