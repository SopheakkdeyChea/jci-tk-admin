import { useEffect, useState } from 'react';
import { api } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import Field from '../components/Field.jsx';
import ResourcePage from '../components/ResourcePage.jsx';
import { ErrorBox } from '../components/ui.jsx';
import { useApp } from '../context.js';
import Loader from '../components/Loader.jsx';

const pair = (name, label, extra = {}) => [
  { name, label: `${label} (English)`, wide: true, ...extra },
  { name: `${name}_kh`, label: `${label} (Khmer)`, wide: true, lang: 'km', ...extra },
];

const OFFER_FIELDS = [1, 2, 3, 4].flatMap((n) => [
  ...pair(`item${n}_title`, `Box ${n}: title`),
  ...pair(`item${n}_text`, `Box ${n}: text`, { type: 'textarea', rows: 2 }),
]);

const CARDS = [
  ['Top of the page', [
    ...pair('intro', 'Introduction', { type: 'textarea', rows: 3 }),
    { name: 'video_url', label: 'YouTube video link (shown on the page)', type: 'url', wide: true, placeholder: 'https://www.youtube.com/watch?v=…' },
    { name: 'team_photo', label: 'Team photo (wide, about 1600 × 900 px, up to 5 MB)', type: 'image', removable: true, wide: true },
  ]],
  ['Vision and mission', [
    ...pair('vision', 'Our vision', { type: 'textarea', rows: 3 }),
    ...pair('mission', 'Our mission', { type: 'textarea', rows: 3 }),
  ]],
  ['What we do (four boxes)', OFFER_FIELDS],
];

const MILESTONE_FIELDS = [
  { name: 'label', label: 'Year or date (English)', required: true, placeholder: '2026' },
  { name: 'label_kh', label: 'Year or date (Khmer)', lang: 'km' },
  { name: 'text', label: 'What happened (English)', type: 'textarea', rows: 2, wide: true, required: true },
  { name: 'text_kh', label: 'What happened (Khmer)', type: 'textarea', rows: 2, wide: true, lang: 'km' },
  { name: 'order', label: 'Order (smaller comes first)', type: 'number' },
];

export default function About() {
  const { notify } = useApp();
  const { data, error, loading } = useLoad('/api/admin/about/');
  const [form, setForm] = useState(null);
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState('');
  useEffect(() => { if (data) setForm(data); }, [data]);

  async function save(e) {
    e.preventDefault();
    setErrors({});
    setMessage('');
    const body = new FormData();
    Object.entries(form).forEach(([k, v]) => {
      if (k === 'team_photo') return;
      body.append(k, v ?? '');
    });
    if (form.team_photo instanceof File) body.append('team_photo', form.team_photo);
    else if (form.team_photo === null) body.append('team_photo', ''); // "Remove this photo"
    try {
      setForm(await api.patch('/api/admin/about/', body));
      notify('About us saved.');
    } catch (err) {
      setErrors(err.fields);
      setMessage(err.message);
    }
  }

  if (!form) return loading ? <Loader /> : <ErrorBox message={error} />;
  const photo = typeof form.team_photo === 'string' ? form.team_photo : data?.team_photo;
  return (
    <>
      <form onSubmit={save} noValidate>
        <p className="hint">Leave a box empty and the website keeps its standard wording for it. The numbers on the About page come from Settings.</p>
        <div className="cards2">
          {CARDS.map(([title, fields]) => (
            <section className="card" key={title}>
              <h2>{title}</h2>
              <div className="grid2">
                {fields.map((f) => (
                  <Field key={f.name} field={f} value={f.type === 'image' && typeof form[f.name] === 'string' ? undefined : form[f.name]} current={f.type === 'image' ? photo : undefined} error={errors[f.name]}
                    onChange={(v) => setForm((s) => ({ ...s, [f.name]: v }))} />
                ))}
              </div>
            </section>
          ))}
        </div>
        <ErrorBox message={message} />
        <div className="actions"><button type="submit" className="btn primary">Save About us</button></div>
      </form>
      <h2 className="subhead">Our journey</h2>
      <ResourcePage endpoint="/api/admin/about-milestones/" noun="milestone" searchable="Search the journey" size={10}
        fields={MILESTONE_FIELDS} defaults={{ order: 1 }}
        above={() => <p className="hint">The timeline at the bottom of the About page. With none added, the website shows its standard timeline.</p>}
        columns={[
          ['When', (m) => <strong>{m.label}</strong>],
          ['What happened', (m) => m.text],
          ['Order', (m) => m.order],
        ]} />
    </>
  );
}
