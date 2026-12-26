import { todayISO } from './lib.js';

// Relative to the page, so it follows the app when it is served under a sub-path.
const BASE = 'api/v1';

function errorMessage(data, status) {
  const detail = data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map((d) => `${d.loc?.slice(1).join('.') || 'input'}: ${d.msg}`).join('; ');
  }
  return `Request failed (${status})`;
}

let onUnauthorized = () => {};
/** Called when the server says the session is missing or expired. */
export const setUnauthorizedHandler = (handler) => {
  onUnauthorized = handler;
};

async function request(path, { method = 'GET', body, params } = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params || {})) {
    if (value !== undefined && value !== null && value !== '') query.set(key, value);
  }
  const url = `${BASE}${path}${query.size ? `?${query}` : ''}`;

  let res;
  try {
    res = await fetch(url, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error('Cannot reach the SoloCRM server. Is the backend running?');
  }
  // Lets the reminder bell refresh after anything is saved.
  if (res.ok && method !== 'GET') window.dispatchEvent(new Event('solocrm:changed'));
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  // A 401 anywhere except the login form itself means we are no longer logged in.
  if (res.status === 401 && path !== '/auth/login') onUnauthorized();
  if (res.status === 429) throw new Error('Too many attempts. Please wait a minute and try again.');
  if (!res.ok) throw new Error(errorMessage(data, res.status));
  return data;
}

export const api = {
  login: (body) => request('/auth/login', { method: 'POST', body }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  me: () => request('/auth/me'),
  changePassword: (body) => request('/auth/password', { method: 'POST', body }),

  listAuditLogs: (params) =>
    request('/audit-logs', { params: { ...params, tz_offset: new Date().getTimezoneOffset() } }),

  listUsers: () => request('/users'),
  createUser: (body) => request('/users', { method: 'POST', body }),
  updateUser: (id, body) => request(`/users/${id}`, { method: 'PATCH', body }),

  dashboard: () => request('/dashboard', { params: { today: todayISO() } }),

  listContacts: (params) => request('/contacts', { params: { ...params, today: todayISO() } }),
  getContact: (id) => request(`/contacts/${id}`),
  createContact: (body) => request('/contacts', { method: 'POST', body }),
  updateContact: (id, body) => request(`/contacts/${id}`, { method: 'PATCH', body }),
  deleteContact: (id) => request(`/contacts/${id}`, { method: 'DELETE' }),

  listInteractions: (contactId) => request(`/contacts/${contactId}/interactions`),
  createInteraction: (contactId, body) =>
    request(`/contacts/${contactId}/interactions`, { method: 'POST', body }),
  updateInteraction: (id, body) => request(`/interactions/${id}`, { method: 'PATCH', body }),
  deleteInteraction: (id) => request(`/interactions/${id}`, { method: 'DELETE' }),
};
