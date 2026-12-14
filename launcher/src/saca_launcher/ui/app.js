"use strict";

/* ------------------------------------------------------------------ helpers */
const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => Array.from(el.querySelectorAll(sel));
const api = () => window.pywebview.api;
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const ICONS = {
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h0a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51h0a1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v0a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  home: '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/>',
  play: '<path d="M7 4l13 8-13 8z"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
  wrench: '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z"/>',
  copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>',
  refresh: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
  trash: '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  star: '<path d="M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6-5.4-3-5.4 3 1.2-6L3.3 9.3l6.1-.7z"/>',
  external: '<path d="M14 3h7v7M10 14L21 3M19 14v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h6"/>',
  key: '<circle cx="8" cy="15" r="4"/><path d="M10.8 12.2L20 3M16 7l3 3M14 9l2 2"/>',
  check: '<path d="M5 13l4 4L19 7"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  more: '<circle cx="5" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="19" cy="12" r="1.3"/>',
  terminal: '<path d="M4 17l6-6-6-6M12 19h8"/>',
  eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
};
const icon = (name) => `<svg class="icon" viewBox="0 0 24 24">${ICONS[name] || ""}</svg>`;
const paintIcons = (root = document) => $$("i[data-icon]", root).forEach((i) => { i.innerHTML = icon(i.dataset.icon); });

const THEME = {
  background: "#12171b", foreground: "#e6ebe8", cursor: "#5fb3a1", cursorAccent: "#12171b",
  selectionBackground: "rgba(95,179,161,0.35)", black: "#1d252a", red: "#d96b6b", green: "#8ac47a",
  yellow: "#d9a441", blue: "#6aa7e0", magenta: "#a08be0", cyan: "#5fb3a1", white: "#c9d2ce",
  brightBlack: "#5d6870", brightRed: "#e68a8a", brightGreen: "#a6dc94", brightYellow: "#efc46a",
  brightBlue: "#8fc0ee", brightMagenta: "#b9a8f0", brightCyan: "#7fd0bd", brightWhite: "#f2f6f4",
};

const S = {
  state: null, setup: null, page: "projects", tab: "home",
  sessions: new Map(), // key: local id
  byBackend: new Map(), // backend session id -> local session
  buffers: new Map(), // output that arrived before the backend id was known
  exits: new Map(), // exit events that arrived before the backend id was known
  counter: 0, setupBusy: null,
};

/* ------------------------------------------------------------------ toasts and dialogs */
function toast(text, kind = "") {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.textContent = text;
  $("#toasts").appendChild(el);
  setTimeout(() => el.remove(), kind === "err" ? 7000 : 4000);
}

function dialog({ title, body = "", actions }) {
  return new Promise((resolve) => {
    const box = $("#dialog");
    box.innerHTML = `<h2>${esc(title)}</h2><div class="body">${body}</div><div class="row-actions"></div>`;
    const bar = $(".row-actions", box);
    const close = (value) => { $("#modal").classList.add("hidden"); resolve(value); };
    actions.forEach((a) => {
      const b = document.createElement("button");
      b.className = `btn ${a.kind || "ghost"}`;
      b.textContent = a.label;
      b.onclick = async () => {
        if (a.onClick) { const keep = await a.onClick(box); if (keep === false) return; }
        close(a.value);
      };
      bar.appendChild(b);
    });
    $("#modal").classList.remove("hidden");
    paintIcons(box);
    const first = $("input", box);
    if (first) first.focus();
  });
}

const confirmDialog = (title, text, okLabel = "OK", danger = false) =>
  dialog({
    title, body: `<p class="sub">${esc(text)}</p>`,
    actions: [{ label: "Abbrechen", value: false }, { label: okLabel, kind: danger ? "primary" : "primary", value: true }],
  });

/* ------------------------------------------------------------------ formatting */
function ago(ts) {
  if (!ts) return "noch nie geöffnet";
  const s = Math.max(0, Date.now() / 1000 - ts);
  if (s < 90) return "gerade eben";
  if (s < 3600) return `vor ${Math.round(s / 60)} Min.`;
  if (s < 86400) return `vor ${Math.round(s / 3600)} Std.`;
  if (s < 86400 * 14) return `vor ${Math.round(s / 86400)} Tagen`;
  return new Date(ts * 1000).toLocaleDateString("de-DE");
}

