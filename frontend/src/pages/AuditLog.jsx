import { useEffect, useState } from 'preact/hooks';
import { api } from '../api.js';
import { Empty, ErrorBanner, Options } from '../components/ui.jsx';
import {
  AUDIT_ACTIONS, AUDIT_CATEGORIES, fieldLabel, formatAuditValue, formatDateTime, todayISO, useAsync,
} from '../lib.js';

const PAGE_SIZE = 50;

function What({ entry }) {
  const [label, showEntity] = AUDIT_ACTIONS[entry.action] || [entry.action, true];
  const name = showEntity && entry.entity_label;
  // A deleted contact has no page to link to.
  const linked = entry.contact_id && entry.action !== 'contact.deleted';
  return (
    <span class={entry.action === 'auth.login_failed' ? 'audit-failed' : undefined}>
      {label}{' '}
      {name && (linked ? <a href={`#/contacts/${entry.contact_id}`}>{name}</a> : <strong>{name}</strong>)}
    </span>
  );
}

function Details({ entry }) {
  if (!entry.changes.length && !entry.note) return <span class="muted">—</span>;
  return (
    <ul class="changes">
      {entry.changes.map(({ field, old, new: value }) => (
        <li key={field}>
          <span class="muted">{fieldLabel(field)}: </span>
          {old !== null && old !== undefined && (
            <>
              <span class="old">{formatAuditValue(field, old)}</span> →{' '}
            </>
          )}
          {formatAuditValue(field, value)}
        </li>
      ))}
      {entry.note && <li class="muted">{entry.note}</li>}
    </ul>
  );
}

/** Admin-only: who did what, and when. Newest first. */
export function AuditLog() {
  const [actorId, setActorId] = useState('');
  const [category, setCategory] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [limit, setLimit] = useState(PAGE_SIZE);
  const users = useAsync(api.listUsers, []);

  useEffect(() => setLimit(PAGE_SIZE), [actorId, category, dateFrom, dateTo]);

  const { data, error, loading, reload } = useAsync(
    () =>
      api.listAuditLogs({
        actor_id: actorId, category, date_from: dateFrom, date_to: dateTo, limit,
      }),
    [actorId, category, dateFrom, dateTo, limit],
  );

  return (
    <div class="page">
      <header class="detail-head">
        <div>
          <h1>Audit log</h1>
          <p class="muted">Who did what, and when. Entries cannot be edited or deleted.</p>
        </div>
        <button class="btn" onClick={reload}>
          Refresh
        </button>
      </header>

      <div class="toolbar">
        <select value={actorId} onChange={(e) => setActorId(e.target.value)} aria-label="User">
          <option value="">All users</option>
          {(users.data || []).map((u) => (
            <option key={u.id} value={u.id}>
              {u.name} ({u.username})
            </option>
          ))}
        </select>
        <select value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Activity">
          <option value="">All activity</option>
          <Options map={AUDIT_CATEGORIES} />
        </select>
        <label class="date-filter">
          <span class="muted">From</span>
          <input type="date" value={dateFrom} max={dateTo || todayISO()} onChange={(e) => setDateFrom(e.target.value)} />
        </label>
        <label class="date-filter">
          <span class="muted">To</span>
          <input type="date" value={dateTo} min={dateFrom} max={todayISO()} onChange={(e) => setDateTo(e.target.value)} />
        </label>
      </div>

      <ErrorBanner message={error || users.error} />
      {!data && !error && <Empty>Loading…</Empty>}

      {data && (
        <section class={`card${loading ? ' refreshing' : ''}`}>
          {data.items.length === 0 ? (
            <Empty>No activity matches these filters.</Empty>
          ) : (
            <div class="table-wrap">
              <table class="plain audit">
                <thead>
                  <tr>
                    <th>When</th>
                    <th>Who</th>
                    <th>What</th>
                    <th>Details</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((entry) => (
                    <tr key={entry.id}>
                      <td class="nowrap">{formatDateTime(entry.created_at)}</td>
                      <td class="nowrap">
                        {entry.actor ? (
                          <>
                            {entry.actor.name}
                            <div class="muted small-text">{entry.actor.username}</div>
                          </>
                        ) : (
                          <span class="muted">—</span>
                        )}
                      </td>
                      <td>
                        <What entry={entry} />
                      </td>
                      <td>
                        <Details entry={entry} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {data.items.length > 0 && (
            <footer class="table-foot">
              <span class="muted">
                Showing {data.items.length} of {data.total}
              </span>
              {data.total > data.items.length && (
                <button class="btn small" onClick={() => setLimit(limit + PAGE_SIZE)}>
                  Load more
                </button>
              )}
            </footer>
          )}
        </section>
      )}
    </div>
  );
}
