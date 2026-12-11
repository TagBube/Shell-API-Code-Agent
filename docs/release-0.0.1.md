# saca 0.0.1 (Vorabversion)

Erste lauffähige Version von **Shell API Code Agent (`saca`)**: eine Terminal-Oberfläche für das Claude Agent SDK. Powered by Claude. Inoffizielles Projekt, nicht von Anthropic entwickelt oder unterstützt.

## Enthalten
- Anmeldung nur über den eigenen API-Key (Umgebungsvariable, Schlüsselbund oder Abfrage), kein Fallback auf einen claude.ai-Login
- Interaktive Sitzung mit Streaming, sichtbaren Tool-Aufrufen und Rückfragen vor Änderungen
- Sandbox für Shell-Befehle, Pfadwächter, `git push`-Sperre, Vertrauensabfrage pro Ordner
- Befehle `/help /model /clear /cost /status /budget /compact /resume /exit`
- Sitzungsbudget (Standard 2 $) mit Warnung bei 80 %, Sperre bei 100 % und Balken in der Statuszeile
- Projekt-Shortcuts (`saca add`, `saca <name>`)
- `saca demo`: Oberfläche ohne Key ausprobieren

## Wichtig
Diese Version ist **noch nicht mit einem echten API-Key getestet**. Offen sind unter anderem Sandbox gegen echte Ausbrüche, Kostenwerte und `/compact`. Siehe `docs/realtest.md`. Bitte nur mit Testordner und kleinem Budget verwenden.

## Installation
Python 3.10+, Linux/macOS oder Windows über WSL2 (dort `bubblewrap` und `socat`):

```bash
pipx install https://github.com/TagBube/Shell-API-Code-Agent/releases/download/v0.0.1/saca-0.0.1-py3-none-any.whl
saca demo
```

Die Nutzung unterliegt Anthropics Commercial Terms. Das SDK wird als Abhängigkeit installiert und ist nicht Teil dieses Repos.
