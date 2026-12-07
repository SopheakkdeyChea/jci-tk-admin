import { useState } from 'react';
import { login } from '../api/client.js';
import { ErrorBox } from '../components/ui.jsx';

export default function Login({ onSignedIn, problem }) {
  const [email, setEmail] = useState('');
  const [password, setPasswordValue] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      await login(email, password);
      await onSignedIn();
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  }

  return (
    <div className="auth">
      <form className="card" onSubmit={submit}>
        <img src="/logo.png" alt="JCI Toul Kork" className="logo" />
        <h1>Sign in</h1>
        <div className="field">
          <label htmlFor="email">Email</label>
          <input id="email" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div className="field">
          <label htmlFor="password">Password</label>
          <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPasswordValue(e.target.value)} />
        </div>
        <ErrorBox message={error || problem} />
        <button type="submit" className="btn primary" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
        <p className="hint">Forgot your password? Ask an Administrator to send you a new link.</p>
      </form>
    </div>
  );
}
