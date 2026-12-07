const BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');
const KEY = 'jci-admin-tokens';

let memory = null;
const read = () => {
  try { return JSON.parse(localStorage.getItem(KEY)) || memory; } catch { return memory; }
};
const write = (value) => {
  memory = value;
  try {
    if (value) localStorage.setItem(KEY, JSON.stringify(value));
    else localStorage.removeItem(KEY);
  } catch { /* storage blocked: stay signed in until the tab closes */ }
};

export const hasSession = () => Boolean(read());
export const logout = () => write(null);

let onExpired = () => {};
export const setOnExpired = (fn) => { onExpired = fn; };

export class ApiError extends Error {
  constructor(status, data) {
    const fields = {};
    let message = data?.detail;
    if (data && typeof data === 'object') {
      Object.entries(data).forEach(([k, v]) => {
        if (k !== 'detail') fields[k] = Array.isArray(v) ? v.join(' ') : String(v);
      });
    }
    if (!message) message = fields.non_field_errors || (Object.keys(fields).length ? 'Please check the highlighted fields.' : `Something went wrong (${status}).`);
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

async function send(path, { method = 'GET', body, token } = {}) {
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  const isForm = body instanceof FormData;
  if (body && !isForm) headers['Content-Type'] = 'application/json';
  try {
    return await fetch(BASE + path, { method, headers, body: body && !isForm ? JSON.stringify(body) : body });
  } catch {
    throw new ApiError(0, { detail: `Cannot reach the server at ${BASE}. Is the backend running?` });
  }
}

let refreshing = null;
function refreshAccess() {
  refreshing ||= (async () => {
    const tokens = read();
    if (!tokens?.refresh) return false;
    const res = await send('/api/auth/refresh/', { method: 'POST', body: { refresh: tokens.refresh } });
    if (!res.ok) return false;
    write({ ...tokens, access: (await res.json()).access });
    return true;
  })().finally(() => { refreshing = null; });
  return refreshing;
}

async function authorised(path, options) {
  let res = await send(path, { ...options, token: read()?.access });
  if (res.status === 401) {
    if (await refreshAccess()) res = await send(path, { ...options, token: read()?.access });
    if (res.status === 401) {
      logout();
      onExpired();
    }
  }
  return res;
}

async function parse(res) {
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, data);
  return data;
}

export async function login(email, password) {
  const res = await send('/api/auth/login/', { method: 'POST', body: { email, password } });
  if (res.status === 401) throw new ApiError(401, { detail: 'Wrong email or password, or the account is not active.' });
  write(await parse(res));
}

export const setPassword = async (body) => parse(await send('/api/auth/set-password/', { method: 'POST', body }));

export const api = {
  get: async (path) => parse(await authorised(path)),
  post: async (path, body) => parse(await authorised(path, { method: 'POST', body })),
  patch: async (path, body) => parse(await authorised(path, { method: 'PATCH', body })),
  delete: async (path) => parse(await authorised(path, { method: 'DELETE' })),
  async download(path, filename) {
    const res = await authorised(path);
    if (!res.ok) await parse(res);
    const url = URL.createObjectURL(await res.blob());
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  },
};

export const query = (params) => {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => { if (v !== '' && v != null) q.set(k, v); });
  const text = q.toString();
  return text ? `?${text}` : '';
};
