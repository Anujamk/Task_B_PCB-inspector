// One result card per test photo (DESIGN.md section 5 "Result card"), top to bottom:
// verdict block, warning banner (if any caveats), photo with boxes, file name,
// "Details" toggle (per-part numbers, collapsed by default).
//
// Boxes are an HTML layer over the <img>, positioned in % of the photo's full-res size
// (image_size from the API). They scale with the photo at any displayed size, and CSS
// borders are screen pixels, so stroke widths stay constant (DESIGN.md section 6).
// Results are never edited, so Konva would add nothing here.

import { boxPercent } from "./geometry.js";

const ICON_OK = `<svg class="icon-20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
  <path d="M4 10.5l4 4 8-9" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const ICON_CROSS = `<svg class="icon-20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
  <path d="M5 5l10 10M15 5L5 15" stroke-linecap="round"/></svg>`;
const ICON_WARN_20 = `<svg class="icon-20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">
  <path d="M10 3l7.5 13.5h-15z" stroke-linejoin="round"/><path d="M10 8.25v3.75M10 14.25v.5" stroke-linecap="round"/></svg>`;
const ICON_WARN = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <path d="M8 2.25l6.25 11H1.75z" stroke-linejoin="round"/><path d="M8 6.5v3M8 11.25v.5"/></svg>`;
// A drawn cross for missing parts: white halo under a red line, stretched over the box.
const CROSS = `<svg class="pbox__cross" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
  <path class="pbox__cross-halo" d="M0 0L100 100M100 0L0 100"/><path class="pbox__cross-line" d="M0 0L100 100M100 0L0 100"/></svg>`;

/**
 * Headline per DESIGN.md section 7. `ok_amber` alone does not make the verdict amber:
 * only an untrustworthy photo does, and it is never a green OK.
 */
export function verdictOf(photo) {
  if (photo.verdict === "MISSING") {
    return { kind: "missing", icon: ICON_CROSS, word: `${photo.missing.length} missing`, names: photo.missing.join(", ") };
  }
  if (!photo.results_trustworthy) return { kind: "warn", icon: ICON_WARN_20, word: "OK, check photo", names: "" };
  return { kind: "ok", icon: ICON_OK, word: "OK", names: "" };
}

function verdictBlock(photo) {
  const v = verdictOf(photo);
  const el = document.createElement("div");
  el.className = `verdict verdict--${v.kind}`;
  el.innerHTML = `<div class="verdict__head">${v.icon}<span class="verdict__word"></span></div>`;
  el.querySelector(".verdict__word").textContent = v.word;
  if (v.names) {
    const names = document.createElement("p");
    names.className = "verdict__names";
    names.textContent = v.names;
    el.append(names);
  }
  return el;
}

/** Amber banner, one line per caveat, high severity first (the API already sorts them). */
function caveatBanner(photo) {
  if (!photo.caveats.length) return null;
  const el = document.createElement("div");
  el.className = "banner banner--warn result-banner";
  el.innerHTML = `${ICON_WARN}<ul class="result-banner__list"></ul>`;
  const list = el.querySelector("ul");
  for (const c of photo.caveats) {
    const li = document.createElement("li");
    li.textContent = c.message;
    if (c.severity === "high") li.className = "is-high";
    list.append(li);
  }
  return el;
}

/** Box style per DESIGN.md section 6, from a part result. */
function boxStyle(part) {
  if (part.verdict === "MISSING") return "missing";
  return part.reliable ? "present" : "unreliable";
}

function boxEl(part, W, H, muted) {
  const style = boxStyle(part);
  // A missing part's match position means nothing: draw where it should be.
  const pct = boxPercent(style === "missing" ? part.expected_box : part.matched_box, W, H);
  if (!pct) return null;
  const el = document.createElement("div");
  el.className = `pbox pbox--${style}${muted ? " is-muted" : ""}`;
  el.style.left = `${pct.left}%`;
  el.style.top = `${pct.top}%`;
  el.style.width = `${pct.width}%`;
  el.style.height = `${pct.height}%`;
  el.dataset.name = part.name;
  if (style === "missing") el.innerHTML = CROSS;
  const label = document.createElement("span");
  label.className = "pbox__label";
  label.textContent = style === "unreliable" ? `${part.name}: low confidence (${part.warnings.join("; ")})` : part.name;
  el.append(label);
  return el;
}

/**
 * Labels sit above the box and move inside it when they would leave the photo at the
 * top. Sideways they start at the box's left edge and shift left just enough to stay
 * inside the photo. Runs whenever the displayed photo size changes (load, window
 * resize, tab shown).
 */
