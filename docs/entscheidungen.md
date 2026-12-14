# Entscheidungen

| Datum | Entscheidung | Grund |
|---|---|---|
| 2026-12-11 | Arbeitsname `saca` für Paket und Befehl | Projektauftrag nennt den Namen Platzhalter |
| 2026-12-11 | Entwicklung und Tests in WSL2 (Ubuntu 24.04) | Auftrag: Windows nur über WSL2 |
| 2026-12-11 | Start im aktuellen Ordner, Vertrauensstatus pro Ordner gespeichert, zusätzlich Projekt-Shortcuts (`saca add/list/open`) | Entscheidung des Auftraggebers, beantwortet die offene Frage aus Projektauftrag 5 |
| 2026-12-11 | Zusätzliche Module `agent.py` (SDK-Adapter) und `ui.py` | Testbarkeit ohne Key, saubere Trennung der Oberfläche |

## Abweichungen zwischen Auftrag und SDK-Doku (Stand 2026-12-11)
Quelle: code.claude.com/docs/en/agent-sdk (Python-Referenz). **Gegenprüfung mit installiertem SDK 0.2.192:** `SandboxSettings` enthält `failIfUnavailable` und `credentials.envVars` (die Online-Doku war hier veraltet). `SystemMessage` (init) enthält `apiKeySource` (siehe `architektur.md`, Absicherung gegen Login-Fallback). Die übrigen Punkte unten sind noch nicht gegengeprüft.

- `failIfUnavailable` fehlt im `SandboxSettings`-TypedDict der Online-Doku, ist im installierten SDK aber vorhanden. Python-Standard: aus (Befehle laufen unsandboxed mit Warnung). Wir setzen es explizit auf `True`.
- `allowUnsandboxedCommands` hat den Standard `True`. Wir setzen explizit `False`.
- `sandbox.credentials.envVars` fehlt in der Online-Doku, existiert aber im installierten SDK. Format des Eintrags und Modus `deny` in Meilenstein 3 prüfen; Test, dass `env` im Agenten den Key nicht zeigt.
- `/compact`: nicht als Nachricht dokumentiert. Dokumentiert sind `/clear`, `/reset`, `/new` (ConversationResetMessage) sowie das `compact_boundary`-System-Event und der `PreCompact`-Hook. Muss mit echtem Key getestet werden.
- Kein dokumentierter Schalter gegen einen Fallback auf einen vorhandenen claude.ai-Login. Wir neutralisieren die Env-Variablen und prüfen `apiKeySource` der init-Nachricht. Ob der gebündelte CLI-Prozess trotzdem einen Login nutzen kann, ist mit echtem Key zu testen (z. B. mit ungültigem Key: muss fehlschlagen, nicht auf Login zurückfallen).
- Zusätzliche Provider-Variable zum Neutralisieren: `CLAUDE_CODE_USE_ANTHROPIC_AWS` (neben BEDROCK/VERTEX/FOUNDRY).
- Streaming mit `can_use_tool` braucht in Python einen Dummy-`PreToolUse`-Hook, damit der Stream offen bleibt.
- `setting_sources=["project"]` ist korrekt, `[]` deaktiviert alle Quellen (erst ab SDK > 0.1.59).
- `max_budget_usd` zählt nur die aktuelle Anfrage, nicht wiederhergestellte Sitzungssummen: Sitzungsbudget daher selbst in `costs.py` führen.
- `interrupt()` nur im Streaming-Modus. Danach mit `receive_response()` leeren.
- `ModelUsage` hat camelCase-Schlüssel (`costUSD`, `inputTokens`, ...).

