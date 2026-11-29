// Thin fetch wrappers for the API (contract: ARCHITECTURE.md "API").
// Every error becomes an ApiError with the server's plain-English `detail`.

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

/**
 * Would sending the same request again help? Only when the server couldn't be reached,
 * didn't answer in time (status 0) or failed itself (5xx). A 4xx means the request
 * itself was refused (bad photo, deleted board): repeating it gives the same answer.
 */
export const canRetry = (err) => err instanceof ApiError && (err.status === 0 || err.status >= 500);

/** The board was deleted (its folder removed) while the app had it open. */
export const isGone = (err) => err instanceof ApiError && err.status === 404;

/**
 * How long to wait before giving up, in ms. A hung server would otherwise leave a
 * spinner running forever. Saving (calibration, ~6-16 s at 12 MP) and checking photos
 * get a generous limit; everything else is a quick read. Kept in an object so the
 * browser checks can shorten them through the dev hook.
 */
export const TIMEOUTS = { normal: 30_000, long: 180_000 };

async function request(method, url, body, timeout = TIMEOUTS.normal) {
  const ctrl = new AbortController();
  const opts = { method, headers: {}, signal: ctrl.signal };
  if (body instanceof FormData) {
    opts.body = body; // the browser sets the multipart boundary
  } else if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const timer = setTimeout(() => ctrl.abort(), timeout);
  let res;
  let text;
  try {
    res = await fetch(url, opts);
    text = await res.text();
  } catch {
    if (ctrl.signal.aborted) {
      throw new ApiError(0, `The app server didn't answer within ${Math.round(timeout / 1000)} s. `
        + "Check that it is still running, then try again.");
    }
    throw new ApiError(0, "Can't reach the app server. Check that it is still running, then try again.");
  } finally {
    clearTimeout(timer);
  }
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { /* non-JSON error page */ }
  if (!res.ok) {
    const detail = data && typeof data.detail === "string" ? data.detail : `Request failed (HTTP ${res.status}).`;
    throw new ApiError(res.status, detail);
  }
  return data;
}

export const listProfiles = () => request("GET", "/api/profiles");
export const getProfile = (id) => request("GET", `/api/profiles/${encodeURIComponent(id)}`);

export function createProfile(file, name) {
  const form = new FormData();
  form.append("reference", file, file.name);
  if (name) form.append("name", name);
  return request("POST", "/api/profiles", form, TIMEOUTS.long); // a 30 MB photo is decoded and resized
}

export const putParts = (id, parts) =>
  request("PUT", `/api/profiles/${encodeURIComponent(id)}/parts`, { parts }, TIMEOUTS.long);

/** 1-3 test photos, in this order; the response has one result per photo in the same order. */
export function inspect(id, files) {
  const form = new FormData();
  for (const file of files) form.append("photos", file, file.name);
  return request("POST", `/api/profiles/${encodeURIComponent(id)}/inspect`, form, TIMEOUTS.long);
}
