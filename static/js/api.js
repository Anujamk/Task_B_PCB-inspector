// Thin fetch wrappers for the API (contract: ARCHITECTURE.md "API").
// Every error becomes an ApiError with the server's plain-English `detail`.

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

async function request(method, url, body) {
  const opts = { method, headers: {} };
  if (body instanceof FormData) {
    opts.body = body; // the browser sets the multipart boundary
  } else if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(url, opts);
  } catch {
    throw new ApiError(0, "Can't reach the app server. Check that it is still running, then try again.");
  }
  const text = await res.text();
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
  return request("POST", "/api/profiles", form);
}

export const putParts = (id, parts) => request("PUT", `/api/profiles/${encodeURIComponent(id)}/parts`, { parts });

/** 1-3 test photos, in this order; the response has one result per photo in the same order. */
export function inspect(id, files) {
  const form = new FormData();
  for (const file of files) form.append("photos", file, file.name);
  return request("POST", `/api/profiles/${encodeURIComponent(id)}/inspect`, form);
}