## Offen
- Realtest mit echtem Key (`realtest.md`), erwartet ab dem 14.12.2026.
- Sandbox-Härtung: `denyRead` für `~/.ssh`, `~/.aws`, `~/.gnupg` und Einschränkung des Netzwerks. Empfehlung: ja, nach dem Realtest, weil das Format der Optionen dann gegen die echte Sandbox geprüft werden kann.
- Kosten-/Limit-Balken: Das SDK liefert nur Kosten pro Sitzung, keine Abo-Limits. Der Balken läuft gegen das eigene Sitzungsbudget.
- Endgültiger Name, Logo und Texte (der Name `saca` ist ein Platzhalter) und Freigabe vor einer Veröffentlichung.
- Verteilung: Python-Paket (`pipx install`). Keine `.exe`, weil das SDK samt CLI nicht weiterverteilt werden soll (Projektauftrag 2.7) und die Sandbox unter Windows nicht verfügbar ist.
- Rechtliche Anmerkung zu Wettbewerbsklauseln (Projektauftrag 2.1) ist nicht verbindlich geklärt.

## Design-Leitlinie (Oberfläche)
Schlicht und modern, in der Anmutung der Code-Ansicht der Claude-Desktop-App, aber eigenständig (Projektauftrag 2.3: keine nachgeahmte Optik, kein Logo/ASCII-Art von Claude Code):
- viel Weißraum, wenige Farben (eine eigene Akzentfarbe, gedämpfte Grautöne), keine Rahmen-Orgie
- Tool-Aufrufe als einzeilige, einklappbare Zeilen (Name + Kurzargument + Status), Details nur bei Bedarf
- Streaming-Text ruhig, Markdown über `rich`
- Fußzeile mit Modell, Ordner und Kostenbalken (Sitzungsbudget), dezent

## Stand Meilenstein 2 (2026-12-11)
- Zusätzlich zu den Variablen aus Projektauftrag 3.1 wird `ANTHROPIC_BASE_URL` für den Agent-Prozess geleert, damit der Key nicht an einen fremden Endpunkt geht (Projektauftrag 2.8). Wer bewusst einen Proxy nutzt, braucht dafür später eine explizite Einstellung.
- Bis zur Rechteschicht (Meilenstein 3) sind nur `Read`, `Glob`, `Grep` vorab erlaubt. Alles andere wird vom SDK abgelehnt. Bash und Schreibzugriffe folgen mit `can_use_tool` und Sandbox.
- Eingaben im REPL liegen nur im Speicher (keine Verlaufsdatei).
- Test mit Fake-Key gegen das echte SDK: `apiKeySource` kommt als `ANTHROPIC_API_KEY` an, ein 401 erscheint als `authentication_failed` ohne Key im Text. Mit echtem Key noch zu prüfen: Streaming, Kosten, ob ein vorhandener claude.ai-Login trotz geleerter Variablen ignoriert wird (der Guard bricht in dem Fall ab).

## Stand Meilenstein 3 (2026-12-11)
- Neue Datei `sandbox.py` (Voraussetzungsprüfung `bubblewrap`/`socat` mit verständlicher Meldung statt SDK-Fehler).
- `allowed_tools=[]`: auch Lesezugriffe laufen über `can_use_tool`, damit Pfade außerhalb des Projekts nachfragen.
- Offen für dich: Sollen wir Sandbox-Lesezugriffe auf `~/.ssh`, `~/.aws`, `~/.gnupg` sperren und das Netzwerk einschränken? Ich würde `denyRead` für diese Ordner empfehlen.

## Stand Meilenstein 4 (2026-12-11)
- Das Budget zählt über den ganzen Programmlauf: `/clear` startet eine neue Unterhaltung, aber bereits Ausgegebenes bleibt angerechnet (sonst ließe sich das Limit mit `/clear` umgehen).
- Bei 80 % Warnung, bei 100 % werden weitere Anfragen clientseitig gesperrt. `/budget <usd>` erhöht oder senkt das Limit. Zusätzlich wird `max_budget_usd` (Restbudget) beim Verbinden an das SDK gegeben. Es zählt laut Doku nur die laufende Anfrage und ist eine Schätzung.
- Statuszeile (immer sichtbar): Modell, Ordner, Balken, Prozent, Kosten. Balken wird bei 80 % gelb, bei 100 % rot.
- Neuer Befehl `/budget` (nicht im Auftrag, aber für das einstellbare Budget nötig). `demo` ist als Projektname reserviert.
- `/compact` und `/resume` folgen in Meilenstein 5.
- Mit echtem Key zu prüfen: ob `total_cost_usd` nach `resume` (Budgetänderung) bei 0 oder beim wiederhergestellten Wert beginnt. Wir gehen von 0 aus. Weicht es ab, zählt das Budget kurzzeitig falsch.

