"use strict";

/* Texts of the launcher UI in English (default) and German.
   Static HTML uses data-i18n (text), data-i18n-html (text with links/code), data-i18n-ph
   (placeholder) and data-i18n-title (tooltip). Script code uses t("key", {vars}).
   Values for data-i18n-html are static strings from this file, never user input. */

const I18N = {
  en: {
    "lang.name": "English",
    "nav.projects": "Projects", "nav.settings": "Settings", "nav.about": "About",
    "tab.home": "Start", "pill.title": "Check setup",
    "pill.checking": "Checking …", "pill.ready": "Ready", "pill.todo": "Setup needed", "pill.failed": "Check failed",

    "projects.title": "Projects", "projects.sub": "Pick a project and work right in the terminal agent.",
    "projects.demo": "View demo", "projects.add": "Add project", "projects.search": "Search projects …",
    "projects.emptyTitle": "No projects yet",
    "projects.emptyHtml": "Add a folder you want to work in. The <code>CLAUDE.md</code> in the folder is read automatically.",
    "project.missing": "Folder missing", "project.winDrive": "Windows drive", "project.winDriveTitle": "Projects in the WSL file system are faster",
    "project.unpin": "Unpin", "project.pin": "Pin", "project.more": "More", "project.open": "Open",
    "project.rename": "Rename", "project.reveal": "Show in Explorer", "project.remove": "Remove from list",
    "project.removeTitle": "Remove project?", "project.removeText": "“{name}” is only removed from the list. The files stay untouched.",
    "project.removeOk": "Remove", "project.renameTitle": "Rename project", "project.name": "Name",
    "project.addFailed": "The folder could not be added.", "project.added": "Project added.",
    "ago.never": "never opened", "ago.now": "just now", "ago.min": "{n} min ago", "ago.hour": "{n} h ago", "ago.day": "{n} days ago",

    "common.cancel": "Cancel", "common.save": "Save", "common.ok": "OK",

    "session.demoPath": "Scripted demo, no API call", "session.restart": "Restart", "session.end": "End", "session.closeTab": "Close",
    "session.setupFirst": "Please finish the setup first.", "session.startFailed": "The session could not be started.",
    "session.endTitle": "End session?", "session.endText": "The agent will be stopped. Unsaved work in the terminal is lost.", "session.endOk": "End",
    "session.ended": "Session ended", "session.endedCode": "Session ended (code {code}).",
    "session.copyDiag": "Copy diagnostics", "session.diagCopied": "Diagnostics copied.", "session.linkCopied": "Link copied to the clipboard.",

    "setup.title": "Setup", "setup.checking": "Checking what is missing on this computer …",
    "setup.later": "Later", "setup.recheck": "Check again", "setup.done": "Let's go",
    "setup.allReady": "All set. You can get started.", "setup.todo": "A few things still need to be set up. One click per step.",
    "setup.wsl_install": "Install WSL", "setup.reboot": "Restart now", "setup.distro_install": "Install Ubuntu",
    "setup.packages": "Install", "setup.saca": "Install", "setup.update": "Update", "setup.fix": "Fix",
    "setup.rebootTitle": "Restart Windows?",
    "setup.rebootText": "Windows restarts in 30 seconds. Save your work in other programs first. Afterwards open the launcher again; setup continues there.",
    "setup.rebootOk": "Restart", "setup.rebootSoon": "Windows restarts shortly. To cancel: command prompt, shutdown /a",
    "setup.rebootFailed": "The restart could not be triggered. Please restart Windows yourself.",
    "setup.stepDone": "Step completed.", "setup.stepFailed": "The step failed. See the log for details.", "setup.cantStart": "Could not start.",

    "settings.title": "Settings", "settings.sub": "Language, keys, model, budget and appearance.",
    "lang.title": "Language", "lang.hint": "Language of the launcher. The terminal agent uses the same language.", "lang.label": "Display language",
    "keys.title": "API keys",
    "keys.hint": "Stored in the Windows Credential Manager, never in files. The active key is always the one used.",
    "keys.add": "Add", "keys.none": "No key stored yet. Without a key the agent asks for one at startup.",
    "keys.consoleHtml": "<a href=\"#\" data-url=\"https://console.anthropic.com/\">Create a key in the Anthropic Console</a>",
    "keys.activate": "Use this key", "keys.active": "active", "keys.remove": "Remove",
    "keys.removeTitle": "Remove key?", "keys.removeText": "“{name}” is deleted from the Windows Credential Manager. You revoke the key itself in the Anthropic Console.",
    "keys.addTitle": "Add API key", "keys.keyLabel": "Key (starts with sk-ant-)", "keys.defaultName": "My key",
    "keys.dlgHint": "The key is stored in the Windows Credential Manager and never written to a file.", "keys.saved": "Key saved.",

    "agent.title": "Agent", "agent.hint": "Applies to new sessions. In the terminal you can switch any time with <code>/model</code> and <code>/budget</code>.",
    "agent.model": "Default model", "agent.budget": "Session budget (USD)",
    "agent.budgetHint": "Warning at 80 %, block at 100 %. An estimate; the spend limit in the Console is what counts.",

    "work.title": "Way of working",
    "work.hint": "Applies to new sessions. The sandbox is always on: writing only in the project folder, credentials hidden, network only to allowed domains.",
    "work.autonomous": "Work autonomously",
    "work.autonomousHintHtml": "Shell commands and file changes in the project folder run without asking. Paths outside and web requests still ask. In the terminal: <code>/autonomous on|off</code>.",
    "work.domains": "More domains", "work.domainsPh": "e.g. example.org, *.my-registry.dev",
    "work.domainsHint": "Always allowed: pypi.org, files.pythonhosted.org, registry.npmjs.org.",

    "gh.title": "GitHub",
    "gh.hint": "With access the agent may commit, push to feature branches and open pull requests. Force pushes, deleting remote branches and pushes straight to main/master stay blocked. The token is stored in the Windows Credential Manager.",
    "gh.disconnect": "Disconnect", "gh.fromCli": "Take over from GitHub CLI", "gh.login": "Log in to GitHub (CLI)", "gh.token": "Enter token",
    "gh.access": "Access for the agent",
    "gh.accessHintHtml": "Recommended: a <a href=\"#\" data-url=\"https://github.com/settings/personal-access-tokens/new\">fine-grained token</a> limited to the repositories the agent should work on. The CLI login covers all your repositories. Also protect main with a branch rule on GitHub.",
    "gh.connectedAs": "Connected as {name}", "gh.notConnected": "Not connected",
    "gh.scopeCli": "CLI login, covers all your repositories", "gh.scopeToken": "own token",
    "gh.accessIs": "{scope} · access for the agent is {state}", "gh.on": "on", "gh.off": "off",
    "gh.cliFound": "GitHub CLI found", "gh.cliMissing": "GitHub CLI not found: enter a token or install gh",
    "gh.waiting": "Waiting for the login in the console window …",
    "gh.loginHint": "Finish the login in the new window. The connection is picked up automatically afterwards.",
    "gh.connected": "GitHub connected as {name}.",
    "gh.tokenTitle": "Enter GitHub token", "gh.tokenLabel": "Token (github_pat_… or ghp_…)",
    "gh.tokenHint": "Recommended: fine-grained token, selected repositories only, “Contents” and “Pull requests” permissions (read and write). It is stored in the Windows Credential Manager.",
    "gh.disconnectTitle": "Disconnect GitHub?", "gh.disconnectText": "The token is deleted from the Windows Credential Manager. You can revoke it on GitHub under Settings › Developer settings.",

    "term.title": "Terminal", "term.font": "Font size",
    "wsl.title": "Linux environment (WSL2)", "wsl.hint": "For security the agent runs in a Linux sandbox under WSL2.",
    "wsl.check": "Check setup", "wsl.distro": "Distribution", "wsl.none": "none found",

    "upd.title": "Updates", "upd.installed": "Installed version: ", "upd.check": "Check for updates",
    "upd.install": "Download and install",
    "upd.privacy": "The check uses the public releases on GitHub; no data about you is sent. After the download the installer is verified against its checksum where GitHub provides one.",
    "upd.searching": "Searching …", "upd.latest": "You are up to date (", "upd.available": "New version available: {v}",
    "upd.version": "Version {v}", "upd.pre": " (pre-release)", "upd.checksum": " · checksum is verified",
    "upd.downloading": "Downloading … {pct} %", "upd.started": "Installer started. The window closes.", "upd.failed": "Update failed.",
    "upd.confirmTitle": "Install update?", "upd.confirmText": "The installer is downloaded and started; this window closes. ",
    "upd.confirmSessions": "Open sessions are ended.", "upd.confirmOk": "Install",

    "data.title": "Data and diagnostics", "data.open": "Open settings folder", "data.diag": "Copy diagnostics",
    "data.diagHint": "Diagnostics contain no keys and no project paths.",
    "data.localTitle": "Everything stays local",
    "data.localHtml": "The launcher has no server and collects no telemetry. Settings and the project list are plain files in your user folder. <strong>The launcher never writes API keys or the GitHub token to a file</strong>: if you add them, they are kept only in the Windows Credential Manager (a system store protected by your Windows account) and handed to the agent for the running session. The only network traffic of the launcher is the optional update check on GitHub. Your prompts and the files the agent reads go to the Anthropic API under your own key.",

    "about.title": "About",
    "about.desc": "A terminal interface for the Claude Agent SDK, with a launcher for Windows. You work with your own API key.",
    "about.notice": "Unofficial project, not developed or endorsed by Anthropic.",
    "about.credits": "Credits and guidelines",
    "about.creditsHtml1": "Developed by <strong>TagBube</strong> (<a href=\"#\" data-url=\"https://github.com/TagBube\">GitHub organisation</a>) as an open project under the MIT licence. Contributions are welcome.",
    "about.creditsHtml2": "This project is not affiliated with Anthropic. Powered by Claude. Claude is a trademark of Anthropic.",
    "about.brand": "Branding guidelines of the Claude Agent SDK", "about.project": "Project on GitHub",
    "about.components": "Components used",
    "about.componentsText": "xterm.js (MIT), pywebview (BSD-3), pywinpty (MIT), keyring (MIT). The Claude Agent SDK is not part of this program; it is installed in the Linux environment and is subject to the Commercial Terms.",

    "lang.firstTitle": "Choose your language", "lang.firstText": "You can change this later under Settings.",
  },

  de: {
    "lang.name": "Deutsch",
    "nav.projects": "Projekte", "nav.settings": "Einstellungen", "nav.about": "Über",
    "tab.home": "Start", "pill.title": "Einrichtung prüfen",
    "pill.checking": "Prüfe …", "pill.ready": "Bereit", "pill.todo": "Einrichtung nötig", "pill.failed": "Prüfung fehlgeschlagen",

    "projects.title": "Projekte", "projects.sub": "Wähle ein Projekt und arbeite direkt im Terminal-Agenten.",
    "projects.demo": "Demo ansehen", "projects.add": "Projekt hinzufügen", "projects.search": "Projekte durchsuchen …",
    "projects.emptyTitle": "Noch keine Projekte",
    "projects.emptyHtml": "Füge einen Ordner hinzu, in dem du arbeiten möchtest. Die <code>CLAUDE.md</code> im Ordner wird automatisch gelesen.",
    "project.missing": "Ordner fehlt", "project.winDrive": "Windows-Laufwerk", "project.winDriveTitle": "Projekte im WSL-Dateisystem sind schneller",
    "project.unpin": "Lösen", "project.pin": "Anheften", "project.more": "Mehr", "project.open": "Öffnen",
    "project.rename": "Umbenennen", "project.reveal": "Im Explorer zeigen", "project.remove": "Aus der Liste entfernen",
    "project.removeTitle": "Projekt entfernen?", "project.removeText": "„{name}“ wird nur aus der Liste entfernt. Die Dateien bleiben unberührt.",
    "project.removeOk": "Entfernen", "project.renameTitle": "Projekt umbenennen", "project.name": "Name",
    "project.addFailed": "Der Ordner konnte nicht hinzugefügt werden.", "project.added": "Projekt hinzugefügt.",
    "ago.never": "noch nie geöffnet", "ago.now": "gerade eben", "ago.min": "vor {n} Min.", "ago.hour": "vor {n} Std.", "ago.day": "vor {n} Tagen",

    "common.cancel": "Abbrechen", "common.save": "Speichern", "common.ok": "OK",

    "session.demoPath": "Skript-Demo, kein API-Aufruf", "session.restart": "Neu starten", "session.end": "Beenden", "session.closeTab": "Schließen",
    "session.setupFirst": "Bitte zuerst die Einrichtung abschließen.", "session.startFailed": "Die Sitzung konnte nicht gestartet werden.",
    "session.endTitle": "Sitzung beenden?", "session.endText": "Der Agent wird beendet. Nicht gespeicherte Arbeit im Terminal geht verloren.", "session.endOk": "Beenden",
    "session.ended": "Sitzung beendet", "session.endedCode": "Sitzung beendet (Code {code}).",
    "session.copyDiag": "Diagnose kopieren", "session.diagCopied": "Diagnose kopiert.", "session.linkCopied": "Link in die Zwischenablage kopiert.",

    "setup.title": "Einrichtung", "setup.checking": "Ich prüfe, was auf diesem Computer fehlt …",
    "setup.later": "Später", "setup.recheck": "Erneut prüfen", "setup.done": "Los geht's",
    "setup.allReady": "Alles bereit. Du kannst loslegen.", "setup.todo": "Ein paar Dinge müssen noch eingerichtet werden. Das geht mit einem Klick pro Schritt.",
    "setup.wsl_install": "WSL installieren", "setup.reboot": "Jetzt neu starten", "setup.distro_install": "Ubuntu installieren",
    "setup.packages": "Installieren", "setup.saca": "Installieren", "setup.update": "Aktualisieren", "setup.fix": "Beheben",
    "setup.rebootTitle": "Windows neu starten?",
    "setup.rebootText": "Windows startet in 30 Sekunden neu. Speichere vorher deine Arbeit in anderen Programmen. Danach öffnest du den Launcher wieder, die Einrichtung geht dort weiter.",
    "setup.rebootOk": "Neu starten", "setup.rebootSoon": "Windows startet gleich neu. Abbrechen: Eingabeaufforderung, shutdown /a",
    "setup.rebootFailed": "Der Neustart konnte nicht ausgelöst werden. Bitte Windows selbst neu starten.",
    "setup.stepDone": "Schritt abgeschlossen.", "setup.stepFailed": "Der Schritt ist fehlgeschlagen. Details im Protokoll.", "setup.cantStart": "Konnte nicht starten.",

    "settings.title": "Einstellungen", "settings.sub": "Sprache, Schlüssel, Modell, Budget und Darstellung.",
    "lang.title": "Sprache", "lang.hint": "Sprache des Launchers. Der Terminal-Agent nutzt dieselbe Sprache.", "lang.label": "Anzeigesprache",
    "keys.title": "API-Schlüssel",
    "keys.hint": "Gespeichert im Windows-Anmeldeinformationsspeicher, nie in Dateien. Es wird immer der aktive Schlüssel verwendet.",
    "keys.add": "Hinzufügen", "keys.none": "Noch kein Schlüssel hinterlegt. Ohne Schlüssel fragt der Agent beim Start danach.",
    "keys.consoleHtml": "<a href=\"#\" data-url=\"https://console.anthropic.com/\">Schlüssel in der Anthropic Console erstellen</a>",
    "keys.activate": "Aktiv verwenden", "keys.active": "aktiv", "keys.remove": "Entfernen",
    "keys.removeTitle": "Schlüssel entfernen?", "keys.removeText": "„{name}“ wird aus dem Windows-Anmeldeinformationsspeicher gelöscht. Den Schlüssel selbst widerrufst du in der Anthropic Console.",
    "keys.addTitle": "API-Schlüssel hinzufügen", "keys.keyLabel": "Schlüssel (beginnt mit sk-ant-)", "keys.defaultName": "Mein Schlüssel",
    "keys.dlgHint": "Der Schlüssel wird im Windows-Anmeldeinformationsspeicher abgelegt und nie in einer Datei gespeichert.", "keys.saved": "Schlüssel gespeichert.",

    "agent.title": "Agent", "agent.hint": "Gilt für neue Sitzungen. Im Terminal kannst du mit <code>/model</code> und <code>/budget</code> jederzeit wechseln.",
    "agent.model": "Standardmodell", "agent.budget": "Sitzungsbudget (USD)",
    "agent.budgetHint": "Warnung bei 80 %, Sperre bei 100 %. Eine Schätzung; verbindlich ist das Ausgabenlimit in der Console.",

    "work.title": "Arbeitsweise",
    "work.hint": "Gilt für neue Sitzungen. Die Sandbox bleibt immer aktiv: Schreiben nur im Projektordner, Zugangsdaten versteckt, Netz nur zu erlaubten Domains.",
    "work.autonomous": "Autonom arbeiten",
    "work.autonomousHintHtml": "Shell-Befehle und Dateiänderungen im Projektordner laufen ohne Rückfrage. Pfade außerhalb und Webabrufe fragen weiter. Im Terminal: <code>/autonomous on|off</code>.",
    "work.domains": "Weitere Domains", "work.domainsPh": "z. B. example.org, *.mein-registry.dev",
    "work.domainsHint": "Immer erlaubt: pypi.org, files.pythonhosted.org, registry.npmjs.org.",

    "gh.title": "GitHub",
    "gh.hint": "Mit Zugang darf der Agent committen, auf Feature-Branches pushen und Pull Requests öffnen. Gesperrt bleiben Force-Push, das Löschen von Remote-Branches und Pushes direkt auf main/master. Das Token liegt im Windows-Anmeldeinformationsspeicher.",
    "gh.disconnect": "Trennen", "gh.fromCli": "Von GitHub-CLI übernehmen", "gh.login": "Bei GitHub anmelden (CLI)", "gh.token": "Token eingeben",
    "gh.access": "Zugang für den Agenten",
    "gh.accessHintHtml": "Empfehlung: ein <a href=\"#\" data-url=\"https://github.com/settings/personal-access-tokens/new\">fein granuliertes Token</a> nur für die Repositories, an denen der Agent arbeiten soll. Der CLI-Login gilt für alle deine Repositories. Schütze main zusätzlich mit einer Branch-Regel auf GitHub.",
    "gh.connectedAs": "Verbunden als {name}", "gh.notConnected": "Nicht verbunden",
    "gh.scopeCli": "CLI-Login, gilt für alle deine Repositories", "gh.scopeToken": "eigenes Token",
    "gh.accessIs": "{scope} · Zugang für den Agenten ist {state}", "gh.on": "an", "gh.off": "aus",
    "gh.cliFound": "GitHub-CLI gefunden", "gh.cliMissing": "GitHub-CLI nicht gefunden: Token eingeben oder gh installieren",
    "gh.waiting": "Warte auf die Anmeldung im Konsolenfenster …",
    "gh.loginHint": "Anmeldung im neuen Fenster abschließen. Die Verbindung wird danach automatisch übernommen.",
    "gh.connected": "GitHub verbunden als {name}.",
    "gh.tokenTitle": "GitHub-Token eingeben", "gh.tokenLabel": "Token (github_pat_… oder ghp_…)",
    "gh.tokenHint": "Empfohlen: fein granuliertes Token, nur ausgewählte Repositories, Rechte „Contents“ und „Pull requests“ (lesen und schreiben). Es wird im Windows-Anmeldeinformationsspeicher abgelegt.",
    "gh.disconnectTitle": "GitHub trennen?", "gh.disconnectText": "Das Token wird aus dem Windows-Anmeldeinformationsspeicher gelöscht. Widerrufen kannst du es auf GitHub unter Settings › Developer settings.",

    "term.title": "Terminal", "term.font": "Schriftgröße",
    "wsl.title": "Linux-Umgebung (WSL2)", "wsl.hint": "Der Agent läuft aus Sicherheitsgründen in einer Linux-Sandbox unter WSL2.",
    "wsl.check": "Einrichtung prüfen", "wsl.distro": "Distribution", "wsl.none": "keine gefunden",

    "upd.title": "Updates", "upd.installed": "Installierte Version: ", "upd.check": "Nach Updates suchen",
    "upd.install": "Herunterladen und installieren",
    "upd.privacy": "Die Suche nutzt die öffentlichen Veröffentlichungen auf GitHub, es werden keine Daten von dir gesendet. Der Installer wird nach dem Download auf seine Prüfsumme kontrolliert, soweit GitHub sie liefert.",
    "upd.searching": "Suche …", "upd.latest": "Du bist auf dem neuesten Stand (", "upd.available": "Neue Version verfügbar: {v}",
    "upd.version": "Version {v}", "upd.pre": " (Vorabversion)", "upd.checksum": " · Prüfsumme wird geprüft",
    "upd.downloading": "Lade herunter … {pct} %", "upd.started": "Installer gestartet. Das Fenster schließt sich.", "upd.failed": "Update fehlgeschlagen.",
    "upd.confirmTitle": "Update installieren?", "upd.confirmText": "Der Installer wird heruntergeladen und gestartet, dieses Fenster schließt sich dabei. ",
    "upd.confirmSessions": "Offene Sitzungen werden beendet.", "upd.confirmOk": "Installieren",

    "data.title": "Daten und Diagnose", "data.open": "Einstellungsordner öffnen", "data.diag": "Diagnose kopieren",
    "data.diagHint": "Die Diagnose enthält keine Schlüssel und keine Projektpfade.",
    "data.localTitle": "Alles bleibt lokal",
    "data.localHtml": "Der Launcher hat keinen Server und sammelt keine Telemetrie. Einstellungen und Projektliste sind einfache Dateien in deinem Benutzerordner. <strong>API-Schlüssel und GitHub-Token schreibt der Launcher nie in eine Datei</strong>: Wenn du sie hinzufügst, liegen sie nur im Windows-Anmeldeinformationsspeicher (ein vom Windows-Konto geschützter Systemspeicher) und werden dem Agenten für die laufende Sitzung mitgegeben. Der einzige Netzverkehr des Launchers ist die optionale Update-Suche auf GitHub. Deine Eingaben und vom Agenten gelesene Dateien gehen mit deinem eigenen Key an die Anthropic API.",

    "about.title": "Über",
    "about.desc": "Eine Terminal-Oberfläche für das Claude Agent SDK, mit Launcher für Windows. Du arbeitest über deinen eigenen API-Schlüssel.",
    "about.notice": "Inoffizielles Projekt, nicht von Anthropic entwickelt oder unterstützt.",
    "about.credits": "Credits und Richtlinien",
    "about.creditsHtml1": "Entwickelt von <strong>TagBube</strong> (<a href=\"#\" data-url=\"https://github.com/TagBube\">GitHub-Organisation</a>) als offenes Projekt unter MIT-Lizenz. Mitmachen ist willkommen.",
    "about.creditsHtml2": "Dieses Projekt steht in keiner Verbindung zu Anthropic. Powered by Claude. Claude ist eine Marke von Anthropic.",
    "about.brand": "Branding guidelines des Claude Agent SDK", "about.project": "Projekt auf GitHub",
    "about.components": "Verwendete Komponenten",
    "about.componentsText": "xterm.js (MIT), pywebview (BSD-3), pywinpty (MIT), keyring (MIT). Das Claude Agent SDK ist nicht Teil dieses Programms, es wird in der Linux-Umgebung installiert und unterliegt den Commercial Terms.",

    "lang.firstTitle": "Sprache wählen", "lang.firstText": "Das kannst du später unter Einstellungen ändern.",
  },
};

let LANG = "en";

function t(key, vars) {
  let s = (I18N[LANG] && I18N[LANG][key]) ?? I18N.en[key] ?? key;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v));
  return s;
}

function setLang(lang) {
  LANG = I18N[lang] ? lang : "en";
  document.documentElement.lang = LANG;
}

/* Translate all static markup carrying data-i18n* attributes. */
function applyI18n(root = document) {
  root.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  root.querySelectorAll("[data-i18n-html]").forEach((el) => { el.innerHTML = t(el.dataset.i18nHtml); });
  root.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
  root.querySelectorAll("[data-i18n-title]").forEach((el) => { el.title = t(el.dataset.i18nTitle); });
}
