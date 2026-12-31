const BASE = import.meta.env.VITE_API_BASE || '/api';

function message(detail) {
  if (!detail) return 'Something went wrong';
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map((d) => `${(d.loc || []).filter((x) => x !== 'body').join('.')}: ${d.msg}`).join('; ');
  }
  return 'Something went wrong';
}

export class ApiError extends Error {
  constructor(status, detail) {
    super(message(detail));
    this.status = status;
    this.detail = detail;
  }
}

// Endpoints whose 401 means "wrong credentials" or "no session", never "expired access token"
const NO_REFRESH = ['/auth/login', '/auth/register', '/auth/refresh', '/auth/google'];
let refreshing = null;

/** Asks the server for a new access cookie. Concurrent callers share one request. */
function refreshSession() {
  if (!refreshing) {
    refreshing = fetch(`${BASE}/auth/refresh`, { method: 'POST', credentials: 'include' })
      .then((r) => r.ok)
      .catch(() => false)
      .finally(() => { refreshing = null; });
  }
  return refreshing;
}

export async function api(path, { method = 'GET', body, params, form } = {}) {
  let url = BASE + path;
  if (params) {
    const q = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') q.set(k, v);
    });
    const s = q.toString();
    if (s) url += `?${s}`;
  }
  const opts = { method, credentials: 'include', headers: {} };
  if (form) {
    opts.body = form;
  } else if (body !== undefined) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  let res = await fetch(url, opts);
  // Expired access token: refresh once and retry the request once
  if (res.status === 401 && !NO_REFRESH.includes(path) && (await refreshSession())) {
    res = await fetch(url, opts);
  }
  if (res.status === 204) return null;
  let data = null;
  try {
    data = await res.json();
  } catch {
    /* empty body */
  }
  if (!res.ok) throw new ApiError(res.status, data && data.detail);
  return data;
}

export async function uploadImage(file, category) {
  const form = new FormData();
  form.append('file', file);
  const { url } = await api('/uploads', { method: 'POST', params: { category }, form });
  return url;
}

// Event times are stored as naive local date-times, so they are displayed as entered
export const fmtDate = (s) => (s ? new Date(s).toLocaleString() : '');
export const fmtDay = (s) => (s ? new Date(s).toLocaleDateString() : '');