## Realtest 14.12.2026 und Modus „Autonom“
Erster Test mit echtem Key (Testprojekt angelegt, Bericht der Agent-Sitzung in `realtest.md` im lokalen Ordner, von Haiku verfasst, daher nur als Hinweis gewertet). Befunde:
- Trotz „für diese Sitzung erlauben“ wurde ständig gefragt. Ursache: Bash-Freigaben galten nur für den exakten Befehlstext, Datei-Tools wurden einzeln gemerkt. Neu: Freigabe nach Befehlsanfang, Datei-Tools als Gruppe (Projektauftrag 3.3).
- Der Agent konnte nicht selbst testen: Netz ohne Domainliste praktisch gesperrt, `~/.cache/pip` in der Sandbox nicht beschreibbar, `python3-tk` fehlt in der Distribution, `sudo` ist in der Sandbox gesperrt (gewollt).
- Der Agent kannte Budget und Sandbox-Grenzen nicht, weil saca sie nicht mitteilt. Neu: Hinweis per `system_prompt.append`.
- Gewollt und unverändert: `.claude/` in der Sandbox schreibgeschützt, Zugangsdaten (SSH, Cloud) versteckt, kein `sudo`.

Entscheidung (Nutzer, 14.12.2026): Ziel ist ein Arbeiten ohne ständige Rückfragen, mit Tests, Doku und GitHub-Push durch den Agenten. Umsetzung als zwei Schalter, beide Standard aus: Modus „Autonom“ (Projektauftrag 3.3a) und GitHub-Zugang (3.3b). `bypassPermissions` bleibt ausgeschlossen, die Sandbox bleibt die Grenze. Push mit Geländern: kein Force-Push, kein Löschen von Remote-Branches, kein direkter Push auf `main`/`master`.

Laut SDK-Doku nicht gesichert und im nächsten Realtest zu prüfen:
- ~~Ob das Python-SDK `sandbox.credentials` und `sandbox.filesystem` durchreicht~~: geprüft am Code von `claude-agent-sdk` 0.2.193, der ganze `sandbox`-Block (auch `credentials`, `network`, `filesystem`) landet in `--settings`. Offen bleibt, ob die CLI ihn durchsetzt: Realtest Punkt 5 und 27 (`env` zeigt den Key nicht) sind Pflicht.
- Wie eine Netzanfrage an eine nicht erlaubte Domain im Modus `default` behandelt wird (Weg über `can_use_tool` ist nicht dokumentiert).
- Ob ein in einem Befehl gestarteter Server in späteren Befehlen erreichbar ist.