/* ------------------------------------------------------------------ navigation */
function go(page) {
  S.page = page;
  $$(".page").forEach((p) => p.classList.toggle("hidden", p.id !== `page-${page}`));
  $$(".nav-item").forEach((n) => n.classList.toggle("active", n.dataset.page === page));
  activateTab("home");
}

function activateTab(id) {
  S.tab = id;
  $$(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === id));
  const home = id === "home";
  $("#view-home").classList.toggle("active", home);
  $("#view-sessions").classList.toggle("active", !home);
  $$(".session").forEach((s) => s.classList.toggle("active", s.dataset.local === id));
  if (!home) {
    const sess = S.sessions.get(id);
    if (sess) requestAnimationFrame(() => { fitSession(sess); sess.term.focus(); });
  }
}

/* ------------------------------------------------------------------ projects */
function renderProjects() {
  const q = $("#project-search").value.trim().toLowerCase();
  const all = S.state.projects;
  const list = all.filter((p) => !q || p.name.toLowerCase().includes(q) || p.path.toLowerCase().includes(q));
  const grid = $("#project-grid");
  grid.innerHTML = "";
  $("#project-empty").classList.toggle("hidden", all.length > 0);
  $(".toolbar").classList.toggle("hidden", all.length === 0);
  list.forEach((p) => {
    const card = document.createElement("div");
    card.className = `pcard${p.exists ? "" : " missing"}`;
    const badges = [];
    if (!p.exists) badges.push('<span class="badge bad">Ordner fehlt</span>');
    else {
      if (p.has_claude_md) badges.push('<span class="badge good">CLAUDE.md</span>');
      if (p.location === "windows") badges.push('<span class="badge" title="Projekte im WSL-Dateisystem sind schneller">Windows-Laufwerk</span>');
      if (p.location === "wsl") badges.push('<span class="badge good">WSL</span>');
    }
    card.innerHTML = `
      <button class="iconbtn pin-btn ${p.pinned ? "pinned" : ""}" title="${p.pinned ? "Lösen" : "Anheften"}">${icon("star")}</button>
      <div class="pcard-top">
        <div class="avatar hue${p.hue}">${esc(p.name.trim().charAt(0) || "?")}</div>
        <div class="pinfo"><div class="pname" title="${esc(p.name)}">${esc(p.name)}</div><div class="ppath" title="${esc(p.path)}">&lrm;${esc(p.path)}</div></div>
      </div>
      <div class="badges">${badges.join("")}</div>
      <div class="pcard-foot">
        <span class="when">${esc(ago(p.last_opened))}</span>
        <button class="iconbtn more" title="Mehr">${icon("more")}</button>
        <button class="btn primary small open" ${p.exists ? "" : "disabled"}>${icon("play")}Öffnen</button>
      </div>`;
    $(".open", card).onclick = () => openProject(p);
    $(".pin-btn", card).onclick = async () => applyState(await api().project_pin(p.id, !p.pinned));
    $(".more", card).onclick = (e) => projectMenu(e.currentTarget, p);
    card.ondblclick = () => p.exists && openProject(p);
    grid.appendChild(card);
  });
}

function projectMenu(anchor, p) {
  closeMenu();
  const menu = document.createElement("div");
  menu.className = "menu";
  menu.innerHTML = `
    <button data-a="rename">${icon("edit")}Umbenennen</button>
    <button data-a="reveal">${icon("folder")}Im Explorer zeigen</button>
    <button data-a="remove" class="danger">${icon("trash")}Aus der Liste entfernen</button>`;
  const r = anchor.getBoundingClientRect();
  menu.style.top = `${Math.min(r.bottom + 4, window.innerHeight - 140)}px`;
  menu.style.left = `${Math.min(r.left, window.innerWidth - 220)}px`;
  document.body.appendChild(menu);
  menu.onclick = async (e) => {
    const action = e.target.closest("button")?.dataset.a;
    closeMenu();
    if (action === "rename") renameProject(p);
    if (action === "reveal") api().project_reveal(p.id);
    if (action === "remove") {
      const ok = await confirmDialog("Projekt entfernen?", `„${p.name}“ wird nur aus der Liste entfernt. Die Dateien bleiben unberührt.`, "Entfernen");
      if (ok) applyState(await api().project_remove(p.id));
    }
  };
}
const closeMenu = () => $$(".menu").forEach((m) => m.remove());
document.addEventListener("click", (e) => { if (!e.target.closest(".menu, .more")) closeMenu(); });

