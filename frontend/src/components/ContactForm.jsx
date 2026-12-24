import { useState } from 'preact/hooks';
import { api } from '../api.js';
import { SOURCES, STATUSES } from '../lib.js';
import { ErrorBanner, Field, Modal, Options } from './ui.jsx';

const FIELDS = [
  'name', 'company', 'designation', 'email', 'phone',
  'linkedin_url', 'source', 'status', 'next_follow_up', 'notes',
];

/** Create (no `contact`) or edit a contact. Calls onSaved with the saved contact. */
export function ContactForm({ contact, onSaved, onClose }) {
  const [form, setForm] = useState(() =>
    Object.fromEntries(FIELDS.map((f) => [f, contact?.[f] ?? (f === 'status' ? 'new' : '')])),
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  const bind = (name) => ({
    value: form[name],
    onInput: (e) => setForm({ ...form, [name]: e.target.value }),
  });

  async function submit(e) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    // Blank optional fields are sent as null so edits can clear them.
    const body = Object.fromEntries(FIELDS.map((f) => [f, form[f].trim() || null]));
    try {
      const saved = contact
        ? await api.updateContact(contact.id, body)
        : await api.createContact(body);
      onSaved(saved);
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <Modal title={contact ? 'Edit contact' : 'New contact'} onClose={onClose}>
      <form onSubmit={submit}>
        <div class="form-grid">
          <Field label="Name *">
            <input {...bind('name')} required maxLength={120} autoFocus placeholder="Point of contact" />
          </Field>
          <Field label="Company">
            <input {...bind('company')} maxLength={120} />
          </Field>
          <Field label="Role / designation">
            <input {...bind('designation')} maxLength={120} placeholder="e.g. CTO" />
          </Field>
          <Field label="Source">
            <input {...bind('source')} maxLength={80} list="sources" placeholder="Where you found them" />
            <datalist id="sources">
              {SOURCES.map((s) => (
                <option key={s} value={s} />
              ))}
            </datalist>
          </Field>
          <Field label="Email">
            <input {...bind('email')} type="email" maxLength={200} />
          </Field>
          <Field label="Phone">
            <input {...bind('phone')} maxLength={40} />
          </Field>
          <Field label="LinkedIn / profile URL" wide>
            <input {...bind('linkedin_url')} maxLength={300} placeholder="https://" />
          </Field>
          <Field label="Status">
            <select {...bind('status')}>
              <Options map={STATUSES} />
            </select>
          </Field>
          <Field label="Next follow-up">
            <input {...bind('next_follow_up')} type="date" />
          </Field>
          <Field label="Notes" wide>
            <textarea {...bind('notes')} rows={3} maxLength={5000} />
          </Field>
        </div>
        <ErrorBanner message={error} />
        <footer class="modal-foot">
          <button type="button" class="btn" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" class="btn primary" disabled={saving}>
            {saving ? 'Saving…' : contact ? 'Save changes' : 'Add contact'}
          </button>
        </footer>
      </form>
    </Modal>
  );
}
