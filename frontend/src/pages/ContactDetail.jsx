import { useState } from 'preact/hooks';
import { api } from '../api.js';
import { ContactForm } from '../components/ContactForm.jsx';
import { InteractionForm } from '../components/InteractionForm.jsx';
import { Empty, ErrorBanner, FollowUp, Options, ResponseBadge } from '../components/ui.jsx';
import { CHANNELS, STATUSES, formatDate, navigate, useAsync, useAuth } from '../lib.js';

const asUrl = (value) => (/^https?:\/\//i.test(value) ? value : `https://${value}`);

function Detail({ label, children }) {
  return (
    <div class="detail">
      <dt>{label}</dt>
      <dd>{children || <span class="muted">—</span>}</dd>
    </div>
  );
}

function Interaction({ item, onEdit, onDelete }) {
  const author = item.created_by?.name;
  return (
    <li class="timeline-item">
      <header>
        <strong>{formatDate(item.contacted_on)}</strong>
        <span class="badge">{CHANNELS[item.channel] || item.channel}</span>
        <ResponseBadge type={item.response_type} />
        {author && <span class="muted small-text">logged by {author}</span>}
        <span class="spacer" />
        <button class="btn small ghost" onClick={() => onEdit(item)}>
          {item.response_type === 'awaiting' ? 'Record reply' : 'Edit'}
        </button>
        {onDelete && (
          <button class="btn small ghost danger" onClick={() => onDelete(item)}>
            Delete
          </button>
        )}
      </header>
      {item.message && (
        <p>
          <span class="who">{author || 'You'}</span>
          {item.message}
        </p>
      )}
      {item.response && (
        <p class="reply">
          <span class="who">Them</span>
          {item.response}
        </p>
      )}
    </li>
  );
}

export function ContactDetail({ id }) {
  const { isAdmin } = useAuth();
  const { data, error, reload } = useAsync(
    () => Promise.all([api.getContact(id), api.listInteractions(id)]),
    [id],
  );
  const [editing, setEditing] = useState(false);
  const [interactionForm, setInteractionForm] = useState(null); // { interaction? }
  const [actionError, setActionError] = useState(null);

  async function act(action) {
    setActionError(null);
    try {
      await action();
      reload();
    } catch (err) {
      setActionError(err.message);
    }
  }

  if (!data) {
    return (
      <div class="page">
        <a href="#/contacts" class="back">← Contacts</a>
        {error ? <ErrorBanner message={error} /> : <Empty>Loading…</Empty>}
      </div>
    );
  }

  const [contact, interactions] = data;
  const patch = (body) => act(() => api.updateContact(contact.id, body));

  function removeContact() {
    if (!confirm(`Delete ${contact.name} and their ${interactions.length} interaction(s)?`)) return;
    act(async () => {
      await api.deleteContact(contact.id);
      navigate('/contacts');
    });
  }

  function removeInteraction(item) {
    if (confirm(`Delete the interaction from ${formatDate(item.contacted_on)}?`)) {
      act(() => api.deleteInteraction(item.id));
    }
  }

  return (
    <div class="page">
      <a href="#/contacts" class="back">← Contacts</a>
      <ErrorBanner message={error || actionError} />

      <header class="detail-head">
        <div>
          <h1>{contact.name}</h1>
          <p class="muted">
            {[contact.designation, contact.company].filter(Boolean).join(' · ') || 'No company'}
          </p>
        </div>
        <div class="head-actions">
          <button class="btn" onClick={() => setEditing(true)}>
            Edit
          </button>
          {isAdmin && (
            <button class="btn danger" onClick={removeContact}>
              Delete
            </button>
          )}
        </div>
      </header>

      <div class="detail-grid">
        <aside class="card pad">
          <div class="inline-fields">
            <label class="field">
              <span>Status</span>
              <select value={contact.status} onChange={(e) => patch({ status: e.target.value })}>
                <Options map={STATUSES} />
              </select>
            </label>
            <label class="field">
              <span>
                Next follow-up · <FollowUp date={contact.next_follow_up} />
              </span>
              <input
                type="date"
                value={contact.next_follow_up || ''}
                onChange={(e) => patch({ next_follow_up: e.target.value || null })}
              />
            </label>
          </div>
          <dl class="details">
            <Detail label="Email">
              {contact.email && <a href={`mailto:${contact.email}`}>{contact.email}</a>}
            </Detail>
            <Detail label="Phone">
              {contact.phone && <a href={`tel:${contact.phone}`}>{contact.phone}</a>}
            </Detail>
            <Detail label="Profile">
              {contact.linkedin_url && (
                <a href={asUrl(contact.linkedin_url)} target="_blank" rel="noreferrer noopener">
                  {contact.linkedin_url.replace(/^https?:\/\/(www\.)?/i, '')}
                </a>
              )}
            </Detail>
            <Detail label="Source">{contact.source}</Detail>
            <Detail label="Last contacted">
              {contact.last_contacted_on && formatDate(contact.last_contacted_on)}
            </Detail>
            <Detail label="Added">
              {formatDate(contact.created_at.slice(0, 10))}
              {contact.created_by && ` by ${contact.created_by.name}`}
            </Detail>
            <Detail label="Last updated">
              {formatDate(contact.updated_at.slice(0, 10))}
              {contact.updated_by && ` by ${contact.updated_by.name}`}
            </Detail>
          </dl>
          {contact.notes && (
            <div class="notes">
              <h3>Notes</h3>
              <p>{contact.notes}</p>
            </div>
          )}
        </aside>

        <section class="card pad">
          <h2 class="section-title">
            Interactions
            <span class="count">{interactions.length}</span>
            <span class="spacer" />
            <button class="btn primary small" onClick={() => setInteractionForm({})}>
              + Log interaction
            </button>
          </h2>
          {interactions.length ? (
            <ul class="timeline">
              {interactions.map((item) => (
                <Interaction
                  key={item.id}
                  item={item}
                  onEdit={(interaction) => setInteractionForm({ interaction })}
                  onDelete={isAdmin ? removeInteraction : undefined}
                />
              ))}
            </ul>
          ) : (
            <Empty>Nothing logged yet. Log your first outreach to start tracking responses.</Empty>
          )}
        </section>
      </div>

      {editing && (
        <ContactForm
          contact={contact}
          onClose={() => setEditing(false)}
          onSaved={() => {
            setEditing(false);
            reload();
          }}
        />
      )}
      {interactionForm && (
        <InteractionForm
          contact={contact}
          interaction={interactionForm.interaction}
          onClose={() => setInteractionForm(null)}
          onSaved={() => {
            setInteractionForm(null);
            reload();
          }}
        />
      )}
    </div>
  );
}