async function renameProject(p) {
  const result = await dialog({
    title: "Projekt umbenennen",
    body: `<div class="field"><label>Name</label><input id="dlg-name" value="${esc(p.name)}" maxlength="60"></div><div class="err" id="dlg-err"></div>`,
    actions: [
      { label: "Abbrechen", value: false },
      { label: "Speichern", kind: "primary", value: true, onClick: async () => {
        const res = await api().project_rename(p.id, $("#dlg-name").value);
        if (!res.ok) { $("#dlg-err").textContent = res.error; return false; }
        applyState(res);
      } },
    ],
  });
  return result;
}

async function addProject() {
  const res = await api().project_pick();
  if (res.cancelled) return;
  if (!res.ok) { toast(res.error || "Der Ordner konnte nicht hinzugefügt werden.", "err"); return; }
  applyState(res);
  toast("Projekt hinzugefügt.");
}

/* ------------------------------------------------------------------ terminal sessions */
function fitSession(sess) {
  try {
    sess.fit.fit();
    if (sess.backendId) api().session_resize(sess.backendId, sess.term.rows, sess.term.cols);
  } catch (e) { /* element not visible yet */ }
}

async function openProject(p) { return openSession({ id: p.id, name: p.name, path: p.path }, "saca"); }

async function openSession(project, kind) {
  if (!S.setup || !S.setup.ready) {
    toast("Bitte zuerst die Einrichtung abschließen.", "warn");
    openSetup();
    return;
  }
  const local = `s${++S.counter}`;
  const title = project ? project.name : "Demo";
  const node = document.createElement("div");
  node.className = "session";
  node.dataset.local = local;
  node.innerHTML = `
    <div class="session-head">
      ${icon("terminal")}<span class="title">${esc(title)}</span><span class="path">${esc(project ? project.path : "Skript-Demo, kein API-Aufruf")}</span>
      <span class="spacer"></span>
      <button class="btn ghost small restart">${icon("refresh")}Neu starten</button>
      <button class="btn ghost small close">${icon("close")}Beenden</button>
    </div>
    <div class="term-wrap"><div class="term"></div></div>`;
  $("#view-sessions").appendChild(node);

  const tab = document.createElement("button");
  tab.className = "tab";
  tab.dataset.tab = local;
  tab.innerHTML = `<span class="state"></span><span class="label">${esc(title)}</span><span class="close" title="Schließen">${icon("close")}</span>`;
  $("#tabs").appendChild(tab);

  const term = new Terminal({
    fontFamily: '"Cascadia Mono", "Cascadia Code", Consolas, monospace',
    fontSize: S.state.settings.font_size, cursorBlink: true, cursorStyle: "bar", theme: THEME,
    scrollback: 8000, allowProposedApi: true, macOptionIsMeta: false,
  });
  const fit = new FitAddon.FitAddon();
  term.loadAddon(fit);
  term.loadAddon(new WebLinksAddon.WebLinksAddon((e, uri) => openLink(uri)));
  term.open($(".term", node));
  const sess = { local, project, kind, node, tab, term, fit, backendId: null, alive: false, title };
  S.sessions.set(local, sess);
  activateTab(local);
  fitSession(sess);

  term.attachCustomKeyEventHandler((e) => terminalKeys(sess, e));
  term.onData((data) => sess.backendId && api().session_input(sess.backendId, data));
  node.addEventListener("contextmenu", async (e) => {
    e.preventDefault();
    if (term.hasSelection()) { api().clipboard_write(term.getSelection()); term.clearSelection(); }
    else pasteInto(sess);
  });
  new ResizeObserver(() => { if (S.tab === local) fitSession(sess); }).observe($(".term-wrap", node));
  tab.onclick = (e) => { if (e.target.closest(".close")) closeSession(sess); else activateTab(local); };
  $(".close", node).onclick = () => closeSession(sess);
  $(".restart", node).onclick = () => restartSession(sess);

  await startBackend(sess);
}

