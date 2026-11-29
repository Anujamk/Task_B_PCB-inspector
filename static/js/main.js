// App shell: state, tabs, board dropdown, "New board".
// Screens render from `state`; later steps add the upload, canvas and parts panel.

import * as api from "./api.js";
import { createUploadZone } from "./upload.js";
import { Annotator } from "./canvas.js";
import { PartsPanel } from "./parts.js";
import { InspectScreen } from "./inspect.js";

const state = {
  profiles: [],     // ProfileSummary[] for the dropdown
  board: null,      // Profile currently open, or null for "new board"
  dirty: false,     // unsaved box changes (set by the annotation screen)
  tab: "setup",
  loading: true,    // start-up: saved boards (and the board in the address) not loaded yet
};

const $ = (id) => document.getElementById(id);

// --- Banners -------------------------------------------------------------------------------

const ICON_ERROR = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <circle cx="8" cy="8" r="6.25"/><path d="M8 4.75v4M8 10.75v.5"/></svg>`;

const ICON_WARN = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <path d="M8 2.25l6.25 11H1.75z" stroke-linejoin="round"/><path d="M8 6.5v3M8 11.25v.5"/></svg>`;

/**
 * One banner at a time above the screen. kind "error" (what failed + what to do) or
 * "warn"; `action` {label, onClick} adds a button such as "Retry".
 */
function showBanner(kind, message, action = null) {
  const slot = $("banner-slot");
  slot.innerHTML = "";
  const div = document.createElement("div");
  div.className = `banner banner--${kind}`;
  div.setAttribute("role", kind === "error" ? "alert" : "status");
  div.innerHTML = `${kind === "error" ? ICON_ERROR : ICON_WARN}<div class="banner__body"></div>
    <button class="banner__close" type="button" aria-label="Dismiss">
      <svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg>
    </button>`;
  div.querySelector(".banner__body").textContent = message;
  if (action) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn banner__action";
    btn.textContent = action.label;
    btn.addEventListener("click", () => { clearBanner(); action.onClick(); });
    div.querySelector(".banner__close").before(btn);
  }
  div.querySelector(".banner__close").addEventListener("click", clearBanner);
  slot.append(div);
}

export function showError(message, action = null) {
  showBanner("error", message, action);
}

function showWarning(message) {
  showBanner("warn", message);
}

export function clearBanner() {
  $("banner-slot").innerHTML = "";
}

// --- Inspect lock ----------------------------------------------------------------------------

/** Why Inspect is locked, or "" when it is open (DESIGN.md: saved, calibrated, nothing unsaved). */
function inspectLockReason() {
  if (!state.board) return "Choose or create a board first";
  if (saving) return "Preparing board"; // edits count as unsaved until the save finishes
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
  inspect.title = reason; // the visible reason is hidden in narrow windows (style.css)
  if (reason && state.tab === "inspect") state.tab = "setup";
  for (const tab of document.querySelectorAll(".tab")) {
    const active = tab.dataset.tab === state.tab;
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
    $(tab.getAttribute("aria-controls")).hidden = !active || state.loading;
  }
  $("screen-loading").hidden = !state.loading;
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
  const text = state.loading ? "Loading boards…" : state.profiles.length ? "Choose a saved board" : "No saved boards yet";
  const placeholder = new Option(text, "");
  placeholder.disabled = true;
  sel.append(placeholder);
  for (const p of state.profiles) {
    const opt = new Option(boardLabel(p), p.id);
    opt.title = p.name;
    sel.append(opt);
  }
  sel.value = state.board ? state.board.id : "";
  sel.disabled = state.loading || busy || state.profiles.length === 0;
  $("new-board").disabled = state.loading || busy;
}

/**
 * Reload the dropdown's list. Returns false if the server couldn't be reached; the error
 * banner then offers `retry` (by default this same reload; at start-up the whole start).
 */
