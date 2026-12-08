import { useState } from 'react';
import { api } from '../api/client.js';
import Field from './Field.jsx';
import { DeleteButton, ErrorBox, Panel } from './ui.jsx';

const emptyAsNull = ['date', 'time', 'number'];

function payload(fields, values) {
  const files = fields.filter((f) => f.type === 'image' && values[f.name] instanceof File);
  const data = {};
  const removed = fields.filter((f) => f.type === 'image' && values[f.name] === null);
  removed.forEach((f) => { data[f.name] = null; }); // "Remove this photo"
  fields.forEach((f) => {
    if (f.type === 'image') return; // otherwise only sent when a new file is chosen
    const v = values[f.name];
    data[f.name] = v === '' && (emptyAsNull.includes(f.type) || f.nullable) ? null : v ?? '';
  });
  if (!files.length) return data;
  const form = new FormData();
  Object.entries(data).forEach(([k, v]) => form.append(k, v ?? '')); // an empty value clears the photo
  files.forEach((f) => form.append(f.name, values[f.name]));
  return form;
}

/** The side panel used to add or edit one record. */
export default function RecordForm({ title, endpoint, fields, record, defaults, onDone, onClose, extra }) {
  const [values, setValues] = useState(() => {
    const start = {};
    fields.forEach((f) => {
      if (f.type !== 'image') start[f.name] = record?.[f.name] ?? defaults?.[f.name] ?? (f.type === 'boolean' ? true : '');
    });
    return start;
  });
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  async function run(action, done) {
    setBusy(true);
    setMessage('');
    setErrors({});
    try {
      await action();
      onDone(done);
    } catch (e) {
      setErrors(e.fields || {});
      setMessage(e.message);
      setBusy(false);
    }
  }

  function save(event) {
    event.preventDefault();
    const missing = {};
    fields.forEach((f) => {
      if (f.required && String(values[f.name] ?? '').trim() === '') missing[f.name] = 'This is required.';
    });
    if (Object.keys(missing).length) {
      setErrors(missing);
      setMessage('Please fill in the required fields.');
      return;
    }
    const body = payload(fields, values);
    run(() => (record ? api.patch(`${endpoint}${record.id}/`, body) : api.post(endpoint, body)), 'Saved.');
  }

  return (
    <Panel title={title} onClose={onClose}>
      <form onSubmit={save} noValidate>
        <div className="grid2">
          {fields.map((f) => (
            <Field key={f.name} field={f} value={values[f.name]} current={record?.[f.name]} error={errors[f.name]}
              onChange={(v) => setValues((s) => ({ ...s, [f.name]: v }))} />
          ))}
        </div>
        <ErrorBox message={message} />
        <div className="actions">
          <button type="submit" className="btn primary" disabled={busy}>{busy ? 'Saving…' : 'Save'}</button>
          <button type="button" className="btn" onClick={onClose}>Cancel</button>
          {record && <DeleteButton disabled={busy} onConfirm={() => run(() => api.delete(`${endpoint}${record.id}/`), 'Deleted.')} />}
        </div>
      </form>
      {record && extra}
    </Panel>
  );
}