async function startBackend(sess) {
  const res = await api().session_start(sess.project ? sess.project.id : null, sess.term.rows, sess.term.cols, sess.kind);
  if (!res.ok) {
    disposeSession(sess);
    if (res.error === "setup_required") { openSetup(); return; }
    toast(res.error || "Die Sitzung konnte nicht gestartet werden.", "err");
    return;
  }
  sess.backendId = res.session_id;
  sess.alive = true;
  sess.startedAt = Date.now();
  S.byBackend.set(res.session_id, sess);
  $(".state", sess.tab).classList.remove("ended");
  const buffered = S.buffers.get(res.session_id);
  if (buffered) { buffered.forEach((d) => sess.term.write(d)); S.buffers.delete(res.session_id); }
  const early = S.exits.get(res.session_id);
  if (early) { S.exits.delete(res.session_id); handleExit(sess, early); return; }
  S.state.projects = (await api().state()).projects;
  renderProjects();
  sess.term.focus();
}

async function restartSession(sess) {
  if (sess.backendId) { api().session_close(sess.backendId); S.byBackend.delete(sess.backendId); sess.backendId = null; }
  $(".ended-banner", sess.node)?.remove();
  sess.term.reset();
  await startBackend(sess);
}

async function closeSession(sess) {
  if (sess.alive) {
    const ok = await confirmDialog("Sitzung beenden?", "Der Agent wird beendet. Nicht gespeicherte Arbeit im Terminal geht verloren.", "Beenden");
    if (!ok) return;
  }
  disposeSession(sess);
}

function disposeSession(sess) {
  if (sess.backendId) { api().session_close(sess.backendId); S.byBackend.delete(sess.backendId); }
  sess.term.dispose();
  sess.node.remove();
  sess.tab.remove();
  S.sessions.delete(sess.local);
  if (S.tab === sess.local) activateTab("home");
}

function terminalKeys(sess, e) {
  if (e.type !== "keydown") return true;
  const ctrl = e.ctrlKey && !e.altKey;
  if (ctrl && e.shiftKey && e.code === "KeyC") { copySelection(sess); return false; }
  if (ctrl && !e.shiftKey && e.code === "KeyC" && sess.term.hasSelection()) { copySelection(sess); return false; }
  if (ctrl && e.code === "KeyV") { pasteInto(sess); return false; }
  return true;
}
function copySelection(sess) {
  if (sess.term.hasSelection()) { api().clipboard_write(sess.term.getSelection()); sess.term.clearSelection(); }
}
async function pasteInto(sess) {
  const text = await api().clipboard_read();
  if (text) sess.term.paste(text);
}
async function openLink(uri) {
  const ok = await api().open_url(uri);
  if (!ok) { api().clipboard_write(uri); toast("Link in die Zwischenablage kopiert.", "warn"); }
}

function handleExit(sess, payload) {
  sess.alive = false;
  $(".state", sess.tab).classList.add("ended");
  // WSL may still be booting right after setup: one silent retry for starts that die at once
  if (payload.code && !sess.retried && Date.now() - sess.startedAt < 8000) {
    sess.retried = true;
    setTimeout(() => restartSession(sess), 2500);
    return;
  }
  $(".ended-banner", sess.node)?.remove();
  const banner = document.createElement("div");
  banner.className = "ended-banner";
  banner.innerHTML = `<span>Sitzung beendet${payload.code ? ` (Code ${payload.code})` : ""}.</span><button class="btn ghost small diag">${icon("copy")}Diagnose kopieren</button><button class="btn primary small restart2">${icon("refresh")}Neu starten</button>`;
  $(".restart2", banner).onclick = () => restartSession(sess);
  $(".diag", banner).onclick = async () => { await api().clipboard_write(await api().diagnostics()); toast("Diagnose kopiert."); };
  $(".term-wrap", sess.node).appendChild(banner);
}

