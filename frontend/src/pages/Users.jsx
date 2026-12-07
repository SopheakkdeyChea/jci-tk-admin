import { useState } from 'react';
import { api } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import RecordForm from '../components/RecordForm.jsx';
import { ErrorBox, Pill, Table } from '../components/ui.jsx';
import { useApp } from '../context.js';

const ROLES = ['Administrator', 'Editor', 'Membership officer', 'Treasurer'];

export default function Users() {
  const { notify, reloadUser } = useApp();
  const users = useLoad('/api/admin/users/?page_size=500');
  const matrix = useLoad('/api/admin/role-permissions/');
  const [editing, setEditing] = useState(null);
  const [invite, setInvite] = useState(null);
  const [formError, setFormError] = useState('');
  const record = editing && editing !== 'new' ? editing : null;

  const base = [
    { name: 'name', label: 'Name', required: true, wide: true },
    { name: 'email', label: 'Email', type: 'email', required: true, wide: true },
    { name: 'role', label: 'Role', type: 'select', options: ROLES },
  ];
  const fields = record ? [...base, { name: 'status', label: 'Status', type: 'select', options: ['Invited', 'Active', 'Inactive'] }] : base;

  async function sendLink(user) {
    try {
      const result = await api.post(`/api/admin/users/${user.id}/invite/`);
      setInvite({ ...result, email: user.email });
    } catch (e) {
      notify(e.message, true);
    }
  }

  async function submitNew(form) {
    form.preventDefault();
    const values = Object.fromEntries(new FormData(form.target));
    try {
      const created = await api.post('/api/admin/users/', values);
      setInvite(created);
      setEditing(null);
      setFormError('');
      users.reload();
    } catch (e) {
      setFormError(Object.values(e.fields)[0] || e.message);
    }
  }

  async function toggle(role, area, value) {
    try {
      await api.patch('/api/admin/role-permissions/', { role, area, allowed: value });
      matrix.reload();
    } catch (e) {
      notify(e.message, true);
    }
  }

  return (
    <>
      <div className="toolbar">
        <span className="muted">The person sets their own password from an email invitation.</span>
        <button type="button" className="btn primary" onClick={() => { setEditing('new'); setFormError(''); }}>+ Invite user</button>
      </div>
      {invite && (
        <div className="card" role="status">
          <h2>Password link for {invite.email}</h2>
          <p>{invite.email_sent ? 'The link was emailed. You can also copy it here.' : 'No email server is set up, so send this link to the person yourself. It expires in 3 days.'}</p>
          <input className="search full" readOnly aria-label="Password link" value={invite.invite_url} onFocus={(e) => e.target.select()} />
          <div className="actions"><button type="button" className="btn" onClick={() => setInvite(null)}>Done</button></div>
        </div>
      )}
      <ErrorBox message={users.error} />
      <div className="split">
        <div className="card list">
          <Table rows={users.data?.results} loading={users.loading} selected={record?.id} columns={[
            ['Name', (u) => <strong>{u.name}</strong>],
            ['Email', (u) => u.email],
            ['Role', (u) => u.role],
            ['Status', (u) => <Pill value={u.status} />],
            ['', (u) => (
              <div className="actions tight">
                {u.status !== 'Inactive' && <button type="button" className="btn small" onClick={() => sendLink(u)}>Password link</button>}
                <button type="button" className="btn small" onClick={() => setEditing(u)}>Edit</button>
              </div>
            )],
          ]} />
        </div>
        {editing === 'new' && (
          <section className="card panel">
            <div className="panel-head">
              <h2>Invite user</h2>
              <button type="button" className="icon" aria-label="Close" onClick={() => setEditing(null)}>✕</button>
            </div>
            <form onSubmit={submitNew}>
              <div className="grid2">
                <div className="field wide"><label htmlFor="u-name">Name</label><input id="u-name" name="name" required /></div>
                <div className="field wide"><label htmlFor="u-email">Email</label><input id="u-email" name="email" type="email" required /></div>
                <div className="field"><label htmlFor="u-role">Role</label><select id="u-role" name="role" defaultValue="Editor">{ROLES.map((r) => <option key={r}>{r}</option>)}</select></div>
              </div>
              <ErrorBox message={formError} />
              <div className="actions"><button type="submit" className="btn primary">Send invitation</button></div>
            </form>
          </section>
        )}
        {record && (
          <RecordForm key={record.id} title="Edit user" endpoint="/api/admin/users/" fields={fields} record={record}
            onClose={() => setEditing(null)}
            onDone={(message) => { setEditing(null); notify(message); users.reload(); reloadUser(); }} />
        )}
      </div>
      <div className="card">
        <h2>What each role can manage</h2>
        <ErrorBox message={matrix.error} />
        <div className="scroll">
          <table>
            <thead><tr><th>Area</th>{ROLES.map((r) => <th key={r}>{r}</th>)}</tr></thead>
            <tbody>
              {(matrix.data?.areas || []).map((a) => (
                <tr key={a.key}>
                  <td>{a.label}</td>
                  {ROLES.map((r) => (
                    <td key={r}>
                      <input type="checkbox" className="check" aria-label={`${r}: ${a.label}`} checked={a.roles[r]}
                        disabled={r === 'Administrator'} onChange={(e) => toggle(r, a.key, e.target.checked)} />
                    </td>
                  ))}
                </tr>
              ))}
              <tr>
                <td>Users and settings</td>
                {ROLES.map((r) => <td key={r}><input type="checkbox" className="check" aria-label={`${r}: Users and settings`} checked={r === 'Administrator'} disabled readOnly /></td>)}
              </tr>
            </tbody>
          </table>
        </div>
        <p className="hint">Administrator always has everything. Only Administrators can manage users and settings.</p>
      </div>
    </>
  );
}