function layoutLabels(frame) {
  const fw = frame.clientWidth;
  if (!fw) return; // hidden tab: the ResizeObserver runs this again when shown
  for (const box of frame.querySelectorAll(".pbox")) {
    const label = box.querySelector(".pbox__label");
    label.style.maxWidth = `${fw}px`;
    box.classList.toggle("label-inside", box.offsetTop < label.offsetHeight + 4);
    // Label x relative to the box's border edge (offsetLeft is the box's outer edge).
    const border = box.clientLeft;
    const want = -border;                                    // flush with the box's outer edge
    const maxX = fw - box.offsetLeft - label.offsetWidth - border;  // right edge of the photo
    const minX = -box.offsetLeft - border;                   // left edge of the photo
    label.style.left = `${Math.max(minX, Math.min(want, maxX))}px`;
  }
}

/**
 * The photo with its boxes. `large` is the enlarged view (dialog): every label shown, not
 * just missing ones, since there is room and nothing else to look at.
 */
function photoWithBoxes(photo, url, large = false) {
  const fig = document.createElement("figure");
  fig.className = `result-photo${large ? " result-photo--large" : ""}`;
  fig.innerHTML = `<div class="result-photo__frame"><img alt=""><div class="result-photo__boxes" aria-hidden="true"></div></div>
    <figcaption class="result-photo__name ui secondary"></figcaption>`;
  const frame = fig.querySelector(".result-photo__frame");
  const img = fig.querySelector("img");
  const layer = fig.querySelector(".result-photo__boxes");
  const caption = fig.querySelector("figcaption");
  caption.textContent = photo.filename;
  caption.title = photo.filename;
  img.alt = `Test photo ${photo.filename}`;
  const [W, H] = photo.image_size;

  // Present first, missing last, so missing boxes and their labels are drawn on top;
  // bigger boxes before smaller ones, so a small box inside a big one stays hoverable.
  const area = (p) => p.expected_box[2] * p.expected_box[3];
  const order = [...photo.parts].sort((a, b) =>
    (a.verdict === "MISSING") - (b.verdict === "MISSING") || area(b) - area(a));
  for (const part of order) {
    const el = boxEl(part, W, H, !photo.results_trustworthy);
    if (el) layer.append(el);
  }

  img.addEventListener("load", () => {
    // The browser applies EXIF rotation like the server does, so the sizes must match.
    // If they don't, boxes would land in the wrong place: say so instead of drawing them.
    if (img.naturalWidth !== W || img.naturalHeight !== H) {
      layer.remove();
      note(fig, `Boxes not shown: the browser displays this photo at ${img.naturalWidth} × ${img.naturalHeight} px, `
        + `but it was checked at ${W} × ${H} px. The verdict above still applies.`);
      return;
    }
    layoutLabels(frame);
  });
  img.addEventListener("error", () => {
    frame.remove();
    note(fig, "This photo can't be shown in the browser. The verdict above still applies.");
  });
  fig.resizeObserver = new ResizeObserver(() => layoutLabels(frame));
  fig.resizeObserver.observe(frame);
  img.src = url;
  return fig;
}

// --- Enlarged photo: one shared native <dialog> (focus trap, Esc and backdrop for free) ----

