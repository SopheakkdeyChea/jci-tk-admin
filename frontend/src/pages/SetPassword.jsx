import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { setPassword } from '../api/client.js';
import { ErrorBox } from '../components/ui.jsx';

export default function SetPassword({ onDone }) {
  const { uid, token } = useParams();
  const [first, setFirst] = useState('');
  const [second, setSecond] = useState('');
  const [error, setError] = useState('');
  const [done, setDone] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (first !== second) { setError('The two passwords are not the same.'); return; }
    try {
      await setPassword({ uid, token, password: first });
      setDone(true);
      setError('');
    } catch (err) {
      setError(err.fields.password || err.message);
    }
  }

  return (
    <div className="auth">
      <form className="card" onSubmit={submit}>
        <img src="/logo.png" alt="JCI Toul Kork" className="logo" />
        <h1>Set your password</h1>
        {done ? (
          <>
            <div className="banner ok" role="status">Password saved.</div>
            <button type="button" className="btn primary" onClick={onDone}>Go to sign in</button>
          </>
        ) : (
          <>
            <div className="field">
              <label htmlFor="p1">New password (8 characters or more)</label>
              <input id="p1" type="password" autoComplete="new-password" required value={first} onChange={(e) => setFirst(e.target.value)} />
            </div>
            <div className="field">
              <label htmlFor="p2">Type it again</label>
              <input id="p2" type="password" autoComplete="new-password" required value={second} onChange={(e) => setSecond(e.target.value)} />
            </div>
            <ErrorBox message={error} />
            <button type="submit" className="btn primary">Save password</button>
          </>
        )}
      </form>
    </div>
  );
}
