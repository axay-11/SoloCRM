import { useState } from 'preact/hooks';
import { api } from '../api.js';
import { CHANNELS, RESPONSES, STATUSES, addDays, todayISO } from '../lib.js';
import { ErrorBanner, Field, Modal, Options } from './ui.jsx';

const QUICK_FOLLOW_UPS = [
  ['Tomorrow', 1],
  ['3 days', 3],
  ['1 week', 7],
  ['2 weeks', 14],
];

/**
 * Log a new interaction with `contact`, or edit an existing `interaction`
 * (e.g. to record a reply that arrived later). The follow-up date and status
 * chosen here are applied to the contact.
 */
export function InteractionForm({ contact, interaction, onSaved, onClose }) {
  const [form, setForm] = useState(() => ({
    contacted_on: interaction?.contacted_on ?? todayISO(),
    channel: interaction?.channel ?? 'email',
    message: interaction?.message ?? '',
    response_type: interaction?.response_type ?? 'awaiting',
    response: interaction?.response ?? '',
    // New outreach defaults to a follow-up in 3 days so nothing falls through.
    next_follow_up: interaction ? contact.next_follow_up ?? '' : addDays(3),
    status: '',
  }));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  const set = (patch) => setForm({ ...form, ...patch });
  const bind = (name) => ({ value: form[name], onInput: (e) => set({ [name]: e.target.value }) });

  async function submit(e) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    const body = {
      contacted_on: form.contacted_on,
      channel: form.channel,
      message: form.message.trim() || null,
      response_type: form.response_type,
      response: form.response.trim() || null,
      next_follow_up: form.next_follow_up || null,
      ...(form.status && { status: form.status }),
    };
    try {
      if (interaction) await api.updateInteraction(interaction.id, body);
      else await api.createInteraction(contact.id, body);
      onSaved();
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  const who = contact.company ? `${contact.name} · ${contact.company}` : contact.name;

  return (
    <Modal title={interaction ? 'Edit interaction' : 'Log interaction'} onClose={onClose}>
      <form onSubmit={submit}>
        <p class="modal-sub">{who}</p>
        <div class="form-grid">
          <Field label="Date">
            <input {...bind('contacted_on')} type="date" required max={todayISO()} />
          </Field>
          <Field label="Channel">
            <select {...bind('channel')}>
              <Options map={CHANNELS} />
            </select>
          </Field>
          <Field label="What you sent / discussed" wide>
            <textarea {...bind('message')} rows={3} maxLength={5000} autoFocus={!interaction} />
          </Field>
          <Field label="Their response">
            <select {...bind('response_type')}>
              <Options map={RESPONSES} />
            </select>
          </Field>
          <Field label="Contact status">
            <select {...bind('status')}>
              <option value="">Auto ({STATUSES[contact.status]} → next stage)</option>
              <Options map={STATUSES} />
            </select>
          </Field>
          {form.response_type !== 'awaiting' && (
            <Field label="What they said" wide>
              <textarea {...bind('response')} rows={3} maxLength={5000} autoFocus={!!interaction} />
            </Field>
          )}
          <Field label="Next follow-up" wide>
            <div class="followup-picker">
              <input {...bind('next_follow_up')} type="date" />
              {QUICK_FOLLOW_UPS.map(([label, days]) => (
                <button
                  key={label}
                  type="button"
                  class={`chip${form.next_follow_up === addDays(days) ? ' active' : ''}`}
                  onClick={() => set({ next_follow_up: addDays(days) })}
                >
                  {label}
                </button>
              ))}
              <button
                type="button"
                class={`chip${form.next_follow_up ? '' : ' active'}`}
                onClick={() => set({ next_follow_up: '' })}
              >
                None
              </button>
            </div>
          </Field>
        </div>
        <ErrorBanner message={error} />
        <footer class="modal-foot">
          <button type="button" class="btn" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" class="btn primary" disabled={saving}>
            {saving ? 'Saving…' : interaction ? 'Save changes' : 'Log interaction'}
          </button>
        </footer>
      </form>
    </Modal>
  );
}
