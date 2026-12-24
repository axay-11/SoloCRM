import { useState } from 'preact/hooks';
import { api } from '../api.js';
import { ErrorBanner, Field, ThemeToggle } from '../components/ui.jsx';

export function Login({ onLoggedIn }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onLoggedIn(await api.login({ username, password }));
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div class="login">
      <ThemeToggle />
      <form class="card login-card" onSubmit={submit}>
        <div class="brand">
          <span class="logo">✓</span>SoloCRM
        </div>
        <p class="muted">Log in to continue.</p>
        <ErrorBanner message={error} />
        <Field label="Username">
          <input
            value={username}
            onInput={(e) => setUsername(e.target.value)}
            required
            autoFocus
            autocomplete="username"
            autocapitalize="none"
            spellcheck={false}
          />
        </Field>
        <Field label="Password">
          <input
            type="password"
            value={password}
            onInput={(e) => setPassword(e.target.value)}
            required
            autocomplete="current-password"
          />
        </Field>
        <button type="submit" class="btn primary" disabled={busy}>
          {busy ? 'Logging in…' : 'Log in'}
        </button>
      </form>
    </div>
  );
}