async function refreshProfiles(retry = refreshProfiles) {
  let ok = true;
  try {
    state.profiles = await api.listProfiles();
  } catch (err) {
    ok = false;
    showError(`Couldn't load saved boards. ${err.message}`,
      api.canRetry(err) ? { label: "Retry", onClick: () => retry() } : null);
  }
  renderBoardSelect();
  renderSetupHead(); // the empty-state sentence depends on whether boards exist
  return ok;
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
    if (api.isGone(err) && state.board?.id === id) { // re-opening the open board, now deleted
      await boardGone();
      return;
    }
    if (hashBoard() === id) setHashBoard(null);
    if (state.loading) { // start-up: fall back to the empty Set up screen
      state.loading = false;
      render();
    } else {
      renderBoardSelect();
    }
    if (api.isGone(err)) {
      await refreshProfiles(); // the list still had it: drop it from the dropdown
      showError(`${GONE} Choose another board or create a new one.`);
    } else {
      showError(`Couldn't open that board. ${err.message}`,
        api.canRetry(err) ? { label: "Retry", onClick: () => openBoard(id) } : null);
    }
    return;
  }
  // Opened through the address (Back/Forward, edited URL) after the list was loaded:
  // the board may be newer than the list, so the dropdown couldn't show it.
  if (!state.profiles.some((p) => p.id === id)) await refreshProfiles();
  state.loading = false;
  state.dirty = false;
  // A ready saved board opens on Inspect; anything else needs Set up first (DESIGN.md flow).
  state.tab = inspectLockReason() ? "setup" : "inspect";
  setHashBoard(id);
  setupKey = null; // rebuild the canvas even when re-opening the same board
  render();
  showCalibration(state.board.calibration);
  if (state.board.calibration_state === "running") watchCalibration(id);
}

const GONE = "This board no longer exists.";

/**
 * The open board's folder was deleted (only possible by hand, outside the app). Close it
 * without asking about unsaved boxes (there is nothing left to save them to), go back to
 * the empty Set up screen, and refresh the dropdown so the board disappears from it.
 */