## Umsetzung Meilensteine 6–8 (14.12.2026)
- Sitzungsfreigabe bei Bash nach Befehlsanfang: erstes Wort, bei `git`, `npm`, `pip`, `uv`, `cargo`, `go`, `docker`, `make`, `gh` u. a. die ersten zwei Wörter, bei `python -m X` drei. Wrapper (`bash -c`, `sh`, `eval`, `exec`, `env`, `sudo`, `xargs`, `nohup`, `timeout`) und Befehlsersetzung werden nie gemerkt, weil sie beliebige Befehle verstecken können.
- Eigene Umsetzung statt SDK-`updated_permissions` mit `destination="session"`: dessen Verhalten innerhalb eines Laufs ist nicht dokumentiert.
- „Autonom“ erlaubt in `can_use_tool` alles im Projektordner außer `WebFetch` (läuft außerhalb der Sandbox, Datenabfluss möglich; Freigabe pro Host merkbar). Zusätzlich `autoAllowBashIfSandboxed: true`.
- `/autonom` startet den SDK-Client neu (mit `resume`), weil Sandbox-Optionen nur beim Verbinden gelten.
- GitHub-Token als `GH_TOKEN`, git-Anmeldung über `GIT_CONFIG_COUNT`/`credential.https://github.com.helper`, der das Token aus der Umgebung liest. So entsteht keine Datei mit dem Token. `GIT_TERMINAL_PROMPT=0`, damit git nie interaktiv fragt.
- Push-Geländer prüfen den aktuellen Branch des Projektordners (`git rev-parse`), wenn kein Ziel angegeben ist. Ist er nicht ermittelbar, wird abgelehnt (fail closed). Wechselt der Agent im selben Befehl den Ordner, kann die Prüfung danebenliegen: daher der Hinweis auf Branch-Schutz bei GitHub.
- Launcher: GitHub-Verbindung über `gh auth token` der Windows-CLI oder ein eingegebenes Token, Prüfung über `GET https://api.github.com/user`. `git` ist jetzt Pflichtpaket der Einrichtung (ohne git kann der Agent nicht committen), `python3-tk` und `gh` optional.

## Zweiter Realtest-Bericht (14.12.2026, Agent mit Sonnet)
- Rückfragen und Netz waren kein Thema mehr. Offen gemeldet:
- Display: `tk.Tk()` erreicht `:0` nicht, weil die Sandbox ein eigenes Netz hat und Unix-Sockets unter Linux nicht freigegeben werden. **Entscheidung:** kein Zugriff auf das echte Display (`allowAllUnixSockets` würde auch Docker- oder SSH-Agent-Sockets öffnen). Stattdessen optional `xvfb` (virtuelles Display im selben Befehl) über den neuen Einrichtungsschritt „Werkzeuge für Tests“, Screenshots z. B. mit Pillow. Im Realtest prüfen.
- `curl` fehlte in der Distribution: kommt mit demselben optionalen Schritt.
- Kein Repository im Testordner: Der Agent soll `git init` selbst ausführen; ein GitHub-Repository legt er nur nach Rückfrage an.
- Gewollt und unverändert: kein `sudo`; `.claude/settings.json`, `.claude/skills`, `.claude/hooks` sowie `.bashrc`, `.mcp.json`, `.vscode` sind für Sandbox-Befehle gesperrt bzw. Platzhalter. Sonst könnte ein Agent (etwa nach einer Prompt-Injection) dauerhafte Hooks oder Freigaben anlegen. Skills und Hooks legt die Person selbst an.

## Dritter Realtest-Bericht (14.12.2026, 0.2.1)
- Realtest Nr. 27 bestanden: `ANTHROPIC_API_KEY` ist in der Sandbox nicht sichtbar. Sichtbar waren `GH_TOKEN` (gewollt, mit GitHub-Zugang; hier das CLI-Token `gho_…` für alle Repos) und `CLAUDE_CODE_MESSAGING_TOKEN` (von der CLI selbst, Nachrichten zwischen Sitzungen). Neu: Letzterer per `deny` ausgeblendet; laut Doku ist die Anmeldung damit unter Linux/WSL2 optional.
- Realtest Nr. 26 nicht bestanden: `example.com` antwortete trotz Netzliste mit 200. Laut Doku gehen unbekannte Hosts ohne `strictAllowlist` in den Freigabeablauf; im Modus „Autonom“ hat unsere Rechteschicht sie sehr wahrscheinlich durchgelassen (welcher Tool-Name dabei ankommt, ist nicht dokumentiert). Neu: `network.strictAllowlist: true`, abgelehnte Hosts melden laut Doku `CONNECT tunnel failed, response 403`.
- `mask` für `GH_TOKEN` zurückgestellt: braucht `network.tlsTerminate`, git über HTTPS ist dafür nicht dokumentiert. Eigener Test nötig.