/* ------------------------------------------------------------------ backend events */
window.sacaEvent = (name, payload) => {
  if (name === "term") {
    const sess = S.byBackend.get(payload.id);
    if (sess) sess.term.write(payload.data);
    else { const b = S.buffers.get(payload.id) || []; b.push(payload.data); S.buffers.set(payload.id, b); }
  } else if (name === "term_exit") {
    const sess = S.byBackend.get(payload.id);
    if (sess) handleExit(sess, payload);
    else S.exits.set(payload.id, payload); // process ended before session_start returned
  } else if (name === "update_progress") {
    const pct = payload.total ? Math.round((payload.done / payload.total) * 100) : 0;
    $("#update-bar").style.width = `${pct}%`;
    $("#update-status").textContent = `Lade herunter … ${pct} %`;
  } else if (name === "update_ready") {
    $("#update-status").textContent = "Installer gestartet. Das Fenster schließt sich.";
  } else if (name === "update_failed") {
    $("#update-progress").classList.add("hidden");
    $("#btn-update-install").disabled = false;
    $("#update-status").textContent = "Update fehlgeschlagen.";
    toast(payload.error, "err");
  } else if (name === "github_done") {
    if (payload.ok) {
      applyState(payload);
      toast(`GitHub verbunden als ${payload.settings.github_login}.`);
    } else {
      toast(payload.error, "err");
      renderGithub();
    }
  } else if (name === "setup_log") {
    appendLog(payload.line);
  } else if (name === "setup_done") {
    S.setupBusy = null;
    const afterWsl = payload.ok && payload.step === "wsl_install";
    toast(payload.ok ? "Schritt abgeschlossen." : "Der Schritt ist fehlgeschlagen. Details im Protokoll.", payload.ok ? "" : "err");
    runSetupCheck().then(() => {
      if (afterWsl && S.setup && S.setup.items.some((i) => i.action === "reboot")) runStep("wsl", "reboot");
    });
  }
};

/* ------------------------------------------------------------------ setup */
function appendLog(line) {
  const log = $("#setup-log");
  log.classList.remove("hidden");
  log.textContent += line + "\n";
  log.scrollTop = log.scrollHeight;
}

function openSetup() { $("#setup").classList.remove("hidden"); runSetupCheck(); }
function closeSetup() { $("#setup").classList.add("hidden"); }

const ACTION_LABEL = { wsl_install: "WSL installieren", reboot: "Jetzt neu starten", distro_install: "Ubuntu installieren", packages: "Installieren", saca: "Installieren" };

async function runSetupCheck() {
  $("#setup-sub").textContent = "Ich prüfe, was auf diesem Computer fehlt …";
  setPill("", "Prüfe …");
  let res;
  try { res = await api().setup_check(); } catch (e) { setPill("err", "Prüfung fehlgeschlagen"); return; }
  S.setup = res;
  renderSetup();
  setPill(res.ready ? "ok" : "todo", res.ready ? "Bereit" : "Einrichtung nötig");
  renderSettings();
  return res;
}

function renderSetup() {
  const res = S.setup;
  const list = $("#setup-steps");
  list.innerHTML = "";
  res.items.forEach((it) => {
    const busy = S.setupBusy === it.id;
    const li = document.createElement("li");
    li.className = `step ${busy ? "busy" : it.status}`;
    const label = it.id === "saca" && it.detail.startsWith("Update") ? "Aktualisieren" : ACTION_LABEL[it.action];
    li.innerHTML = `<span class="mark">${icon("check")}</span><div class="grow"><div class="t">${esc(it.title)}</div><div class="d">${esc(it.detail)}</div></div>
      ${it.action && !busy ? `<button class="btn primary small">${esc(label || "Beheben")}</button>` : ""}`;
    const btn = $("button", li);
    if (btn) btn.onclick = () => runStep(it.id, it.action);
    list.appendChild(li);
  });
  $("#setup-done").disabled = !res.ready;
  $("#setup-sub").textContent = res.ready
    ? "Alles bereit. Du kannst loslegen."
    : "Ein paar Dinge müssen noch eingerichtet werden. Das geht mit einem Klick pro Schritt.";
}

async function runStep(itemId, action) {
  if (S.setupBusy) return;
  if (action === "reboot") {
    const ok = await confirmDialog("Windows neu starten?", "Windows startet in 30 Sekunden neu. Speichere vorher deine Arbeit in anderen Programmen. Danach öffnest du den Launcher wieder, die Einrichtung geht dort weiter.", "Neu starten");
    if (ok && (await api().restart_windows())) toast("Windows startet gleich neu. Abbrechen: Eingabeaufforderung, shutdown /a", "warn");
    else if (ok) toast("Der Neustart konnte nicht ausgelöst werden. Bitte Windows selbst neu starten.", "err");
    return;
  }
  S.setupBusy = itemId;
  $("#setup-log").textContent = "";
  renderSetup();
  const res = await api().setup_run(action);
  if (!res.started) { S.setupBusy = null; toast(res.error || "Konnte nicht starten.", "err"); renderSetup(); }
}