const ICON_CLOSE = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <path d="M4 4l8 8M12 4l-8 8"/></svg>`;
const ICON_ENLARGE = `<svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <path d="M9.5 2.75h3.75V6.5M6.5 13.25H2.75V9.5M13.25 2.75L9 7M2.75 13.25L7 9"/></svg>`;

let dialog = null;
let opener = null; // the card photo that opened the dialog; gets focus back on close

function photoDialog() {
  if (dialog) return dialog;
  dialog = document.createElement("dialog");
  dialog.className = "photo-dialog";
  dialog.setAttribute("aria-labelledby", "photo-dialog-name");
  dialog.innerHTML = `
    <div class="photo-dialog__inner">
      <div class="photo-dialog__head">
        <h2 class="photo-dialog__name ui" id="photo-dialog-name"></h2>
        <p class="photo-dialog__verdict ui"></p>
        <button class="btn btn--icon photo-dialog__close" type="button" aria-label="Close" title="Close (Esc)">${ICON_CLOSE}</button>
      </div>
      <div class="photo-dialog__body"></div>
    </div>`;
  dialog.querySelector(".photo-dialog__close").addEventListener("click", () => dialog.close());
  // The inner box fills the dialog, so a click whose target is the dialog itself is on the backdrop.
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
  dialog.addEventListener("close", () => {
    const body = dialog.querySelector(".photo-dialog__body");
    body.querySelector(".result-photo")?.resizeObserver.disconnect();
    body.innerHTML = "";
    if (opener?.isConnected) opener.focus();
    opener = null;
  });
  document.body.append(dialog);
  return dialog;
}

function openPhoto(photo, url, from) {
  const d = photoDialog();
  const v = verdictOf(photo);
  d.querySelector(".photo-dialog__name").textContent = photo.filename;
  d.querySelector(".photo-dialog__name").title = photo.filename;
  const verdict = d.querySelector(".photo-dialog__verdict");
  verdict.className = `photo-dialog__verdict ui verdict--${v.kind}`;
  verdict.innerHTML = v.icon;
  verdict.append(v.names ? `${v.word}: ${v.names}` : v.word);
  verdict.title = verdict.textContent;
  const fig = photoWithBoxes(photo, url, true);
  d.querySelector(".photo-dialog__body").append(fig);
  opener = from;
  d.showModal();
  d.querySelector(".photo-dialog__close").focus();
}

/** Make the card's photo open the enlarged view (click, Enter or Space). */
function makeEnlargeable(fig, photo, url) {
  const frame = fig.querySelector(".result-photo__frame");
  frame.tabIndex = 0;
  frame.setAttribute("role", "button");
  frame.setAttribute("aria-label", `Enlarge ${photo.filename}`);
  frame.title = "Click to enlarge";
  frame.insertAdjacentHTML("beforeend", `<span class="result-photo__enlarge" aria-hidden="true">${ICON_ENLARGE}</span>`);
  frame.addEventListener("click", () => openPhoto(photo, url, frame));
  frame.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      openPhoto(photo, url, frame);
    }
  });
}

function note(fig, text) {
  const p = document.createElement("p");
  p.className = "ui result-photo__note";
  p.textContent = text;
  fig.querySelector("figcaption").before(p);
}

const TRIGGER = { zncc: "ZNCC", core: "Core", both: "Both" };
/** One decimal with a true minus sign (lines up in mono); -0.04 shows as 0.0, not −0.0. */
function fmt(v) {
  const s = Math.abs(v).toFixed(1);
  return v < 0 && s !== "0.0" ? `−${s}` : s;
}

/**
 * Details: per part, how far each check's score dropped below what that part scored on
 * its own jittered copies at calibration, in units of their spread. MISSING when either
 * drop is above k (DECISIONS #4), so a drop above k is the reason for the verdict and
 * is set in bold red as well as named in the Trigger column.
 */
function detailsPanel(photo) {
  const el = document.createElement("details");
  el.className = "result-details";
  el.innerHTML = `
    <summary class="result-details__toggle ui">
      <svg class="icon result-details__chevron" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
        <path d="M6 3.5L10.5 8 6 12.5"/></svg>Details</summary>
    <div class="result-details__scroll">
      <table class="details-table ui">
        <thead><tr>
          <th scope="col">Part</th><th scope="col">Verdict</th>
          <th scope="col" class="n" title="How far the ZNCC score fell below calibration, in spreads">ZNCC drop</th>
          <th scope="col" class="n" title="How far the core-vs-ring score fell below calibration, in spreads">Core drop</th>
          <th scope="col" class="n" title="Threshold: a drop above k means missing">k</th>
          <th scope="col">Trigger</th>
        </tr></thead>
        <tbody></tbody>
      </table>
    </div>`;
  const body = el.querySelector("tbody");
  for (const p of photo.parts) {
    const tr = document.createElement("tr");
    tr.className = p.verdict === "MISSING" ? "is-missing" : "";
    const cells = [
      [p.name, "name"],
      [p.verdict === "MISSING" ? "Missing" : "Present", ""],
      [fmt(p.zncc_drop), `n${p.zncc_drop > p.k ? " over" : ""}`],
      [fmt(p.core_drop), `n${p.core_drop > p.k ? " over" : ""}`],
      [p.k.toFixed(1), "n"],
      [p.trigger ? TRIGGER[p.trigger] : "–", p.trigger ? "" : "muted"],
    ];
    for (const [text, cls] of cells) {
      const td = document.createElement(cls === "name" ? "th" : "td");
      if (cls === "name") td.scope = "row";
      td.className = cls;
      td.textContent = text;
      tr.append(td);
    }
    const name = tr.firstChild;
    name.title = p.name;
    if (!p.reliable) {
      // Low confidence: an icon and the reason, never colour alone.
      name.insertAdjacentHTML("beforeend", ` <svg class="icon details-table__warn" viewBox="0 0 16 16" fill="none" stroke="currentColor"
        stroke-width="1.5" role="img" aria-label="low confidence"><path d="M8 2.25l6.25 11H1.75z" stroke-linejoin="round"/>
        <path d="M8 6.5v3M8 11.25v.5"/></svg>`);
      name.title = `${p.name}: low confidence (${p.warnings.join("; ")})`;
    }
    body.append(tr);
  }
  return el;
}

/** The whole card for one photo; `url` is an object URL of the photo the user chose. */
export function resultCard(photo, url) {
  const card = document.createElement("article");
  card.className = "card result";
  const v = verdictOf(photo);
  card.setAttribute("aria-label", `${photo.filename}: ${v.word}${v.names ? ` (${v.names})` : ""}`);
  card.dataset.verdict = photo.verdict;
  card.append(verdictBlock(photo));
  const banner = caveatBanner(photo);
  if (banner) card.append(banner);
  const fig = photoWithBoxes(photo, url);
  makeEnlargeable(fig, photo, url);
  card.append(fig, detailsPanel(photo));
  return card;
}
