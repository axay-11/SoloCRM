import { createContext } from 'preact';
import { useCallback, useContext, useEffect, useRef, useState } from 'preact/hooks';

export const ROLES = {
  user: 'User',
  admin: 'Admin',
};

// [label, show the affected record after it?]
export const AUDIT_ACTIONS = {
  'auth.login': ['Logged in', false],
  'auth.login_failed': ['Failed login as', true],
  'auth.logout': ['Logged out', false],
  'auth.password_changed': ['Changed their own password', false],
  'user.created': ['Created user', true],
  'user.updated': ['Updated user', true],
  'contact.created': ['Created contact', true],
  'contact.updated': ['Updated contact', true],
  'contact.deleted': ['Deleted contact', true],
  'interaction.created': ['Logged an interaction with', true],
  'interaction.updated': ['Edited an interaction with', true],
  'interaction.deleted': ['Deleted an interaction with', true],
};

export const AUDIT_CATEGORIES = {
  contact: 'Contacts',
  interaction: 'Interactions',
  user: 'Users',
  auth: 'Logins',
};

const FIELD_LABELS = {
  name: 'Name',
  company: 'Company',
  designation: 'Role / designation',
  email: 'Email',
  phone: 'Phone',
  linkedin_url: 'Profile URL',
  source: 'Source',
  status: 'Status',
  notes: 'Notes',
  next_follow_up: 'Next follow-up',
  contacted_on: 'Date',
  channel: 'Channel',
  message: 'Message',
  response_type: 'Response',
  response: 'What they said',
  role: 'Role',
  is_active: 'Account',
};
export const fieldLabel = (field) => FIELD_LABELS[field] || field;

/** The logged-in user, provided by <App>. */
export const AuthContext = createContext(null);

export function useAuth() {
  const user = useContext(AuthContext);
  return { user, isAdmin: user?.role === 'admin' };
}

export const STATUSES = {
  new: 'New',
  contacted: 'Contacted',
  replied: 'Replied',
  in_talks: 'In talks',
  proposal_sent: 'Proposal sent',
  won: 'Won',
  lost: 'Lost',
  on_hold: 'On hold',
};

export const CHANNELS = {
  email: 'Email',
  linkedin: 'LinkedIn',
  call: 'Call',
  whatsapp: 'WhatsApp',
  meeting: 'Meeting',
  upwork: 'Upwork',
  other: 'Other',
};

export const RESPONSES = {
  awaiting: 'No reply yet',
  positive: 'Positive',
  neutral: 'Neutral',
  negative: 'Negative',
};

export const SOURCES = ['LinkedIn', 'Upwork', 'Referral', 'Cold email', 'Website', 'Event'];

// --- Dates: follow-ups are calendar dates ('YYYY-MM-DD') in the user's local time. ---

const pad = (n) => String(n).padStart(2, '0');
export const toISO = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const todayISO = () => toISO(new Date());

export function parseISO(iso) {
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(y, m - 1, d);
}

export function addDays(days, fromISO = todayISO()) {
  const d = parseISO(fromISO);
  d.setDate(d.getDate() + days);
  return toISO(d);
}

export const daysFromToday = (iso) =>
  Math.round((parseISO(iso) - parseISO(todayISO())) / 86_400_000);

export function formatDate(iso) {
  if (!iso) return '—';
  const d = parseISO(iso);
  const sameYear = d.getFullYear() === new Date().getFullYear();
  return d.toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: sameYear ? undefined : 'numeric',
  });
}

export function formatDateTime(iso) {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}

/** Makes a raw value from the audit log readable (labels for codes, short dates, ...). */
export function formatAuditValue(field, value) {
  if (value === null || value === undefined || value === '') return '—';
  if (field === 'is_active') return value ? 'Active' : 'Deactivated';
  const labels = { status: STATUSES, response_type: RESPONSES, channel: CHANNELS, role: ROLES }[field];
  if (labels) return labels[value] || value;
  const text = String(value);
  if (/^\d{4}-\d{2}-\d{2}$/.test(text)) return formatDate(text);
  return text.length > 80 ? `${text.slice(0, 80)}…` : text;
}

/** Describes a follow-up date relative to today, with a tone for styling. */
export function followUpInfo(iso) {
  if (!iso) return { label: 'Not scheduled', tone: 'none' };
  const days = daysFromToday(iso);
  if (days < 0) return { label: `${-days}d overdue`, tone: 'overdue' };
  if (days === 0) return { label: 'Today', tone: 'today' };
  if (days === 1) return { label: 'Tomorrow', tone: 'soon' };
  if (days <= 7) return { label: `In ${days} days`, tone: 'soon' };
  return { label: formatDate(iso), tone: 'later' };
}

// --- Hooks ---

/** Runs an async loader on mount and whenever deps change. Stale results are dropped. */
export function useAsync(loader, deps) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const run = useRef(0);

  const reload = useCallback(async () => {
    const current = ++run.current;
    setState((s) => ({ ...s, loading: true }));
    try {
      const data = await loader();
      if (current === run.current) setState({ data, error: null, loading: false });
    } catch (error) {
      if (current === run.current) setState((s) => ({ ...s, error: error.message, loading: false }));
    }
  }, deps);

  useEffect(() => {
    reload();
  }, [reload]);

  return { ...state, reload };
}

export function useDebounced(value, delay = 250) {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);
  return debounced;
}

export const navigate = (path) => {
  window.location.hash = path;
};

// --- Theme ---

/** Current theme ('light' | 'dark') and a toggle that remembers the choice on this device. */
export function useTheme() {
  const root = document.documentElement;
  const [theme, setTheme] = useState(root.dataset.theme === 'dark' ? 'dark' : 'light');
  const toggle = () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next;
    try {
      localStorage.setItem('solocrm-theme', next);
    } catch {
      // Private browsing: the choice just won't be remembered.
    }
    setTheme(next);
  };
  return { theme, toggle };
}
