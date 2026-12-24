import { useState } from 'preact/hooks';
import { api } from '../api.js';
import { InteractionForm } from '../components/InteractionForm.jsx';
import { Empty, ErrorBanner, FollowUp, LastResponse, StatusBadge } from '../components/ui.jsx';
import { addDays, navigate, useAsync } from '../lib.js';

function FollowUpRow({ contact, onLog, onSnooze }) {
  return (
    <li class="row" onClick={() => navigate(`/contacts/${contact.id}`)}>
      <div class="row-main">
        <div class="row-title">
          <strong>{contact.name}</strong>
          {contact.company && <span class="muted"> · {contact.company}</span>}
          <StatusBadge status={contact.status} />
        </div>
        <LastResponse contact={contact} />
      </div>
      <FollowUp date={contact.next_follow_up} />
      <div class="row-actions" onClick={(e) => e.stopPropagation()}>
        <button class="btn small" title="Push the follow-up 3 days from today" onClick={() => onSnooze(contact)}>
          Snooze 3d
        </button>
        <button class="btn small primary" onClick={() => onLog(contact)}>
          Log
        </button>
      </div>
    </li>
  );
}

function Section({ title, tone, bucket, empty, ...rowProps }) {
  return (
    <section class="card">
      <h2 class="section-title">
        <span class={`dot tone-${tone}`} />
        {title}
        <span class="count">{bucket.total}</span>
      </h2>
      {bucket.items.length ? (
        <ul class="rows">
          {bucket.items.map((c) => (
            <FollowUpRow key={c.id} contact={c} {...rowProps} />
          ))}
        </ul>
      ) : (
        <Empty>{empty}</Empty>
      )}
    </section>
  );
}

export function Dashboard({ onNewContact }) {
  const { data, error, loading, reload } = useAsync(api.dashboard, []);
  const [logging, setLogging] = useState(null);
  const [actionError, setActionError] = useState(null);

  async function snooze(contact) {
    setActionError(null);
    try {
      await api.updateContact(contact.id, { next_follow_up: addDays(3) });
      reload();
    } catch (err) {
      setActionError(err.message);
    }
  }

  if (!data) return error ? <ErrorBanner message={error} /> : <Empty>Loading…</Empty>;

  const { by_status: byStatus, overdue, due_today: dueToday, upcoming } = data;
  const active = data.total_contacts - (byStatus.won || 0) - (byStatus.lost || 0);
  const stats = [
    ['Overdue', overdue.total, 'overdue'],
    ['Due today', dueToday.total, 'today'],
    ['Next 7 days', upcoming.total, 'soon'],
    ['Active contacts', active, 'none'],
    ['Won', byStatus.won || 0, 'won'],
  ];
  const rowProps = { onLog: setLogging, onSnooze: snooze };

  return (
    <div class={loading ? 'page refreshing' : 'page'}>
      <ErrorBanner message={error || actionError} />
      <div class="stats">
        {stats.map(([label, value, tone]) => (
          <div key={label} class={`stat tone-${tone}`}>
            <div class="stat-value">{value}</div>
            <div class="stat-label">{label}</div>
          </div>
        ))}
      </div>

      {data.total_contacts === 0 ? (
        <section class="card">
          <Empty>
            {onNewContact ? (
              <>
                <p>No contacts yet. Add the first person you've reached out to.</p>
                <button class="btn primary" onClick={onNewContact}>
                  + New contact
                </button>
              </>
            ) : (
              <p>No contacts yet. An admin needs to add them first.</p>
            )}
          </Empty>
        </section>
      ) : (
        <>
          {overdue.total > 0 && (
            <Section title="Overdue" tone="overdue" bucket={overdue} {...rowProps} />
          )}
          <Section
            title="Due today"
            tone="today"
            bucket={dueToday}
            empty="Nothing due today."
            {...rowProps}
          />
          <Section
            title="Next 7 days"
            tone="soon"
            bucket={upcoming}
            empty="No follow-ups scheduled for the coming week."
            {...rowProps}
          />
        </>
      )}

      {logging && (
        <InteractionForm
          contact={logging}
          onClose={() => setLogging(null)}
          onSaved={() => {
            setLogging(null);
            reload();
          }}
        />
      )}
    </div>
  );
}
