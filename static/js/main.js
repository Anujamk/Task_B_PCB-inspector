// App shell: state, tabs, board dropdown, "New board".
// Screens render from `state`; later steps add the upload, canvas and parts panel.

import * as api from "./api.js";
import { createUploadZone } from "./upload.js";
import { Annotator } from "./canvas.js";
import { PartsPanel } from "./parts.js";

const state = {
  profiles: [],     // ProfileSummary[] for the dropdown
  board: null,      // Profile currently open, or null for "new board"
  dirty: false,     // unsaved box changes (set by the annotation screen)
  tab: "setup",
};

const $ = (id) => document.getElementById(id);

// --- Banners -------------------------------------------------------------------------------

const ICON_ERROR = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <circle cx="8" cy="8" r="6.25"/><path d="M8 4.75v4M8 10.75v.5"/></svg>`;

export function showError(message) {
  const slot = $("banner-slot");
  slot.innerHTML = "";
  const div = document.createElement("div");
  div.className = "banner banner--error";
  div.setAttribute("role", "alert");
  div.innerHTML = `${ICON_ERROR}<div class="banner__body"></div>
    <button class="banner__close" type="button" aria-label="Dismiss">
      <svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg>
    </button>`;
  div.querySelector(".banner__body").textContent = message;
  div.querySelector(".banner__close").addEventListener("click", clearBanner);
  slot.append(div);
}

export function clearBanner() {
  $("banner-slot").innerHTML = "";
}

// --- Inspect lock ----------------------------------------------------------------------------

/** Why Inspect is locked, or "" when it is open (DESIGN.md: saved, calibrated, nothing unsaved). */
function inspectLockReason() {
  if (!state.board) return "Choose or create a board first";
  if (state.dirty || state.board.n_parts === 0) return "Save parts first";
  if (state.board.calibration_state === "running") return "Preparing board";
  if (state.board.calibration_state !== "ready") return "Save parts first";
  return "";
}

// --- Tabs ------------------------------------------------------------------------------------

function renderTabs() {
  const reason = inspectLockReason();
  const inspect = $("tab-inspect");
  inspect.setAttribute("aria-disabled", reason ? "true" : "false");
  $("inspect-reason").textContent = reason;
  if (reason && state.tab === "inspect") state.tab = "setup";
  for (const tab of document.querySelectorAll(".tab")) {
    const active = tab.dataset.tab === state.tab;
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
    $(tab.getAttribute("aria-controls")).hidden = !active;
  }
}

function selectTab(name) {
  if (name === "inspect" && inspectLockReason()) return;
  state.tab = name;
  renderTabs();
}

function setupTabs() {
  const tabs = [...document.querySelectorAll(".tab")];
  for (const tab of tabs) {
    tab.addEventListener("click", () => selectTab(tab.dataset.tab));
    // Arrow keys move between tabs (WAI-ARIA tabs pattern); a locked tab is skipped.
    tab.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      const i = tabs.indexOf(tab);
      const next = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
      if (next.getAttribute("aria-disabled") === "true") return;
      selectTab(next.dataset.tab);
      next.focus();
    });
  }
}

// --- Board dropdown ----------------------------------------------------------------------------

function boardLabel(p) {
  const parts = p.n_parts === 1 ? "1 part" : `${p.n_parts} parts`;
  return `${p.name} · ${parts}`;
}

function renderBoardSelect() {
  const sel = $("board-select");
  sel.innerHTML = "";
  const placeholder = new Option(state.profiles.length ? "Choose a saved board" : "No saved boards yet", "");
  placeholder.disabled = true;
  sel.append(placeholder);
  for (const p of state.profiles) {
    const opt = new Option(boardLabel(p), p.id);
    opt.title = p.name;
    sel.append(opt);
  }
  sel.value = state.board ? state.board.id : "";
  sel.disabled = state.profiles.length === 0;
}

async function refreshProfiles() {
  try {
    state.profiles = await api.listProfiles();
  } catch (err) {
    state.profiles = [];
    showError(`Couldn't load saved boards. ${err.message}`);
  }
  renderBoardSelect();
}

/** Ask before throwing away unsaved boxes. */
function confirmDiscard() {
  return !state.dirty || window.confirm("You have unsaved parts on this board. Discard them?");
}

async function openBoard(id) {
  clearBanner();
  try {
    state.board = await api.getProfile(id);
  } catch (err) {
    showError(`Couldn't open that board. ${err.message}`);
    if (hashBoard() === id) setHashBoard(null);
    renderBoardSelect();
    return;
  }
  state.dirty = false;
  // Until the Inspect screen exists (step 4.2) every board opens on Set up.
  state.tab = "setup";
  setHashBoard(id);
  setupKey = null; // rebuild the canvas even when re-opening the same board
  render();
}

function newBoard() {
  if (!confirmDiscard()) return;
  clearBanner();
  state.board = null;
  state.dirty = false;
  state.tab = "setup";
  setHashBoard(null);
  render();
}

// The open board's id lives in the URL hash (#b=<id>), so a refresh reopens it.
function hashBoard() {
  const m = /^#b=([0-9a-f]{8})$/.exec(location.hash);
  return m ? m[1] : null;
}

function setHashBoard(id) {
  history.replaceState(null, "", id ? `#b=${id}` : location.pathname);
}

function setupBoardControls() {
  const sel = $("board-select");
  sel.addEventListener("change", () => {
    const id = sel.value;
    if (!confirmDiscard()) {
      sel.value = state.board ? state.board.id : "";
      return;
    }
    openBoard(id);
  });
  $("new-board").addEventListener("click", newBoard);
}

// --- Set up screen: reference upload ---------------------------------------------------------

const NAME_MAX = 100; // app/storage.py keeps at most 100 characters