async function boardGone() {
  state.board = null;
  state.dirty = false;
  state.loading = false;
  state.tab = "setup";
  saving = false;
  setHashBoard(null);
  render(); // a new Set up body also ends the editing lock
  setBusy(false);
  await refreshProfiles();
  showError(`${GONE} Choose another board or create a new one.`);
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
        clearBanner();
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
    // Empty state (DESIGN.md): one sentence on what to do; the upload zone is the action.
    sub.textContent = state.profiles.length
      ? "Upload a photo of a new board, or choose a saved board at the top right."
      : "Upload a photo of a good board, draw a box around each part, then check test photos.";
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
        <div class="canvas-tools">
          <span class="num canvas-zoom" id="canvas-zoom" title="Screen pixels per photo pixel"></span>
          <button class="btn" id="canvas-fit" type="button" title="Show the whole photo">
            <svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
              <path d="M2.75 6V2.75H6M10 2.75h3.25V6M13.25 10v3.25H10M6 13.25H2.75V10"/></svg>
            Fit
          </button>
        </div>
      </div>
      <aside class="parts-panel card" aria-labelledby="parts-title">
        <div class="parts-panel__head">
          <h2 class="section-title" id="parts-title" tabindex="-1">Parts</h2>
          <span class="num muted" id="parts-count"></span>
        </div>
        <p class="ui secondary parts-panel__hint" id="parts-hint">Drag on the photo to draw a box around each part, then name it.</p>
        <ul class="parts-list" id="parts-list"></ul>
        <div class="save-area">
          <p class="ui muted parts-panel__keys">Delete removes · Esc deselects · Scroll zooms · Space + drag pans</p>
          <div class="progress" id="save-progress" hidden>
            <div class="progress__track" role="progressbar" aria-label="Preparing board" aria-valuemin="0">
              <div class="progress__bar"></div>
            </div>
            <p class="ui secondary" id="save-progress-text">Preparing board</p>
          </div>
          <p class="ui secondary save-status" id="save-status" hidden></p>
          <button class="btn btn--primary save-btn" id="save-btn" type="button">Save board</button>
          <p class="ui muted save-reason" id="save-reason" hidden></p>
        </div>
      </aside>
    </div>`;
  $("save-btn").addEventListener("click", () => {
    if (canInspect()) selectTab("inspect");
    else saveBoard();
  });
  const status = body.querySelector(".canvas-status");
  panel = new PartsPanel(body.querySelector("#parts-list"), {
    onSelect: (id) => annotator.select(id),
    onRename: (id, name) => annotator.rename(id, name),
    onDelete: (id) => annotator.remove(id),
    onEmptied: () => $("parts-title").focus(), // the hint under it says what to do next
  });
  annotator = new Annotator(body.querySelector(".canvas-host"), {
    imageUrl: b.display_url,
    imageSize: b.image_size,
    boxes: b.parts,
    onReady: () => status.remove(),
    onError: (msg) => { status.textContent = msg; showError(msg); },
    onChange: (boxes) => {
      state.dirty = true;
      // The low-confidence summary describes the saved boxes; after an edit it may be wrong.
      if (document.querySelector("#banner-slot .banner--warn")) clearBanner();
      syncPanel(boxes);
      renderSetupHead();
      renderTabs();
      renderSaveArea();
    },
    onSelect: (id) => panel.setSelected(id),
    onAdd: (id) => panel.focusName(id),
    onView: (view) => { $("canvas-zoom").textContent = `${Math.round(view.scale * 100)}%`; },
  });
  $("canvas-fit").addEventListener("click", () => annotator.fit());
  calWarnings = {};
  syncPanel(annotator.getBoxes());
  saveInfo = "";
  renderSaveArea();
}

// Calibration warnings apply to the boxes they were computed for. Kept per name with
// that box, and shown only while the part still has exactly that name and box:
// resizing or renaming a part hides its warning until the board is saved again.
let calWarnings = {};  // name -> {box: [x,y,w,h], warnings: [...]}

function currentWarnings(boxes) {
  const out = {};
  for (const b of boxes) {
    const w = calWarnings[b.name];
    if (w && w.box.join() === b.box.join()) out[b.name] = w.warnings;
  }
  return out;
}

function syncPanel(boxes) {
  panel.sync(boxes);
  panel.setWarnings(currentWarnings(boxes));
  $("parts-count").textContent = boxes.length ? String(boxes.length) : "";
  $("parts-hint").hidden = boxes.length > 0;
}

// --- Save: PUT parts (server calibrates, ~6-16 s) while polling the profile for progress ----------

const POLL_MS = 500;
let busy = false;      // saving, checking photos or a background recalibration: editing is locked
let saving = false;    // a save the user started is running (warn before leaving)
let saveInfo = "";     // "Saved · calibrated in 6.4 s" after the last save

function canInspect() {
  return !inspectLockReason();
}

/** Lock or unlock everything that could change the board while it is being calibrated. */
function setBusy(on) {
  busy = on;
  annotator?.setLocked(on);
  panel?.setLocked(on);
  $("board-select").disabled = on || state.profiles.length === 0;
  $("new-board").disabled = on;
  if (!on) showProgress(null);
  renderSaveArea();
}

function showProgress(progress) {
  const box = $("save-progress");
  if (!box) return;
  box.hidden = !busy;
  const done = progress ? progress.done : 0;
  const total = progress ? progress.total : (annotator ? annotator.boxes.size : 0);
  const track = box.querySelector(".progress__track");
  track.setAttribute("aria-valuemax", String(total || 1));
  track.setAttribute("aria-valuenow", String(done));
  box.querySelector(".progress__bar").style.width = `${total ? (100 * done) / total : 0}%`;
  $("save-progress-text").textContent = total ? `Preparing board · ${done} of ${plural(total, "part", "parts")}`
    : "Preparing board";
}

function renderSaveArea() {
  const btn = $("save-btn");
  if (!btn) return;
  const n = annotator ? annotator.boxes.size : 0;
  const ready = canInspect();
  btn.textContent = ready ? "Go to inspect" : "Save board";
  let reason = "";
  if (busy) reason = "Wait until the board is ready.";
  else if (!ready && n === 0) reason = "Draw at least one box first.";
  btn.disabled = Boolean(reason);
  $("save-reason").textContent = reason;
  $("save-reason").hidden = !reason || busy;
  const status = $("save-status");
  status.textContent = !busy && !state.dirty ? saveInfo : "";
  status.hidden = !status.textContent;
}

/** Warnings under the rows, a summary banner when some parts are unreliable, the one-time notice. */
function showCalibration(report) {
  if (!report || !panel) return;
  const st = report.status;
  if (st.state === "failed") {
    showError(["Preparing the board failed.", st.error, "Save the board again to retry."].filter(Boolean).join(" "));
    return;
  }
  if (st.state !== "ready") return;
  // Calibrated boxes = the saved parts (state.board.parts is refreshed after a save).
  const savedBox = Object.fromEntries((state.board.parts || []).map((p) => [p.name, p.box]));
  calWarnings = Object.fromEntries(report.parts.filter((p) => savedBox[p.name])
    .map((p) => [p.name, { box: savedBox[p.name], warnings: p.warnings }]));
  panel.setWarnings(currentWarnings(annotator.getBoxes()));
  saveInfo = st.elapsed_s != null ? `Saved · board prepared in ${st.elapsed_s.toFixed(1)} s.` : "Saved.";
  // One banner, one line per message (DESIGN.md warning banner): the one-time
  // recalibration notice and the low-confidence summary can both apply.
  const lines = [];
  if (st.notice) lines.push(`${st.notice}.`);
  const weak = report.parts.filter((p) => !p.reliable);
  if (weak.length) {
    lines.push(`${plural(weak.length, "part", "parts")} may be checked with low confidence `
      + `(${weak.map((p) => p.name).join(", ")}). The warning under ${weak.length === 1 ? "it" : "each"} says what to change.`);
  }
  if (lines.length) showWarning(lines.join("\n"));
  renderSaveArea();
}

/**
 * Poll the profile while the server calibrates; calls onProgress(profile) until stop() is
 * called. onGone() (if given) runs once if the board turns out to be deleted.
 */
function pollProgress(pid, onProgress, onGone = null) {
  let stopped = false;
  const tick = async () => {
    if (stopped) return;
    try {
      const p = await api.getProfile(pid);
      if (!stopped && p.calibration) onProgress(p);
    } catch (err) {
      // A missed poll is harmless; the next one or the PUT result decides.
      if (onGone && api.isGone(err) && !stopped) {
        stopped = true;
        onGone();
        return;
      }
    }
    if (!stopped) timer = setTimeout(tick, POLL_MS);
  };
  let timer = setTimeout(tick, POLL_MS);
  return () => { stopped = true; clearTimeout(timer); };
}

async function saveBoard() {
  if (busy || !annotator || !state.board) return;
  if (!panel.validateAll()) return; // shows every name problem and focuses the first
  if (annotator.boxes.size === 0) return;
  clearBanner();
  const pid = state.board.id;
  const parts = annotator.getBoxes().map(({ name, box }) => ({ name, box }));
  annotator.select(null);
  saving = true;
  setBusy(true);
  renderTabs();
  showProgress({ done: 0, total: parts.length });
  const stop = pollProgress(pid, (p) => {
    const pr = p.calibration.status.progress;
    if (busy && pr) showProgress(pr);
  });
  let report;
  try {
    report = await api.putParts(pid, parts);
  } catch (err) {
    stop();
    saving = false;
    if (api.isGone(err)) {
      await boardGone();
      return;
    }
    setBusy(false);
    renderTabs(); // back to "Save parts first"
    // Boxes stay as they are (still unsaved). Retry sends the same request again, but only
    // when the server was unreachable or failed itself: a refused box would be refused again.
    showError(`Couldn't save the board. ${err.message}`,
      api.canRetry(err) ? { label: "Retry", onClick: saveBoard } : null);
    return;
  }
  stop();
  saving = false;
  state.dirty = false;
  try {
    state.board = await api.getProfile(pid);
  } catch {
    // The save worked; only the refresh failed. Reflect the saved state locally.
    state.board = { ...state.board, n_parts: parts.length, calibration_state: report.status.state, parts };
  }
  setBusy(false);
  inspect.reset(); // old results were made with the old calibration
  await refreshProfiles();
  render();
  showCalibration(report);
  $("save-btn").focus();
}

