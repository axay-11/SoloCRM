import { useEffect, useState } from 'preact/hooks';
import { api, setUnauthorizedHandler } from './api.js';
import { ContactForm } from './components/ContactForm.jsx';
import { PasswordForm } from './components/PasswordForm.jsx';
import { ReminderBell } from './components/ReminderBell.jsx';
import { Empty, RoleBadge, ThemeToggle } from './components/ui.jsx';
import { AuditLog } from './pages/AuditLog.jsx';
import { ContactDetail } from './pages/ContactDetail.jsx';
import { Contacts } from './pages/Contacts.jsx';
import { Dashboard } from './pages/Dashboard.jsx';
import { Login } from './pages/Login.jsx';
import { Users } from './pages/Users.jsx';
import { AuthContext, navigate } from './lib.js';

const currentPath = () => window.location.hash.slice(1) || '/';

function useHashPath() {
  const [path, setPath] = useState(currentPath);
  useEffect(() => {
    const onChange = () => setPath(currentPath());
    window.addEventListener('hashchange', onChange);
    return () => window.removeEventListener('hashchange', onChange);
  }, []);
  return path;
}

function UserMenu({ user, onChangePassword, onLogout }) {
  // Clicking an item closes the menu.
  const close = (e) => e.currentTarget.closest('details').removeAttribute('open');
  return (
    <details class="user-menu">
      <summary class="btn ghost" title={`Signed in as ${user.username}`}>
        <span class="user-name">{user.name}</span>
        <RoleBadge role={user.role} />
      </summary>
      <div class="menu card" onClick={close}>
        <div class="menu-head muted small-text">Signed in as {user.username}</div>
        <button class="menu-item" onClick={onChangePassword}>
          Change password
        </button>
        <button class="menu-item" onClick={onLogout}>
          Log out
        </button>
      </div>
    </details>
  );
}

function Shell({ user, onLogout }) {
  const path = useHashPath();
  const [creating, setCreating] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);
  const isAdmin = user.role === 'admin';
  // Only admins can add contacts; pages hide their "New contact" buttons without this.
  const newContact = isAdmin ? () => setCreating(true) : undefined;

  const contactId = path.match(/^\/contacts\/([^/]+)$/)?.[1];
  // Users and the audit log are admin-only (the server enforces this too).
  let section = 'home';
  if (path.startsWith('/contacts')) section = 'contacts';
  else if (isAdmin && path.startsWith('/users')) section = 'users';
  else if (isAdmin && path.startsWith('/audit')) section = 'audit';

  let page;
  if (contactId) page = <ContactDetail key={contactId} id={contactId} />;
  else if (section === 'contacts') page = <Contacts onNewContact={newContact} />;
  else if (section === 'users') page = <Users />;
  else if (section === 'audit') page = <AuditLog />;
  else page = <Dashboard onNewContact={newContact} />;

  const tab = (name) => (section === name ? 'active' : '');

  return (
    <AuthContext.Provider value={user}>
      <header class="topbar">
        <div class="topbar-inner">
          <a href="#/" class="brand">
            <span class="logo">✓</span>SoloCRM
          </a>
          <nav>
            <a href="#/" class={tab('home')}>
              Follow-ups
            </a>
            <a href="#/contacts" class={tab('contacts')}>
              Contacts
            </a>
            {isAdmin && (
              <a href="#/users" class={tab('users')}>
                Users
              </a>
            )}
            {isAdmin && (
              <a href="#/audit" class={tab('audit')}>
                Audit log
              </a>
            )}
          </nav>
          {newContact && (
            <button class="btn primary" onClick={newContact}>
              + New contact
            </button>
          )}
          <ReminderBell />
          <ThemeToggle />
          <UserMenu
            user={user}
            onChangePassword={() => setChangingPassword(true)}
            onLogout={onLogout}
          />
        </div>
      </header>
      <main>{page}</main>
      {creating && (
        <ContactForm
          onClose={() => setCreating(false)}
          onSaved={(contact) => {
            setCreating(false);
            navigate(`/contacts/${contact.id}`);
          }}
        />
      )}
      {changingPassword && <PasswordForm onClose={() => setChangingPassword(false)} />}
    </AuthContext.Provider>
  );
}

export function App() {
  // undefined: still checking the session; null: logged out.
  const [user, setUser] = useState(undefined);

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));
    api.me().then(setUser, () => setUser(null));
  }, []);

  async function logout() {
    await api.logout().catch(() => {});
    setUser(null);
  }

  if (user === undefined) return <Empty>Loading…</Empty>;
  if (user === null) return <Login onLoggedIn={setUser} />;
  // Keyed by user so nothing from a previous login lingers on screen.
  return <Shell key={user.id} user={user} onLogout={logout} />;
}