function renderUpload(body) {
  const field = document.createElement("div");
  field.className = "field";
  field.innerHTML = `
    <label class="field__label ui" for="board-name">Board name <span class="muted">(optional)</span></label>
    <input class="input field__input" id="board-name" type="text" maxlength="${NAME_MAX}"
           autocomplete="off" spellcheck="false" placeholder="Uses the photo's file name if empty">`;
  const nameInput = field.querySelector("input");

  const zone = createUploadZone({
    title: "Upload a photo of a good board",
    onError: showError,
    onFile: async (file) => {
      clearBanner();
      zone.setBusy("Uploading and checking the photo…");
      nameInput.disabled = true;
      try {
        const board = await api.createProfile(file, nameInput.value.trim());
        state.board = board;
        state.dirty = false;
        state.tab = "setup";
        setHashBoard(board.id);
        await refreshProfiles();
        render();
      } catch (err) {
        // Keep the zone and the typed name, so the user can just pick another photo.
        zone.setBusy(null);
        nameInput.disabled = false;
        showError(`Couldn't use that photo. ${err.message}`);
        zone.el.focus();
      }
    },
  });

  const hint = document.createElement("p");
  hint.className = "ui secondary upload-note";
  hint.textContent = "Take it from the same camera position you will use for the test photos. "
    + "Next you draw a box around each part and name it.";
  const card = document.createElement("div");
  card.className = "card";
  card.append(field, zone.el, hint);
  body.append(card);
}

// --- Set up screen -------------------------------------------------------------------------------

let annotator = null;  // Annotator for the open board
let panel = null;      // PartsPanel for the open board
let setupKey = null;   // which board the Set up body was built for ("new" = upload)

const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

function renderSetupHead() {
  const title = $("setup-title");
  const sub = $("setup-sub");
  if (!state.board) {
    title.textContent = "Set up a board";
    title.removeAttribute("title");
    sub.textContent = "";
    return;
  }
  const b = state.board;
  title.textContent = b.name;
  title.title = b.name;
  sub.innerHTML = "";
  const size = document.createElement("span");
  size.className = "num";
  size.textContent = `${b.image_size[0]} × ${b.image_size[1]} px`;
  const n = annotator ? annotator.boxes.size : b.n_parts;
  sub.append(size, ` · ${plural(n, "box", "boxes")}${state.dirty ? " · unsaved changes" : ""}`);
}

function renderAnnotate(body, b) {
  body.innerHTML = `
    <div class="annotate">
      <div class="canvas-panel">
        <div class="canvas-host" aria-label="Reference photo. Drag on the photo to draw a box around a part."></div>
        <div class="canvas-status ui secondary">Loading photo…</div>
      </div>
      <aside class="parts-panel card" aria-labelledby="parts-title">
        <div class="parts-panel__head">
          <h2 class="section-title" id="parts-title">Parts</h2>
          <span class="num muted" id="parts-count"></span>
        </div>
        <p class="ui secondary parts-panel__hint" id="parts-hint">Drag on the photo to draw a box around each part, then name it.</p>
        <ul class="parts-list" id="parts-list"></ul>
        <p class="ui muted parts-panel__keys">Select a box to move or resize it. Delete removes it, Esc deselects.</p>
      </aside>
    </div>`;
  const status = body.querySelector(".canvas-status");
  panel = new PartsPanel(body.querySelector("#parts-list"), {
    onSelect: (id) => annotator.select(id),
    onRename: (id, name) => annotator.rename(id, name),
    onDelete: (id) => annotator.remove(id),
  });
  annotator = new Annotator(body.querySelector(".canvas-host"), {
    imageUrl: b.display_url,
    imageSize: b.image_size,
    boxes: b.parts,
    onReady: () => status.remove(),
    onError: (msg) => { status.textContent = msg; showError(msg); },
    onChange: (boxes) => {
      state.dirty = true;
      syncPanel(boxes);
      renderSetupHead();
      renderTabs();
    },
    onSelect: (id) => panel.setSelected(id),
    onAdd: (id) => panel.focusName(id),
  });
  syncPanel(annotator.getBoxes());
}

function syncPanel(boxes) {
  panel.sync(boxes);
  $("parts-count").textContent = boxes.length ? String(boxes.length) : "";
  $("parts-hint").hidden = boxes.length > 0;
}

function renderSetup() {
  const key = state.board ? state.board.id : "new";
  if (key !== setupKey) {
    annotator?.destroy();
    annotator = null;
    panel = null;
    setupKey = key;
    const body = $("setup-body");
    body.innerHTML = "";
    if (state.board) renderAnnotate(body, state.board);
    else renderUpload(body);
  }
  renderSetupHead();
}

function render() {
  renderBoardSelect();
  renderSetup();
  renderTabs();
}

// --- Start -------------------------------------------------------------------------------------

window.addEventListener("beforeunload", (e) => {
  if (state.dirty) {
    e.preventDefault();
    e.returnValue = ""; // required by some browsers to show the prompt
  }
});

// Back/forward or an edited URL: open the board the hash names (asking first if boxes are unsaved).
window.addEventListener("hashchange", () => {
  const id = hashBoard();
  const current = state.board ? state.board.id : null;
  if (id === current) return;
  if (!confirmDiscard()) {
    setHashBoard(current);
    return;
  }
  state.dirty = false; // already confirmed; don't ask again in newBoard()
  if (id) openBoard(id);
  else newBoard();
});

setupTabs();
setupBoardControls();
render();
refreshProfiles().then(() => {
  const id = hashBoard();
  if (id) openBoard(id);
});

// Dev hook for the browser checks (tools drive the canvas through it); not used by the app.
window.__pcb = { state, get annotator() { return annotator; }, get panel() { return panel; } };
