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
 * Build an upload zone for a single photo.
 * onFile(file) is called with a file that passed the quick checks; onError(message)
 * for one that did not. Returns { el, setBusy(text | null) }.
 */
export function createUploadZone({ title, onFile, onError }) {
  const el = document.createElement("div");
  el.className = "upload";
  el.tabIndex = 0;
  el.setAttribute("role", "button");
  el.innerHTML = `
    <span class="upload__icon">${ICON_UPLOAD}</span>
    <span class="upload__title"></span>
    <span class="upload__hint ui secondary">Drop a photo here, or click to choose one</span>
    <span class="upload__limits ui muted">JPG, PNG or WebP · up to ${LIMITS.mb} MB · up to ${LIMITS.mp} MP</span>
    <input type="file" accept="${ACCEPT}" hidden>`;
  el.querySelector(".upload__title").textContent = title;
  el.setAttribute("aria-label", `${title}. Drop a photo or press Enter to choose one. JPG, PNG or WebP, up to ${LIMITS.mb} MB.`);
  const input = el.querySelector("input");
  let busy = false;

  function take(files) {
    if (busy || !files || files.length === 0) return;
    if (files.length > 1) {
      onError("Drop one photo of the good board, not several.");
      return;
    }
    const problem = checkFile(files[0]);
    if (problem) onError(problem);
    else onFile(files[0]);
  }

  el.addEventListener("click", () => { if (!busy) input.click(); });
  el.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      if (!busy) input.click();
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
    if (!busy && ++depth === 1) el.classList.add("is-over");
  });
  el.addEventListener("dragover", (e) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = busy ? "none" : "copy";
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
    el.setAttribute("aria-disabled", String(busy));
    el.querySelector(".upload__icon").innerHTML = busy ? SPINNER : ICON_UPLOAD;
    el.querySelector(".upload__hint").textContent = busy ? text : "Drop a photo here, or click to choose one";
  }

  return { el, setBusy };
}

// A photo dropped next to the zone would make the browser navigate away to the
// file and lose any unsaved boxes: swallow drops everywhere else on the page.
window.addEventListener("dragover", (e) => e.preventDefault());
window.addEventListener("drop", (e) => e.preventDefault());