function setPill(kind, text) {
  const pill = $("#setup-pill");
  pill.className = `pill ${kind}`;
  $("#setup-pill-text").textContent = text;
}

/* ------------------------------------------------------------------ settings */
function renderSettings() {
  if (!S.state) return;
  const st = S.state.settings;
  const model = $("#set-model");
  model.innerHTML = S.state.models.map((m) => `<option value="${m}" ${m === st.model ? "selected" : ""}>${m}</option>`).join("");
  $("#set-budget").value = st.budget;
  $("#set-autonomous").checked = !!st.autonomous;
  $("#set-domains").value = st.allowed_domains || "";
  renderGithub();
  $("#set-font").value = st.font_size;
  $("#font-label").textContent = `${st.font_size} px`;
  const distro = $("#set-distro");
  const names = S.setup ? S.setup.distros : [];
  distro.innerHTML = names.length
    ? names.map((n) => `<option ${n === (S.setup.distro || st.distro) ? "selected" : ""}>${esc(n)}</option>`).join("")
    : "<option>keine gefunden</option>";
  distro.disabled = !names.length;
  const keys = $("#key-list");
  keys.innerHTML = "";
  if (!S.state.keys.length) {
    keys.innerHTML = `<div class="row"><span class="grow hint">Noch kein Schlüssel hinterlegt. Ohne Schlüssel fragt der Agent beim Start danach.</span></div>`;
  }
  S.state.keys.forEach((k) => {
    const row = document.createElement("div");
    row.className = `row${k.active ? " active" : ""}`;
    row.innerHTML = `<span class="radio" title="Aktiv verwenden"></span>
      <div class="grow"><div class="title">${esc(k.name)}${k.active ? ' <span class="tag">aktiv</span>' : ""}</div><div class="meta">sk-ant-••••${esc(k.last4)}</div></div>
      <button class="iconbtn" title="Entfernen">${icon("trash")}</button>`;
    $(".radio", row).onclick = async () => applyState(await api().key_activate(k.id));
    $(".iconbtn", row).onclick = async () => {
      const ok = await confirmDialog("Schlüssel entfernen?", `„${k.name}“ wird aus dem Windows-Anmeldeinformationsspeicher gelöscht. Den Schlüssel selbst widerrufst du in der Anthropic Console.`, "Entfernen");
      if (ok) applyState(await api().key_remove(k.id));
    };
    keys.appendChild(row);
  });
}

async function renderGithub() {
  const st = S.state.settings;
  const status = await api().github_status();
  const connected = status.connected;
  $("#gh-title").textContent = connected ? `Verbunden als ${st.github_login || "?"}` : "Nicht verbunden";
  const scope = st.github_kind === "cli"
    ? "CLI-Login, gilt für alle deine Repositories"
    : "eigenes Token";
  $("#gh-meta").textContent = connected
    ? `${scope} · Zugang für den Agenten ist ${st.github ? "an" : "aus"}`
    : (status.cli ? "GitHub-CLI gefunden" : "GitHub-CLI nicht gefunden: Token eingeben oder gh installieren");
  $("#gh-row").classList.toggle("active", connected && !!st.github);
  $("#btn-gh-disconnect").classList.toggle("hidden", !connected);
  $("#btn-gh-cli").disabled = !status.cli;
  $("#btn-gh-login").disabled = !status.cli;
  const sw = $("#set-github");
  sw.checked = connected && !!st.github;
  sw.disabled = !connected;
}

async function githubFromCli() {
  const res = await api().github_from_cli();
  if (!res.ok) { toast(res.error, "err"); return; }
  applyState(res);
  toast(`GitHub verbunden als ${res.settings.github_login}.`);
}

async function githubLogin() {
  const res = await api().github_cli_login();
  if (!res.ok) { toast(res.error, "err"); return; }
  if (res.done) {
    applyState(res);
    toast(`GitHub verbunden als ${res.settings.github_login}.`);
    return;
  }
  $("#gh-meta").textContent = "Warte auf die Anmeldung im Konsolenfenster …";
  toast("Anmeldung im neuen Fenster abschließen. Die Verbindung wird danach automatisch übernommen.");
}

