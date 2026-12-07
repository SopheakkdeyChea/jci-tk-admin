import { useEffect, useState } from 'react';
import { api } from '../api/client.js';
import { useApp } from '../context.js';
import { ErrorBox } from './ui.jsx';
import Field from './Field.jsx';

/** "My profile": the signed-in person changes their own name and photo. */
export default function ProfileDialog({ user, onClose }) {
  const { notify, reloadUser } = useApp();
  const [name, setName] = useState(user.name);
  const [photo, setPhoto] = useState(undefined); // undefined = unchanged, File = new, null = remove
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const onKey = (e) => { if (e.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  async function save(e) {
    e.preventDefault();
    setBusy(true);
    setErrors({});
    setMessage('');
    const body = new FormData();
    body.append('name', name.trim());
    if (photo instanceof File) body.append('photo', photo);
    else if (photo === null) body.append('photo', '');
    try {
      await api.patch('/api/auth/me/', body);
      await reloadUser();
      notify('Profile saved.');
      onClose();
    } catch (err) {
      setErrors(err.fields || {});
      setMessage(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="dialog-back" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <form className="card dialog" role="dialog" aria-modal="true" aria-label="My profile" onSubmit={save} noValidate>
        <div className="panel-head">
          <h2>My profile</h2>
          <button type="button" className="icon" onClick={onClose} aria-label="Close">✕</button>
        </div>
        <div className="grid2">
          <Field field={{ name: 'name', label: 'Name', required: true, wide: true }} value={name} error={errors.name} onChange={setName} />
          <Field field={{ name: 'photo', label: 'Profile photo (a square photo works best, up to 5 MB)', type: 'image', removable: true, wide: true }}
            value={photo} current={user.photo} error={errors.photo} onChange={setPhoto} />
        </div>
        <p className="hint">Your email ({user.email}) and role ({user.role}) are changed by an administrator.</p>
        <ErrorBox message={message} />
        <div className="actions">
          <button type="submit" className="btn primary" disabled={busy}>{busy ? 'Saving…' : 'Save'}</button>
          <button type="button" className="btn" onClick={onClose}>Cancel</button>
        </div>
      </form>
    </div>
  );
}
