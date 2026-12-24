import { useState } from 'preact/hooks';
import { api } from '../api.js';
import { UserForm } from '../components/UserForm.jsx';
import { Empty, ErrorBanner, RoleBadge } from '../components/ui.jsx';
import { formatDate, useAsync, useAuth } from '../lib.js';

export function Users() {
  const { user: me } = useAuth();
  const { data, error, loading, reload } = useAsync(api.listUsers, []);
  const [form, setForm] = useState(null); // { user? }

  // Only the super admin may edit the super admin account.
  const canEdit = (u) => !u.is_super_admin || u.id === me.id;

  return (
    <div class="page">
      <header class="detail-head">
        <div>
          <h1>Users</h1>
          <p class="muted">People who can log in to SoloCRM.</p>
        </div>
        <button class="btn primary" onClick={() => setForm({})}>
          + New user
        </button>
      </header>

      <ErrorBanner message={error} />
      {!data && !error && <Empty>Loading…</Empty>}

      {data && (
        <section class={`card${loading ? ' refreshing' : ''}`}>
          <div class="table-wrap">
            <table class="plain">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Added</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {data.map((u) => (
                  <tr key={u.id}>
                    <td>
                      <span class="name-link">{u.name}</span>
                      {u.id === me.id && <span class="muted"> (you)</span>}
                      <div class="muted small-text">{u.username}</div>
                    </td>
                    <td>
                      <RoleBadge role={u.role} />
                      {u.is_super_admin && <span class="muted small-text"> Super admin</span>}
                    </td>
                    <td>
                      {u.is_active ? (
                        <span class="badge status-won">Active</span>
                      ) : (
                        <span class="badge status-lost">Deactivated</span>
                      )}
                    </td>
                    <td class="nowrap">
                      {formatDate(u.created_at.slice(0, 10))}
                      {u.created_by && (
                        <div class="muted small-text">by {u.created_by.name}</div>
                      )}
                    </td>
                    <td class="nowrap actions-cell">
                      {canEdit(u) && (
                        <button class="btn small" onClick={() => setForm({ user: u })}>
                          Edit
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {form && (
        <UserForm
          user={form.user}
          onClose={() => setForm(null)}
          onSaved={() => {
            setForm(null);
            reload();
          }}
        />
      )}
    </div>
  );
}
