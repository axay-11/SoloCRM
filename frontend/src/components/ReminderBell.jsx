import { useEffect } from 'preact/hooks';
import { api } from '../api.js';
import { addDays, useAsync } from '../lib.js';

const REFRESH_MS = 5 * 60_000;

/** Top-bar reminders: follow-ups that are overdue, due today, or due tomorrow. */
export function ReminderBell() {
  const { data, error, reload } = useAsync(api.dashboard, []);

  useEffect(() => {
    const timer = setInterval(reload, REFRESH_MS);
    window.addEventListener('focus', reload);
    window.addEventListener('solocrm:changed', reload);
    return () => {
      clearInterval(timer);
      window.removeEventListener('focus', reload);
      window.removeEventListener('solocrm:changed', reload);
    };
  }, [reload]);

  const tomorrow = addDays(1);
  const dueTomorrow = data?.upcoming.items.filter((c) => c.next_follow_up === tomorrow) ?? [];
  const groups = data
    ? [
        ['Due tomorrow', 'soon', dueTomorrow, dueTomorrow.length],
        ['Due today', 'today', data.due_today.items, data.due_today.total],
        ['Overdue', 'overdue', data.overdue.items, data.overdue.total],
      ].filter(([, , , total]) => total > 0)
    : [];
  const count = groups.reduce((sum, [, , , total]) => sum + total, 0);
  const label = count ? `${count} follow-up reminder${count === 1 ? '' : 's'}` : 'No reminders';
  const close = (e) => e.currentTarget.closest('details').removeAttribute('open');

  return (
    <details class="user-menu reminders">
      <summary class="btn ghost" title={label} aria-label={label}>
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0" />
        </svg>
        {count > 0 && <span class="bell-count">{count > 99 ? '99+' : count}</span>}
      </summary>
      <div class="menu card">
        {groups.map(([title, tone, items, total]) => (
          <section key={title}>
            <div class="menu-head small-text">
              <span class={`followup tone-${tone}`}>{title}</span> <span class="muted">{total}</span>
            </div>
            {items.slice(0, 5).map((c) => (
              <a key={c.id} class="menu-item" href={`#/contacts/${c.id}`} onClick={close}>
                {c.name}
                {c.company && <span class="muted"> · {c.company}</span>}
              </a>
            ))}
            {total > 5 && (
              <a class="menu-item muted" href="#/" onClick={close}>
                See all {total}
              </a>
            )}
          </section>
        ))}
        {count === 0 && (
          <div class="menu-head muted">
            {error || (data ? 'Nothing due today or tomorrow.' : 'Loading…')}
          </div>
        )}
      </div>
    </details>
  );
}
