// Inspect screen (DESIGN.md "Inspect"): choose up to 3 test photos, press "Check photos",
// then one result per photo and "Check more photos".
// Results stay in page memory when switching tabs. main.js calls setBoard() on every
// render (a different board clears them) and reset() after a save (new calibration).

import * as api from "./api.js";
import { createUploadZone, LIMITS } from "./upload.js";
import { resultCard } from "./results.js";

const ICON_PHOTO = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <rect x="2.25" y="3.25" width="11.5" height="9.5" rx="1"/><path d="M2.5 11l3.5-3.5 3 3 1.5-1.5 3 3"/></svg>`;
const ICON_REMOVE = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <path d="M4 4l8 8M12 4l-8 8"/></svg>`;
const SPINNER = `<svg class="icon spinner" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
  <path d="M8 2a6 6 0 1 1-6 6" stroke-linecap="round"/></svg>`;

const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

function formatSize(bytes) {
  return bytes >= 1024 * 1024 ? `${(bytes / (1024 * 1024)).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

const ICON_ERROR = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <circle cx="8" cy="8" r="6.25"/><path d="M8 4.75v4M8 10.75v.5"/></svg>`;

/** Same file chosen twice (the browser gives no path, so name + size + date is the best key). */
const sameFile = (a, b) => a.name === b.name && a.size === b.size && a.lastModified === b.lastModified;

/**
 * The server refuses the first photo it can't use with a message that starts with that
 * photo's file name ("x.jpg is 40 MB; …", "x.jpg: not an image …"). Returns the chosen
 * photos it names (the longest matching name wins: "a.jpg" vs "a.jpg.png") and the
 * reason with the name taken off, so the row can say it under the name.
 */
function rejectedPhotos(files, detail) {
  const names = files.map((f) => f.name).filter((n) => n && detail.startsWith(n));
  if (!names.length) return null;
  const name = names.reduce((a, b) => (b.length > a.length ? b : a));
  let reason = detail.slice(name.length).replace(/^:\s*/, "").trim();
  reason = reason.startsWith("is ") ? `This photo ${reason}` : reason.charAt(0).toUpperCase() + reason.slice(1);
  return { files: files.filter((f) => f.name === name), reason };
}

export class InspectScreen {
  /**
   * body: element the screen renders into; sub: the board line beside the page title;
   * actions: beside it, holds "Check more photos" while results are shown.
   * hooks: setBusy(on) locks the rest of the app while a check runs;
   * showError(message, action), showWarning(message), clearBanner();
   * boardGone() closes a board that was deleted while open.
   */
  constructor(body, sub, actions, hooks) {
    this.body = body;
    this.sub = sub;
    this.actions = actions;
    this.hooks = hooks;
    this.board = null;
    this.picked = [];     // File[] waiting to be checked
    this.rejected = new Map(); // File -> why the server refused it (shown on its row)
    this.results = null;  // { boardId, files, photos } from the last check
    this.running = false;
    this.zone = null;
  }

  /** Called on every app render: a different board starts from an empty picker. */
  setBoard(board) {
    const changed = (board?.id ?? null) !== (this.board?.id ?? null);
    this.board = board;
    if (changed) this.reset();
    this.renderHead();
  }

  /** Forget chosen photos and results (board changed or saved again). */
  reset() {
    this.picked = [];
    this.rejected.clear();
    this.clearResults();
    this.show();
  }

  /** Drop the results and free the photos' object URLs. */
  clearResults() {
    for (const url of this.results?.urls ?? []) URL.revokeObjectURL(url);
    this.results = null;
  }

  renderHead() {
    const b = this.board;
    const checked = this.results ? ` · ${plural(this.results.photos.length, "photo", "photos")} checked` : "";
    this.sub.textContent = b ? `${b.name} · ${plural(b.n_parts, "part", "parts")}${checked}` : "";
    this.sub.title = b ? b.name : "";
  }

  show() {
    this.zone = null;
    this.body.innerHTML = "";
    this.actions.innerHTML = "";
    this.renderHead();
    if (this.results) this.renderResults();
    else this.renderPicker();
  }

  // --- Picker -----------------------------------------------------------------------------------

  renderPicker() {
    const card = document.createElement("div");
    card.className = "card inspect-picker";
    this.zone = createUploadZone({
      title: "Upload test photos of the same board",
      multiple: true,
      onFiles: (files) => this.add(files),
      onError: (msg) => this.hooks.showError(msg),
    });
    const hint = document.createElement("p");
    hint.className = "ui secondary upload-note";
    hint.textContent = "Use the same camera position as the reference photo.";
    card.append(this.zone.el, hint);
    card.insertAdjacentHTML("beforeend", `
      <ul class="photo-list" id="photo-list" aria-label="Chosen photos"></ul>
      <div class="inspect-actions">
        <button class="btn btn--primary" id="check-btn" type="button">Check photos</button>
        <p class="ui muted" id="check-reason"></p>
      </div>`);
    this.body.append(card);
    card.querySelector("#check-btn").addEventListener("click", () => this.run());
    this.renderPicked();
  }

  /** Add photos that passed the quick checks; refuse the batch if it would go over 3. */
  add(files) {
    this.hooks.clearBanner();
    const fresh = files.filter((f) => !this.picked.some((p) => sameFile(p, f)));
    const dupes = files.length - fresh.length;
    if (this.picked.length + fresh.length > LIMITS.photos) {
      const left = LIMITS.photos - this.picked.length;
      this.hooks.showError(`Choose up to ${LIMITS.photos} photos at a time. `
        + (left > 0 ? `You can add ${plural(left, "more photo", "more photos")}.` : "Remove one before adding another."));
      return;
    }
    this.picked.push(...fresh);
    if (dupes) this.hooks.showError(dupes === 1 ? "That photo is already chosen." : "Some of those photos are already chosen.");
    this.renderPicked();
  }

  remove(i) {
    const [file] = this.picked.splice(i, 1);
    this.rejected.delete(file);
    this.hooks.clearBanner();
    this.renderPicked();
    (this.body.querySelector(".photo-row__remove") || this.zone.el).focus();
  }

  renderPicked() {
    const list = this.body.querySelector("#photo-list");
    if (!list) return;
    list.innerHTML = "";
    this.picked.forEach((file, i) => {
      const li = document.createElement("li");
      li.className = "photo-row";
      li.innerHTML = `${ICON_PHOTO}<span class="photo-row__name ui"></span><span class="num muted"></span>
        <button class="btn btn--icon photo-row__remove" type="button">${ICON_REMOVE}</button>`;
      li.querySelector(".photo-row__name").textContent = file.name;
      li.querySelector(".photo-row__name").title = file.name;
      li.querySelector(".num").textContent = formatSize(file.size);
      const problem = this.rejected.get(file);
      if (problem) {
        // Thicker red border + an error icon + the reason in words (not colour alone).
        li.classList.add("photo-row--rejected");
        const p = document.createElement("p");
        p.className = "ui photo-row__problem";
        p.id = `photo-problem-${i}`;
        p.innerHTML = ICON_ERROR;
        p.append(`Can't use this photo. ${problem}`);
        li.append(p);
        li.setAttribute("aria-describedby", p.id);
      }
      const btn = li.querySelector("button");
      btn.setAttribute("aria-label", `Remove ${file.name}`);
      btn.title = "Remove";
      btn.disabled = this.running;
      btn.addEventListener("click", () => this.remove(i));
      list.append(li);
    });
    list.hidden = this.picked.length === 0;

    const n = this.picked.length;
    if (this.running) this.zone.setBusy(`Checking ${plural(n, "photo", "photos")}…`);
    else {
      this.zone.setBusy(null);
      this.zone.setDisabled(n >= LIMITS.photos ? `${n} of ${LIMITS.photos} photos chosen. Remove one to change it.` : null);
    }
    // Sending a refused photo again would be refused again: it has to go first.
    const bad = this.picked.filter((f) => this.rejected.has(f)).length;
    const btn = this.body.querySelector("#check-btn");
    btn.disabled = this.running || n === 0 || bad > 0;
    btn.innerHTML = this.running ? `${SPINNER}Checking…` : n > 1 ? `Check ${n} photos` : "Check photos";
    btn.setAttribute("aria-busy", String(this.running));
    const reason = this.body.querySelector("#check-reason");
    reason.textContent = this.running ? "" : n === 0 ? "Choose at least one photo."
      : bad ? `Remove the photo marked above${bad > 1 ? "s" : ""} first.` : "";
    reason.hidden = !reason.textContent;
  }

  // --- Run ----------------------------------------------------------------------------------------

  async run() {
    if (this.running || !this.board || this.picked.length === 0) return;
    if (this.picked.some((f) => this.rejected.has(f))) return;
    const boardId = this.board.id;
    const files = [...this.picked];
    this.hooks.clearBanner();
    this.running = true;
    this.hooks.setBusy(true);
    this.renderPicked();
    let res;
    try {
      res = await api.inspect(boardId, files);
    } catch (err) {
      this.running = false;
      this.hooks.setBusy(false);
      if (this.board?.id !== boardId) return;
      if (api.isGone(err)) {
        this.hooks.boardGone();
        return;
      }
      // The chosen photos stay. Retry (same photos again) only when it can help.
      const refused = err.status >= 400 && err.status < 500 ? rejectedPhotos(files, err.message) : null;
      if (refused) for (const f of refused.files) this.rejected.set(f, refused.reason);
      this.renderPicked();
      if (refused) {
        // The reason is on the photo's row; the banner says which photo and what to do.
        this.hooks.showError(`Couldn't check the photos: ${refused.files[0].name} can't be used. `
          + "Remove it (the reason is under its name), then check again.");
        this.body.querySelector(".photo-row--rejected .photo-row__remove")?.focus();
      } else {
        this.hooks.showError(`Couldn't check the photos. ${err.message}`,
          api.canRetry(err) ? { label: "Retry", onClick: () => this.run() } : null);
      }
      return;
    }
    this.running = false;
    this.hooks.setBusy(false);
    if (this.board?.id !== boardId) return; // board changed meanwhile: these results don't belong here
    this.picked = [];
    this.rejected.clear();
    // The photo is shown from the user's own file (no second upload); the browser
    // applies EXIF rotation itself, like the server.
    this.results = { boardId, files, photos: res.photos, urls: files.map((f) => URL.createObjectURL(f)) };
    this.show();
    if (res.notice) this.hooks.showWarning(`${res.notice}.`);
    this.actions.querySelector("#check-more")?.focus();
  }

  // --- Results: up to 3 equal columns, one card per photo ------------------------------------------

  renderResults() {
    // "Check more photos" sits on the title line (with "N photos checked" in the board
    // line), so the result cards start higher: at 1366x768 with 125% scaling every
    // pixel of height counts.
    const more = document.createElement("button");
    more.className = "btn";
    more.id = "check-more";
    more.type = "button";
    more.textContent = "Check more photos";
    more.addEventListener("click", () => {
      this.clearResults();
      this.hooks.clearBanner();
      this.show();
      this.zone?.el.focus();
    });
    this.actions.append(more);
    const grid = document.createElement("div");
    grid.className = "results";
    grid.style.setProperty("--cols", String(this.results.photos.length));
    this.results.photos.forEach((photo, i) => grid.append(resultCard(photo, this.results.urls[i])));
    this.body.append(grid);
  }
}