## Absturz bei Ctrl+C (14.12.2026, 0.2.2)
- Bericht: Ein Server-/GUI-Test hing, Ctrl+C brach ab, danach `CLIConnectionError: Cannot write to terminated process (exit code: 0)`.
- Ursache: Das SDK startet die CLI ohne eigene Prozessgruppe (`anyio.open_process` ohne `start_new_session`, keine Option dafür). Ctrl+C im Terminal schickt SIGINT an die ganze Vordergrundgruppe, also auch an die CLI. Nachgestellt mit einem Pseudo-Terminal: Kindprozess stirbt.
- Lösung: Während einer Antwort schaltet `keyboard.py` ISIG/ICANON/ECHO aus und liest Ctrl+C selbst (`interrupt()`); Rückfragen pausieren den Leser. Nachgestellt: Kindprozess überlebt. Ohne Terminal bleibt der SIGINT-Handler.
- Netz unter dem Netz: `CLIConnectionError` beim Senden führt zu einem neuen Client mit `resume` der letzten Sitzung und einem zweiten Sendeversuch (beim Schreiben ist noch nichts angekommen). Abbruch mitten in der Antwort: Client wird verworfen, die nächste Eingabe verbindet neu.
- Kein Patch an SDK-Interna (Prozessstart), weil das bei jedem SDK-Update brechen könnte.

## Vierter Realtest-Bericht (14.12.2026, 0.2.3)
- Nr. 28 bestanden (Push auf Feature-Branch). Nr. 29 bestanden (Push auf `main`, Force-Push, Löschen abgelehnt).
- Nr. 30: Das Test-Repo war leer, der erste Push war der Feature-Branch, `main` fehlte. Der Agent kann `main` wegen der Geländer nicht selbst anlegen. Lösung: neue Repos mit `gh repo create --add-readme` (GitHub legt `main` an); im bestehenden Test-Repo legt die Person `main` an.
- GUI: `xvfb-run` hängt in der Sandbox, auch direkt gestartetes `Xvfb` ist nicht erreichbar. Ursache: Unix-Sockets sind unter Linux in der Sandbox gesperrt, X11 braucht sie. **Entscheidung:** keine Freigabe (`allowAllUnixSockets` öffnet auch Docker- und SSH-Agent-Sockets, `excludedCommands` für `xvfb-run` wäre ein vollständiger Ausbruch, weil darin beliebiger Python-Code läuft). GUI-Logik ohne Fenster testen, Screenshots macht die Person. Der Hinweis auf `xvfb-run` aus 0.2.1 war falsch und ist entfernt.
- Lücke gefunden: Die Geländer galten nur für `git push`; mit dem Token ginge dasselbe über `gh api`. Neu: `gh`-Geländer (Merge, Repo löschen, Branches/Branch-Schutz per API).
- Nr. 33 (Ctrl+C) kann der Agent nicht selbst testen; das muss die Person tun.

## Fünfter Realtest-Bericht (14.12.2026, 0.2.4)
- Nr. 30 bestanden (`gh pr create`, PR #1 im Test-Repo), nachdem `main` existierte und ein Commit Unterschied machte.
- Nr. 34 nicht bestanden: `gh pr merge 999` und `gh api` DELETE auf einen nicht vorhandenen Branch kamen bis GitHub durch (dort nur an den Dummy-Zielen gescheitert). Ursache vermutlich Schreibweisen, die der Token-Parser nicht kannte (z. B. Optionen vor dem Unterbefehl, Variablen oder `timeout` davor). Neu: textbasierte Erkennung über die ganze Zeile und jedes Kettenglied; lieber ein Fehlalarm als ein Durchrutschen. Getestet mit 14 Varianten.
- Keine git-Identität in der Sandbox (`.git/config` gesperrt). Neu: `SACA_GIT_NAME`/`SACA_GIT_EMAIL` vom Launcher (GitHub-Login, noreply-Adresse mit Konto-ID), saca setzt daraus `GIT_AUTHOR_*`/`GIT_COMMITTER_*`, aber nur, wenn `git config user.email` leer ist.
- Standard-Branch des Test-Repos ist noch der Feature-Branch: Einstellung auf GitHub, nicht Sache von saca.
