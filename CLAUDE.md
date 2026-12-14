# Shell API Code Agent (Arbeitsname `saca`)

Terminal-Oberfläche für das Claude Agent SDK, die über den API-Key der jeweiligen Person läuft. Inoffizielles Projekt, nicht von Anthropic.

Der verbindliche Projektauftrag steht in `dev-notes/projektauftrag.md` (Abschnitte 1–7). Interne Notizen (Auftrag, Entscheidungen, Realtest, Release-Entwürfe) liegen nur lokal in `dev-notes/` und sind nicht im Repo (gitignored). Öffentliche Doku: `README.md` (Englisch, Standard), `README.de.md`, `docs/security*.md`, `docs/architecture.md`; wird nicht automatisch geladen, bei Bedarf lesen.

## Befehle
- Installation: `pip install -e ".[dev]"` (Linux/macOS/WSL2, Python 3.10+)
- Tests: `pytest`
- Lint/Format: `ruff check .` und `ruff format .`
- Demo ohne Key: `saca demo` (Skript-Backend, kein Netz)
- Entwicklung unter Windows: in WSL2 (Ubuntu), venv liegt bei `~/.venvs/saca`. Die Windows-Shell hat kein Python.
- Echter Test mit Key: `dev-notes/realtest.md`

## Regeln (Kurzfassung, Details im Auftrag)
- Rechtlich (Abschn. 2): nie "Claude Code"/"Clone"/"Alternative" in Name oder Texten, keine nachgeahmte Optik, kein Code aus Claude Code, SDK/CLI nicht ins Repo kopieren. Nur API-Key, nie claude.ai-Login oder Abo-Limits.
- Sicherheit (3.3): `can_use_tool` für Rückfragen, kein `bypassPermissions`, Sandbox strikt, API-Key nie in Logs/Fehlern/Sitzungsdateien und nicht in der Sandbox sichtbar, Vertrauensabfrage bei fremden Ordnern. Modus „Autonom“ (3.3a) und GitHub-Zugang (3.3b) sind Schalter, Standard aus; die Sandbox bleibt auch dann die Grenze.
- Auth (3.1): ohne gültigen Key kein Start; `ANTHROPIC_AUTH_TOKEN`, `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CODE_USE_BEDROCK/VERTEX/FOUNDRY` für den Agent-Prozess entfernen.
- Repo (5): Feature-Branch + PR mit Review, kleine Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`), **kein Push ohne ausdrückliche Bestätigung**.
- Tests und CI machen keine echten API-Aufrufe, das SDK wird gemockt.
- Unbekannte SDK-Funktionen in der aktuellen Doku nachschlagen, nichts erfinden. Nichts als fertig melden, was nicht getestet wurde.
- Doku und `CHANGELOG.md` bei jeder Verhaltensänderung mitpflegen.
- Antworten an den Nutzer auf Deutsch, Code und Bezeichner auf Englisch. Öffentliche Doku (README, Changelog, `docs/`) auf Englisch; `README.de.md` und `docs/security.de.md` sind die deutschen Fassungen und werden mitgepflegt. Texte der Oberfläche immer in beiden Sprachen: Launcher in `launcher/src/saca_launcher/ui/i18n.js` und `tr(en, de)` (`launcher/.../i18n.py`), Terminal-Agent über `tr(en, de)` in `src/saca/i18n.py` (Sprache per `SACA_LANG`, Standard Englisch). Texte für das Modell (Systemhinweis, Ablehnungsgründe) bleiben Englisch.

## Arbeitsweise
Meilensteine laut Projektauftrag Abschnitt 4: nach jedem anhalten, berichten, Freigabe abwarten.
