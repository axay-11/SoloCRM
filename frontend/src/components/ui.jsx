import { useEffect } from 'preact/hooks';
import { RESPONSES, ROLES, STATUSES, followUpInfo, formatDate, useTheme } from '../lib.js';

export function Modal({ title, onClose, children }) {
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose();
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  return (
    <div class="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div class="modal" role="dialog" aria-modal="true" aria-label={title}>
        <header class="modal-head">
          <h2>{title}</h2>
          <button type="button" class="btn ghost icon" onClick={onClose} aria-label="Close">
            ✕
          </button>
        </header>
        {children}
      </div>
    </div>
  );
}

export function Field({ label, wide, children }) {
  return (
    <label class={`field${wide ? ' wide' : ''}`}>
      <span>{label}</span>
      {children}
    </label>
  );
}

export function Options({ map }) {
  return Object.entries(map).map(([value, label]) => (
    <option key={value} value={value}>
      {label}
    </option>
  ));
}

export const StatusBadge = ({ status }) => (
  <span class={`badge status-${status}`}>{STATUSES[status] || status}</span>
);

export const ResponseBadge = ({ type }) => (
  <span class={`badge response-${type}`}>{RESPONSES[type] || type}</span>
);

export function ThemeToggle() {
  const { theme, toggle } = useTheme();
  const label = `Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`;
  return (
    <button type="button" class="btn ghost theme-toggle" onClick={toggle} title={label} aria-label={label}>
      {theme === 'dark' ? '☀' : '☾'}
    </button>
  );
}

export const RoleBadge = ({ role }) => (
  <span class={`badge role-${role}`}>{ROLES[role] || role}</span>
);

export function FollowUp({ date }) {
  const { label, tone } = followUpInfo(date);
  return (
    <span class={`followup tone-${tone}`} title={date ? formatDate(date) : undefined}>
      {label}
    </span>
  );
}

/** One-line summary of the most recent response, for lists. */
export function LastResponse({ contact }) {
  if (!contact.last_response_type) return <span class="muted">Not contacted yet</span>;
  return (
    <span class="last-response">
      <ResponseBadge type={contact.last_response_type} />
      {contact.last_response && <span class="snippet">{contact.last_response}</span>}
    </span>
  );
}

export const ErrorBanner = ({ message }) =>
  message ? (
    <div class="error" role="alert">
      {message}
    </div>
  ) : null;

export const Empty = ({ children }) => <div class="empty">{children}</div>;
