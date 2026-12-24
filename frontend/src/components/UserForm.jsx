import { useState } from 'preact/hooks';
import { api } from '../api.js';
import { ROLES, useAuth } from '../lib.js';
import { ErrorBanner, Field, Modal, Options } from './ui.jsx';

/** Create (no `user`) or edit a user account. Admin only. */
export function UserForm({ user, onSaved, onClose }) {
  const { user: me } = useAuth();
  const isSelf = user?.id === me.id;
  const [form, setForm] = useState({
    username: user?.username ?? '',
    name: user?.name ?? '',
    role: user?.role ?? 'user',
    is_active: user?.is_active ?? true,
    password: '',
  });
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
    try {
      if (user) {
        const body = { name: form.name };
        if (!isSelf) Object.assign(body, { role: form.role, is_active: form.is_active });
        if (form.password) body.password = form.password;
        await api.updateUser(user.id, body);
      } else {
        const { is_active, ...body } = form;
        await api.createUser(body);
      }
      onSaved();
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <Modal title={user ? `Edit ${user.username}` : 'New user'} onClose={onClose}>
      <form onSubmit={submit}>
        <div class="form-grid">
          <Field label="Full name *">
            <input {...bind('name')} required maxLength={120} autoFocus />
          </Field>
          <Field label="Username *">
            <input
              {...bind('username')}
              required
              disabled={!!user}
              minLength={3}
              maxLength={40}
              pattern="[A-Za-z0-9][A-Za-z0-9._\-]*"
              title="Letters, numbers, dots, dashes and underscores"
              autocapitalize="none"
              spellcheck={false}
              autocomplete="off"
            />
          </Field>
          <Field label="Role">
            <select {...bind('role')} disabled={isSelf}>
              <Options map={ROLES} />
            </select>
          </Field>
          <Field label={user ? 'New password (blank keeps the current one)' : 'Password *'}>
            <input
              {...bind('password')}
              type="password"
              required={!user}
              minLength={8}
              maxLength={200}
              placeholder="At least 8 characters"
              autocomplete="new-password"
            />
          </Field>
          <p class="muted small-text field wide">
            {form.role === 'admin'
              ? 'Admins can do everything, including adding contacts and managing users.'
              : 'Users can view contacts, edit them and log interactions, but cannot add or delete contacts or manage users.'}
          </p>
          {user && !isSelf && (
            <label class="check wide">
              <input
                type="checkbox"
                checked={form.is_active}
                onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
              />
              Active (can log in)
            </label>
          )}
        </div>
        <ErrorBanner message={error} />
        <footer class="modal-foot">
          <button type="button" class="btn" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" class="btn primary" disabled={saving}>
            {saving ? 'Saving…' : user ? 'Save changes' : 'Create user'}
          </button>
        </footer>
      </form>
    </Modal>
  );
}
