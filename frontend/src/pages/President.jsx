import { useEffect, useState } from 'react';
import { api } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import Field from '../components/Field.jsx';
import { Chips, ErrorBox, Pill } from '../components/ui.jsx';
import { useApp } from '../context.js';

const TEXT = ['head_en', 'body_en', 'head_kh', 'body_kh'];

export default function President() {
  const { notify } = useApp();
  const years = useLoad('/api/admin/board-years/');
  const [year, setYear] = useState('');
  const [form, setForm] = useState(null);
  const [members, setMembers] = useState([]);
  const [error, setError] = useState('');
  const [lang, setLang] = useState('en');

  useEffect(() => {
    if (!year && years.data?.length) setYear(String((years.data.find((y) => y.member_count) || years.data[0]).year));
  }, [years.data, year]);

  useEffect(() => {
    if (!year) return undefined;
    let current = true;
    setForm(null);
    setError('');
    Promise.all([
      api.get(`/api/admin/president-message/?year=${year}`),
      api.get(`/api/admin/board-members/?year=${year}&page_size=500`),
    ]).then(([message, list]) => {
      if (!current) return;
      setForm(message);
      setMembers(list.results);
    }, (e) => current && setError(e.message));
    return () => { current = false; };
  }, [year]);

  if (years.data && !years.data.length) return <div className="card">Add a board year first.</div>;

  const set = (key) => (value) => setForm((f) => ({ ...f, [key]: value }));

  async function save(action) {
    setError('');
    const body = { action, president: form.president || null };
    TEXT.forEach((k) => { body[k] = form[k]; });
    try {
      setForm(await api.patch(`/api/admin/president-message/?year=${year}`, body));
      notify(action === 'publish' ? 'Published.' : 'Draft saved. It is not shown on the website.');
    } catch (e) {
      setError(e.message);
    }
  }

  const president = members.find((m) => String(m.id) === String(form?.president));
  const pick = (key) => form?.[`${key}_${lang === 'en' ? 'en' : 'kh'}`];

  return (
    <>
      <ErrorBox message={years.error || error} />
      <div className="split">
        <div className="card list">
          <div className="grid2">
            <Field field={{ name: 'year', label: 'Board year', type: 'select', options: (years.data || []).map((y) => [y.year, y.year]) }} value={year} onChange={setYear} />
            <Field field={{ name: 'president', label: 'President', type: 'select', options: [['', 'Choose…'], ...members.map((m) => [m.id, m.name])] }}
              value={form?.president ?? ''} onChange={set('president')} />
          </div>
          {form && (
            <>
              <div className="grid2">
                <Field field={{ name: 'head_en', label: 'Headline (English)', wide: true }} value={form.head_en} onChange={set('head_en')} />
                <Field field={{ name: 'body_en', label: 'Message (English)', type: 'textarea', rows: 6 }} value={form.body_en} onChange={set('body_en')} />
                <Field field={{ name: 'head_kh', label: 'Headline (Khmer)', wide: true, lang: 'km' }} value={form.head_kh} onChange={set('head_kh')} />
                <Field field={{ name: 'body_kh', label: 'Message (Khmer)', type: 'textarea', rows: 6, lang: 'km' }} value={form.body_kh} onChange={set('body_kh')} />
              </div>
              <div className="actions">
                <button type="button" className="btn primary" onClick={() => save('publish')}>Publish</button>
                <button type="button" className="btn" onClick={() => save('draft')}>Save draft</button>
                <Pill value={form.status} />
              </div>
            </>
          )}
        </div>
        <div className="card panel">
          <div className="panel-head">
            <h2>Preview</h2>
            <Chips label="Preview language" value={lang} onChange={setLang} items={[['en', 'EN'], ['km', 'ខ្មែរ']]} />
          </div>
          <div lang={lang} className="message-preview">
            <span className="pill amber">{lang === 'en' ? 'President’s message' : 'សារពីប្រធានសាខា'}</span>
            {president?.photo && <img src={president.photo} alt="" />}
            <h3>{pick('head') || (lang === 'en' ? 'Headline' : 'ចំណងជើង')}</h3>
            <p>{pick('body') || '…'}</p>
            {president && (
              <p><strong>{lang === 'km' ? president.name_kh || president.name : president.name}</strong><br />
                <span className="muted">{lang === 'km' ? president.role_kh || president.role : president.role}</span></p>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
