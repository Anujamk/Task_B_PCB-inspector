// Parts panel: one row per box (name input + delete button), kept in sync with the canvas.
//
// Name rules are the server's (cv/regions.py validate_parts): non-empty, no
// surrounding spaces (we trim), unique, case-sensitive. Plus a UI cap of 40
// characters so labels and lists stay readable.

export const NAME_MAX = 40;

const ICON_DELETE = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <path d="M2.75 4.25h10.5M6.25 4.25V2.75h3.5v1.5M4.25 4.25l.6 9h6.3l.6-9M6.75 6.75v4M9.25 6.75v4"/></svg>`;

const ICON_WARN = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <path d="M8 2.25l6.25 11H1.75z" stroke-linejoin="round"/><path d="M8 6.5v3M8 11.25v.5"/></svg>`;

/** Plain-English problem with `name` given the other names, or "" if it's fine. */
export function nameProblem(name, otherNames) {
  const n = name.trim();
  if (!n) return "Type a name for this part.";
  if (otherNames.includes(n)) return `Another part is already called “${n}”. Use a different name.`;
  return "";
}

export class PartsPanel {
  /**
   * @param {HTMLElement} listEl  <ul> the rows go into
   * @param {object} cb  onSelect(id), onRename(id, name), onDelete(id); optional onEmptied()
   *                     to place focus when the last row was deleted from the keyboard
   */
  constructor(listEl, cb) {
    this.list = listEl;
    this.cb = cb;
    this.rows = new Map(); // id -> {li, input, error, touched}
    this.selected = null;
  }

  /** Add/remove rows to match `boxes` ([{id, name}] in canvas order); existing rows are kept as they are. */
  sync(boxes) {
    const ids = new Set(boxes.map((b) => b.id));
    // If focus was inside a row that goes away (its delete button), keyboard users would
    // be dropped to the top of the page: remember where it was to move focus on.
    let focusAt = -1;
    [...this.rows].forEach(([id, row], i) => {
      if (ids.has(id)) return;
      if (row.li.contains(document.activeElement)) focusAt = i;
      row.li.remove();
      this.rows.delete(id);
    });
    for (const b of boxes) {
      if (!this.rows.has(b.id)) this.list.append(this.makeRow(b));
    }
    // Duplicates can appear or disappear when another row is renamed or deleted.
    for (const id of this.rows.keys()) this.showError(id);
    if (focusAt >= 0) {
      // The row that took its place (the next one), else the new last row, else the panel.
      const rows = [...this.rows.values()];
      const next = rows[Math.min(focusAt, rows.length - 1)];
      if (next) next.del.focus();
      else this.cb.onEmptied?.();
    }
  }

  makeRow(b) {
    const li = document.createElement("li");
    li.className = "part-row";
    li.dataset.id = b.id;
    li.innerHTML = `
      <div class="part-row__main">
        <input class="input part-row__name" type="text" maxlength="${NAME_MAX}" autocomplete="off"
               spellcheck="false" placeholder="Part name, e.g. U4">
        <button class="btn btn--icon btn--danger part-row__delete" type="button">${ICON_DELETE}</button>
      </div>
      <p class="field-error part-row__error" hidden></p>
      <ul class="part-row__warnings" hidden></ul>`;
    const input = li.querySelector("input");
    const error = li.querySelector(".part-row__error");
    const del = li.querySelector(".part-row__delete");
    input.value = b.name;
    const row = { li, input, error, del, touched: Boolean(b.name), before: b.name };
    this.rows.set(b.id, row);
    error.id = `part-error-${b.id}`;
    this.label(b.id);

    li.addEventListener("pointerdown", (e) => {
      if (!e.target.closest(".part-row__delete")) this.cb.onSelect(b.id);
    });
    input.addEventListener("focus", () => {
      row.before = input.value;
      this.cb.onSelect(b.id);
    });
    // Live: the canvas label follows the typing.
    input.addEventListener("input", () => {
      this.cb.onRename(b.id, input.value.trim());
      if (row.touched) this.showError(b.id);
      this.label(b.id);
    });
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        if (this.commit(b.id)) input.blur();
      } else if (e.key === "Escape") {
        e.preventDefault();
        input.value = row.before;
        this.cb.onRename(b.id, row.before.trim());
        this.commit(b.id);
        input.blur();
      }
    });
    input.addEventListener("blur", () => this.commit(b.id));
    del.addEventListener("click", () => this.cb.onDelete(b.id));
    return li;
  }

  /** Trim, mark touched and show any problem. True when the name is fine. */
  commit(id) {
    const row = this.rows.get(id);
    if (!row) return true;
    const trimmed = row.input.value.trim();
    if (trimmed !== row.input.value) {
      row.input.value = trimmed;
      this.cb.onRename(id, trimmed);
    }
    row.touched = true;
    this.label(id);
    for (const other of this.rows.keys()) this.showError(other);
    return !this.problem(id);
  }

  problem(id) {
    const others = [...this.rows].filter(([oid]) => oid !== id).map(([, r]) => r.input.value.trim());
    return nameProblem(this.rows.get(id).input.value, others);
  }

  showError(id) {
    const row = this.rows.get(id);
    const msg = row.touched ? this.problem(id) : "";
    row.error.textContent = msg;
    row.error.hidden = !msg;
    row.input.setAttribute("aria-invalid", msg ? "true" : "false");
    if (msg) row.input.setAttribute("aria-describedby", row.error.id);
    else row.input.removeAttribute("aria-describedby");
  }

  /** Tooltip and accessible names that carry the (possibly truncated) part name. */
  label(id) {
    const row = this.rows.get(id);
    const name = row.input.value.trim();
    row.input.title = name;
    row.input.setAttribute("aria-label", name ? `Part name: ${name}` : "Part name (empty)");
    row.del.setAttribute("aria-label", name ? `Delete part ${name}` : "Delete this part");
    row.del.title = row.del.getAttribute("aria-label");
  }

  /** Show every problem (used before saving); returns true when all names are fine. */
  validateAll() {
    for (const row of this.rows.values()) row.touched = true;
    for (const id of this.rows.keys()) this.showError(id);
    const bad = [...this.rows.keys()].find((id) => this.problem(id));
    if (bad != null) this.focusName(bad);
    return bad == null;
  }

  hasProblems() {
    return [...this.rows.keys()].some((id) => this.problem(id));
  }

  setSelected(id) {
    this.selected = id;
    for (const [rid, row] of this.rows) {
      const sel = rid === id;
      row.li.classList.toggle("is-selected", sel);
      row.li.setAttribute("aria-current", sel ? "true" : "false");
      if (sel) row.li.scrollIntoView({ block: "nearest" });
    }
  }

  focusName(id) {
    const row = this.rows.get(id);
    if (!row) return;
    row.li.scrollIntoView({ block: "nearest" });
    row.input.focus();
    row.input.select();
  }

  /** Calibration warnings under each row, keyed by part name ({} clears them). */
  setWarnings(byName) {
    for (const row of this.rows.values()) {
      const list = row.li.querySelector(".part-row__warnings");
      const warns = byName[row.input.value.trim()] || [];
      list.innerHTML = "";
      for (const w of warns) {
        const li = document.createElement("li");
        li.innerHTML = ICON_WARN;
        li.append(document.createTextNode(w));
        list.append(li);
      }
      list.hidden = warns.length === 0;
      row.li.classList.toggle("has-warning", warns.length > 0);
    }
  }

  /** Read-only while saving: no typing, no deleting. */
  setLocked(locked) {
    for (const row of this.rows.values()) {
      row.input.disabled = locked;
      row.del.disabled = locked;
    }
  }
}