/** A board opened while the server recalibrates it in the background (settings changed). */
function watchCalibration(pid) {
  setBusy(true);
  showProgress(state.board.calibration?.status.progress);
  const stop = pollProgress(pid, (p) => {
    const st = p.calibration.status;
    if (st.state === "running") {
      showProgress(st.progress);
      return;
    }
    stop();
    if (!state.board || state.board.id !== pid) return;
    state.board = p;
    setBusy(false);
    inspect.reset();
    render();
    showCalibration(p.calibration);
  }, () => { if (state.board?.id === pid) boardGone(); }); // otherwise the lock would never end
}

function renderSetup() {
  const key = state.board ? state.board.id : "new";
  if (key !== setupKey) {
    annotator?.destroy();
    annotator = null;
    panel = null;
    busy = false;
    setupKey = key;
    const body = $("setup-body");
    body.innerHTML = "";
    if (state.board) renderAnnotate(body, state.board);
    else renderUpload(body);
  }
  renderSetupHead();
}

// --- Inspect screen --------------------------------------------------------------------------------

const inspect = new InspectScreen($("inspect-body"), $("inspect-sub"), $("inspect-actions"), {
  setBusy,
  showError,
  showWarning,
  clearBanner,
  boardGone: () => boardGone(),
});

function render() {
  renderBoardSelect();
  renderSetup();
  inspect.setBoard(state.board);
  renderTabs();
}

