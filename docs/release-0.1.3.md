# Shell API Code Agent 0.1.3 (Vorabversion)

Erste Version, die auf einem frischen Windows-PC komplett durchläuft (WSL, Neustart, Ubuntu, Demo).

**Fixes seit 0.1.0**
- Einrichtung: WSL-Aktivierung, Neustart (Knopf „Jetzt neu starten“) und Ubuntu-Installation sind getrennte Schritte; Ubuntu wird ohne Benutzerabfrage eingerichtet.
- Sitzungen endeten sofort, weil im Paket `OpenConsole.exe` fehlte (Code `0xC000013A`).
- Leeres Terminal ohne Meldung, wenn der Prozess sehr früh endete.
- Diagnose-Knopf im Ende-Banner, `saca-launcher.exe --selftest`.

**Dateien:** `saca-setup-0.1.3.exe` (Windows-Installer, unsigniert, SmartScreen-Warnung) und `saca-0.1.3-py3-none-any.whl`.
Weiterhin **nicht mit echtem API-Key geprüft** (Realtest, siehe `docs/realtest.md`). Inoffizielles Projekt, nicht von Anthropic.
Frühere Vorabversionen 0.1.0 bis 0.1.2 enthalten die oben genannten Fehler.