async function githubToken() {
  await dialog({
    title: "GitHub-Token eingeben",
    body: `<div class="field"><label>Token (github_pat_… oder ghp_…)</label><div class="eye"><input id="dlg-gh" type="password" placeholder="github_pat_…" autocomplete="off" spellcheck="false"><button class="iconbtn" id="dlg-eye" type="button">${icon("eye")}</button></div></div>
      <p class="hint">Empfohlen: fein granuliertes Token, nur ausgewählte Repositories, Rechte „Contents“ und „Pull requests“ (lesen und schreiben). Es wird im Windows-Anmeldeinformationsspeicher abgelegt.</p><div class="err" id="dlg-err"></div>`,
    actions: [
      { label: "Abbrechen", value: false },
      { label: "Speichern", kind: "primary", value: true, onClick: async () => {
        const res = await api().github_set_token($("#dlg-gh").value);
        $("#dlg-gh").value = "";
        if (!res.ok) { $("#dlg-err").textContent = res.error; return false; }
        applyState(res);
        toast(`GitHub verbunden als ${res.settings.github_login}.`);
      } },
    ],
  });
}

async function githubDisconnect() {
  const ok = await confirmDialog("GitHub trennen?", "Das Token wird aus dem Windows-Anmeldeinformationsspeicher gelöscht. Widerrufen kannst du es auf GitHub unter Settings › Developer settings.", "Trennen");
  if (ok) applyState(await api().github_disconnect());
}

async function addKey() {
  await dialog({
    title: "API-Schlüssel hinzufügen",
    body: `<div class="field"><label>Name</label><input id="dlg-key-name" value="Mein Schlüssel" maxlength="40"></div>
      <div class="field"><label>Schlüssel (beginnt mit sk-ant-)</label><div class="eye"><input id="dlg-key" type="password" placeholder="sk-ant-…" autocomplete="off" spellcheck="false"><button class="iconbtn" id="dlg-eye" type="button">${icon("eye")}</button></div></div>
      <p class="hint">Der Schlüssel wird im Windows-Anmeldeinformationsspeicher abgelegt und nie in einer Datei gespeichert.</p><div class="err" id="dlg-err"></div>`,
    actions: [
      { label: "Abbrechen", value: false },
      { label: "Speichern", kind: "primary", value: true, onClick: async () => {
        const res = await api().key_add($("#dlg-key-name").value, $("#dlg-key").value);
        $("#dlg-key").value = "";
        if (!res.ok) { $("#dlg-err").textContent = res.error; return false; }
        applyState(res);
        toast("Schlüssel gespeichert.");
      } },
    ],
  });
}

function bindSettings() {
  $("#set-model").onchange = (e) => saveSettings({ model: e.target.value });
  $("#set-budget").onchange = (e) => saveSettings({ budget: e.target.value });
  $("#set-autonomous").onchange = (e) => saveSettings({ autonomous: e.target.checked });
  $("#set-domains").onchange = (e) => saveSettings({ allowed_domains: e.target.value });
  $("#set-github").onchange = (e) => saveSettings({ github: e.target.checked });
  $("#btn-gh-cli").onclick = githubFromCli;
  $("#btn-gh-login").onclick = githubLogin;
  $("#btn-gh-token").onclick = githubToken;
  $("#btn-gh-disconnect").onclick = githubDisconnect;
  $("#set-font").oninput = (e) => {
    $("#font-label").textContent = `${e.target.value} px`;
    S.sessions.forEach((s) => { s.term.options.fontSize = Number(e.target.value); fitSession(s); });
  };
  $("#set-font").onchange = (e) => saveSettings({ font_size: e.target.value });
  $("#set-distro").onchange = async (e) => { S.setup = await api().set_distro(e.target.value); renderSetup(); renderSettings(); };
  $("#btn-add-key").onclick = addKey;
  $("#btn-open-setup").onclick = openSetup;
  $("#btn-update-check").onclick = () => checkUpdate(false);
  $("#btn-update-install").onclick = installUpdate;
  $("#btn-open-data").onclick = () => api().open_data_dir();
  $("#btn-diagnostics").onclick = async () => { await api().clipboard_write(await api().diagnostics()); toast("Diagnose kopiert."); };
  document.body.addEventListener("click", (e) => {
    const link = e.target.closest("a[data-url]");
    if (link) { e.preventDefault(); api().open_url(link.dataset.url); }
  });
  document.body.addEventListener("click", (e) => {
    if (e.target.closest("#dlg-eye")) { const f = e.target.closest(".eye").querySelector("input"); f.type = f.type === "password" ? "text" : "password"; }
  });
}

