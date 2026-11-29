// Upload zone (DESIGN.md "Upload zone"): drag and drop, click, or keyboard (Enter / Space).
// Quick checks here (format by name/type, size) only give faster feedback; the
// server checks everything again (format by content, 30 MB, 50 MP).

// Same limits as cv/config.py (MAX_UPLOAD_MB, MAX_IMAGE_MP, MAX_PHOTOS).
export const LIMITS = { mb: 30, mp: 50, photos: 3 };

const TYPES = ["image/jpeg", "image/png", "image/webp"];
const EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp"];
export const ACCEPT = [...EXTENSIONS, ...TYPES].join(",");

const ICON_UPLOAD = `<svg class="icon-20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
  <path d="M10 13V3.5M6 7.5l4-4 4 4M3.5 12.5v3a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1v-3"/></svg>`;
const SPINNER = `<svg class="icon-20 spinner" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
  <path d="M10 2.5a7.5 7.5 0 1 1-7.5 7.5" stroke-linecap="round"/></svg>`;

/** Plain-English reason a file can't be used, or "" if it looks fine. */
export function checkFile(file) {
  const name = file.name.toLowerCase();
  const okType = TYPES.includes(file.type) || EXTENSIONS.some((ext) => name.endsWith(ext));
  if (!okType) return `${file.name} isn't a JPG, PNG or WebP photo. Choose one of those.`;
  if (file.size > LIMITS.mb * 1024 * 1024) {
    return `${file.name} is larger than ${LIMITS.mb} MB. Use a smaller photo.`;
  }
  if (file.size === 0) return `${file.name} is empty. Choose another photo.`;
  return "";
}

/**
 * Build an upload zone.
 * Single mode: onFile(file) gets a file that passed the quick checks.
 * Multiple mode (test photos): onFiles(files) gets every file that passed; the caller
 * decides how many fit. onError(message) explains any file that did not pass.
 * Returns { el, setBusy(text | null), setDisabled(text | null) }.
 */
export function createUploadZone({ title, onFile, onFiles, onError, multiple = false }) {
  const idleHint = multiple ? "Drop photos here, or click to choose them" : "Drop a photo here, or click to choose one";
  const el = document.createElement("div");
  el.className = "upload";
  el.tabIndex = 0;
  el.setAttribute("role", "button");
  el.innerHTML = `
    <span class="upload__icon">${ICON_UPLOAD}</span>
    <span class="upload__title"></span>
    <span class="upload__hint ui secondary"></span>
    <span class="upload__limits ui muted">JPG, PNG or WebP · up to ${LIMITS.mb} MB · up to ${LIMITS.mp} MP${
      multiple ? ` · up to ${LIMITS.photos} photos` : ""}</span>
    <input type="file" accept="${ACCEPT}" ${multiple ? "multiple" : ""} hidden>`;
  el.querySelector(".upload__title").textContent = title;
  el.querySelector(".upload__hint").textContent = idleHint;
  el.setAttribute("aria-label", multiple
    ? `${title}. Drop photos or press Enter to choose them. JPG, PNG or WebP, up to ${LIMITS.mb} MB each, up to ${LIMITS.photos} photos.`
    : `${title}. Drop a photo or press Enter to choose one. JPG, PNG or WebP, up to ${LIMITS.mb} MB.`);
  const input = el.querySelector("input");
  let busy = false;      // working: spinner, ignores input
  let disabled = false;  // e.g. already 3 photos chosen: ignores input, no spinner

  function take(files) {
    if (busy || disabled || !files || files.length === 0) return;
    if (!multiple) {
      if (files.length > 1) {
        onError("Drop one photo of the good board, not several.");
        return;
      }
      const problem = checkFile(files[0]);
      if (problem) onError(problem);
      else onFile(files[0]);
      return;
    }
    const good = [];
    const problems = [];
    for (const f of files) {
      const problem = checkFile(f);
      if (problem) problems.push(problem);
      else good.push(f);
    }
    if (good.length) onFiles(good);
    if (problems.length) onError(problems.join("\n"));
  }

  el.addEventListener("click", () => { if (!busy && !disabled) input.click(); });
  el.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      if (!busy && !disabled) input.click();
    }
  });
  input.addEventListener("change", () => {
    take(input.files);
    input.value = ""; // choosing the same file again still fires "change"
  });

  // dragenter/dragleave also fire for child elements: count them so the
  // highlight doesn't flicker while the pointer moves over the text.
  let depth = 0;
  el.addEventListener("dragenter", (e) => {
    e.preventDefault();
    if (!busy && !disabled && ++depth === 1) el.classList.add("is-over");
  });
  el.addEventListener("dragover", (e) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = busy || disabled ? "none" : "copy";
  });
  el.addEventListener("dragleave", () => {
    if (--depth <= 0) { depth = 0; el.classList.remove("is-over"); }
  });
  el.addEventListener("drop", (e) => {
    e.preventDefault();
    depth = 0;
    el.classList.remove("is-over");
    take(e.dataTransfer.files);
  });

  function setBusy(text) {
    busy = Boolean(text);
    el.classList.toggle("is-busy", busy);
    el.setAttribute("aria-busy", String(busy));
    el.querySelector(".upload__icon").innerHTML = busy ? SPINNER : ICON_UPLOAD;
    refresh(text);
  }

  /** Stop taking files without a spinner; `text` says why ("3 of 3 photos chosen…"). */
  function setDisabled(text) {
    disabled = Boolean(text);
    el.classList.toggle("is-disabled", disabled);
    refresh(text);
  }

  function refresh(text) {
    el.setAttribute("aria-disabled", String(busy || disabled));
    el.tabIndex = busy || disabled ? -1 : 0;
    el.querySelector(".upload__hint").textContent = text || idleHint;
  }

  return { el, setBusy, setDisabled };
}

// A photo dropped next to the zone would make the browser navigate away to the
// file and lose any unsaved boxes: swallow drops everywhere else on the page.
window.addEventListener("dragover", (e) => e.preventDefault());
window.addEventListener("drop", (e) => e.preventDefault());
