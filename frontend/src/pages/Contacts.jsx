import { useEffect, useState } from 'preact/hooks';
import { api } from '../api.js';
import { Empty, ErrorBanner, FollowUp, LastResponse, Options, StatusBadge } from '../components/ui.jsx';
import { STATUSES, formatDate, navigate, useAsync, useDebounced } from '../lib.js';

const PAGE_SIZE = 50;

const FOLLOW_UP_FILTERS = {
  overdue: 'Overdue',
  today: 'Due today',
  upcoming: 'Next 7 days',
  scheduled: 'Any scheduled',
  none: 'Not scheduled',
};

const SORTS = {
  follow_up: 'Next follow-up',
  recent: 'Recently updated',
  name: 'Name',
};

export function Contacts({ onNewContact }) {
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [followUp, setFollowUp] = useState('');
  const [sort, setSort] = useState('follow_up');
  const [limit, setLimit] = useState(PAGE_SIZE);
  const query = useDebounced(search.trim());

  useEffect(() => setLimit(PAGE_SIZE), [query, status, followUp, sort]);

  const { data, error, loading } = useAsync(
    () => api.listContacts({ search: query, status, follow_up: followUp, sort, limit }),
    [query, status, followUp, sort, limit],
  );

  const filtered = query || status || followUp;

  return (
    <div class="page">
      <div class="toolbar">
        <input
          type="search"
          class="search"
          placeholder="Search name, company, email…"
          value={search}
          onInput={(e) => setSearch(e.target.value)}
        />
        <select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Status">
          <option value="">All statuses</option>
          <Options map={STATUSES} />
        </select>
        <select value={followUp} onChange={(e) => setFollowUp(e.target.value)} aria-label="Follow-up">
          <option value="">Any follow-up</option>
          <Options map={FOLLOW_UP_FILTERS} />
        </select>
        <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Sort by">
          {Object.entries(SORTS).map(([value, label]) => (
            <option key={value} value={value}>
              Sort: {label}
            </option>
          ))}
        </select>
      </div>

      <ErrorBanner message={error} />

      {data && (
        <section class={`card${loading ? ' refreshing' : ''}`}>
          {data.items.length === 0 ? (
            <Empty>
              {filtered ? (
                <p>No contacts match these filters.</p>
              ) : (
                <>
                  <p>No contacts yet.</p>
                  {onNewContact && (
                    <button class="btn primary" onClick={onNewContact}>
                      + New contact
                    </button>
                  )}
                </>
              )}
            </Empty>
          ) : (
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Contact</th>
                    <th>Status</th>
                    <th>Last contacted</th>
                    <th>Last response</th>
                    <th>Next follow-up</th>
                    <th>Added by</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((c) => (
                    <tr key={c.id} onClick={() => navigate(`/contacts/${c.id}`)}>
                      <td>
                        <a href={`#/contacts/${c.id}`} class="name-link">
                          {c.name}
                        </a>
                        <div class="muted small-text">
                          {[c.designation, c.company].filter(Boolean).join(' · ') || '—'}
                        </div>
                      </td>
                      <td>
                        <StatusBadge status={c.status} />
                      </td>
                      <td class="nowrap">{formatDate(c.last_contacted_on)}</td>
                      <td class="response-cell">
                        <LastResponse contact={c} />
                      </td>
                      <td class="nowrap">
                        <FollowUp date={c.next_follow_up} />
                      </td>
                      <td class="nowrap muted">{c.created_by?.name || '—'}</td>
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
      {!data && !error && <Empty>Loading…</Empty>}
    </div>
  );
}