async function checkUpdate(silent = false) {
  const btn = $("#btn-update-check");
  btn.disabled = true;
  $("#update-status").textContent = "Suche …";
  const res = await api().update_check();
  btn.disabled = false;
  const box = $("#update-box");
  if (!res.ok) {
    box.classList.add("hidden");
    $("#update-status").innerHTML = `Installierte Version: <span id="update-current">${esc(S.state.version)}</span>`;
    if (!silent) toast(res.error, "warn");
    return;
  }
  if (!res.update) {
    box.classList.add("hidden");
    $("#update-status").innerHTML = `Du bist auf dem neuesten Stand (<span id="update-current">${esc(S.state.version)}</span>).`;
    return;
  }
  const u = res.update;
  $("#update-status").textContent = `Neue Version verfügbar: ${u.version}`;
  $("#update-title").textContent = `Version ${u.version}${u.prerelease ? " (Vorabversion)" : ""}`;
  $("#update-meta").textContent = `${u.name}${u.size ? " · " + (u.size / 1048576).toFixed(1) + " MB" : ""}${u.sha256 ? " · Prüfsumme wird geprüft" : ""}`;
  $("#update-notes").textContent = u.notes || "";
  $("#update-notes").classList.toggle("hidden", !u.notes);
  box.classList.remove("hidden");
}

async function installUpdate() {
  const ok = await confirmDialog(
    "Update installieren?",
    `Der Installer wird heruntergeladen und gestartet, dieses Fenster schließt sich dabei.${S.sessions.size ? " Offene Sitzungen werden beendet." : ""}`,
    "Installieren",
  );
  if (!ok) return;
  $("#btn-update-install").disabled = true;
  $("#update-progress").classList.remove("hidden");
  const res = await api().update_install();
  if (!res.ok) { toast(res.error, "err"); $("#btn-update-install").disabled = false; }
}

async function saveSettings(changes) {
  const res = await api().settings_update(changes);
  if (!res.ok) { toast(res.error, "err"); S.state = await api().state(); } else S.state = res;
  renderSettings();
}

/* ------------------------------------------------------------------ boot */
function applyState(res) {
  const { ok, error, project_id, cancelled, ...state } = res;
  S.state = state.settings ? state : res;
  renderProjects();
  renderSettings();
  $("#version").textContent = `Version ${S.state.version}`;
  $("#about-version").textContent = S.state.version;
  const uc = $("#update-current");
  if (uc) uc.textContent = S.state.version;
}

async function init() {
  paintIcons();
  bindSettings();
  $$(".nav-item").forEach((n) => { n.onclick = () => go(n.dataset.page); });
  $(".tab[data-tab='home']").onclick = () => activateTab("home");
  $("#btn-add-project").onclick = addProject;
  $("#btn-add-project-2").onclick = addProject;
  $("#btn-demo").onclick = () => openSession(null, "demo");
  $("#project-search").oninput = renderProjects;
  $("#setup-pill").onclick = openSetup;
  $("#setup-later").onclick = closeSetup;
  $("#setup-recheck").onclick = runSetupCheck;
  $("#setup-done").onclick = () => {
    closeSetup();
    if (!S.state.keys.length) { go("settings"); addKey(); }
  };
  $("#modal").addEventListener("mousedown", (e) => { if (e.target.id === "modal") $("#modal").classList.add("hidden"); });
  window.addEventListener("resize", () => { const s = S.sessions.get(S.tab); if (s) fitSession(s); });

  applyState(await api().state());
  checkUpdate(true);
  const start = await api().start_page();
  go(["projects", "settings", "about"].includes(start) ? start : "projects");
  const res = await runSetupCheck();
  if ((res && !res.ready) || start === "setup") openSetup();
}

window.addEventListener("pywebviewready", init);
