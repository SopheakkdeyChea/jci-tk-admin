import { useEffect, useState } from 'react';
import { api } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import Field from '../components/Field.jsx';
import { ErrorBox } from '../components/ui.jsx';
import { useApp } from '../context.js';
import Loader from '../components/Loader.jsx';

const CARDS = [
  ['Contact details', [
    { name: 'email', label: 'Email', type: 'email', required: true, wide: true },
    { name: 'phone', label: 'Phone', type: 'tel', required: true, wide: true },
    { name: 'address', label: 'Address', type: 'textarea', rows: 3 },
  ]],
  ['Social media', ['facebook', 'instagram', 'youtube', 'tiktok', 'telegram'].map((n) => ({
    name: n, label: { facebook: 'Facebook', instagram: 'Instagram', youtube: 'YouTube', tiktok: 'TikTok', telegram: 'Telegram' }[n],
    type: 'url', wide: true, placeholder: 'https://',
  }))],
  ['Home page numbers', [
    { name: 'stat_members', label: 'Members', type: 'number' },
    { name: 'stat_projects', label: 'Projects', type: 'number' },
    { name: 'stat_events', label: 'Events this year', type: 'number' },
    { name: 'stat_partners', label: 'Partners', type: 'number' },
  ]],
  ['Website and membership', [
    { name: 'default_language', label: 'Default language', type: 'select', options: ['English', 'Khmer'] },
    { name: 'membership_fee', label: 'Yearly fee (USD)', type: 'number', step: '0.01' },
    { name: 'student_discount_percent', label: 'Student discount (%)', type: 'number', min: 0, max: 100, step: '1' },
  ]],
  ['Visitor countries', [
    { name: 'show_visitors', label: 'Show flags in the website footer', type: 'boolean', labels: ['Show', 'Hide'], wide: true },
  ]],
];

export default function Settings() {
  const { notify } = useApp();
  const { data, error, loading } = useLoad('/api/admin/settings/');
  const [form, setForm] = useState(null);
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState('');
  useEffect(() => { if (data) setForm(data); }, [data]);

  async function save(e) {
    e.preventDefault();
    setErrors({});
    setMessage('');
    try {
      setForm(await api.patch('/api/admin/settings/', form));
      notify('Settings saved.');
    } catch (err) {
      setErrors(err.fields);
      setMessage(err.message);
    }
  }

  if (!form) return loading ? <Loader /> : <ErrorBox message={error} />;
  return (
    <form onSubmit={save} noValidate>
      <div className="cards2">
        {CARDS.map(([title, fields]) => (
          <section className="card" key={title}>
            <h2>{title}</h2>
            <div className="grid2">
              {fields.map((f) => (
                <Field key={f.name} field={f} value={form[f.name]} error={errors[f.name]}
                  onChange={(v) => setForm((s) => ({ ...s, [f.name]: v }))} />
              ))}
            </div>
          </section>
        ))}
      </div>
      <ErrorBox message={message} />
      <div className="actions"><button type="submit" className="btn primary">Save settings</button></div>
    </form>
  );
}