// --- Start -------------------------------------------------------------------------------------

// Warn before leaving with unsaved boxes, or while a save or a photo check you started is
// still running (its result would be lost). A background recalibration doesn't count:
// the server finishes it either way.
window.addEventListener("beforeunload", (e) => {
  if (state.dirty || saving || inspect.running) {
    e.preventDefault();
    e.returnValue = ""; // required by some browsers to show the prompt
  }
});

// Back/forward or an edited URL: open the board the hash names (asking first if boxes are unsaved).
window.addEventListener("hashchange", () => {
  const id = hashBoard();
  const current = state.board ? state.board.id : null;
  if (id === current) return;
  if (busy || !confirmDiscard()) { // never switch boards in the middle of a calibration
    setHashBoard(current);
    return;
  }
  state.dirty = false; // already confirmed; don't ask again in newBoard()
  if (id) openBoard(id);
  else newBoard();
});

/**
 * Load the saved boards, then the board named in the address (if any), behind the
 * loading screen. If the server can't be reached the banner's Retry runs this again.
 */
async function start() {
  state.loading = true;
  $("loading-text").textContent = "Loading saved boards…";
  render();
  if (!(await refreshProfiles(start))) {
    $("loading-text").textContent = "Waiting for the app server…";
    return; // stay on the loading screen; the banner says what to do and offers Retry
  }
  clearBanner();
  const id = hashBoard();
  if (id) {
    await openBoard(id); // ends the loading state itself, also when the board is gone
  } else {
    state.loading = false;
    render();
  }
}

setupTabs();
setupBoardControls();
start();

// Dev hook for the browser checks (tools drive the canvas through it); not used by the app.
window.__pcb = { state, inspect, timeouts: api.TIMEOUTS, get annotator() { return annotator; }, get panel() { return panel; } };
