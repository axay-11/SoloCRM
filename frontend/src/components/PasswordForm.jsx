import { useState } from 'preact/hooks';
import { api } from '../api.js';
import { ErrorBanner, Field, Modal } from './ui.jsx';

/** Lets the logged-in user change their own password. */
export function PasswordForm({ onClose }) {
  const [form, setForm] = useState({ current: '', next: '', confirm: '' });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  const bind = (name) => ({
    type: 'password',
    value: form[name],
    required: true,
    onInput: (e) => setForm({ ...form, [name]: e.target.value }),
  });

  async function submit(e) {
    e.preventDefault();
    if (form.next !== form.confirm) {
      setError('The new passwords do not match.');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await api.changePassword({ current_password: form.current, new_password: form.next });
      onClose();
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <Modal title="Change password" onClose={onClose}>
      <form onSubmit={submit}>
        <div class="form-grid">
          <Field label="Current password" wide>
            <input {...bind('current')} autoFocus autocomplete="current-password" />
          </Field>
          <Field label="New password (at least 8 characters)">
            <input {...bind('next')} minLength={8} autocomplete="new-password" />
          </Field>
          <Field label="Repeat new password">
            <input {...bind('confirm')} minLength={8} autocomplete="new-password" />
          </Field>
        </div>
        <ErrorBanner message={error} />
        <footer class="modal-foot">
          <button type="button" class="btn" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" class="btn primary" disabled={saving}>
            {saving ? 'Saving…' : 'Change password'}
          </button>
        </footer>
      </form>
    </Modal>
  );
}
