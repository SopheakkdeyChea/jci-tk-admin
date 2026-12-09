import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import ResourcePage from '../components/ResourcePage.jsx';
import { Chips, ErrorBox } from '../components/ui.jsx';
import { useApp } from '../context.js';
import Loader from '../components/Loader.jsx';

const GROUPS = ['Executive officers', 'Vice Presidents', 'Advisors and committee', 'Directors'];

export default function Board() {
  const { notify } = useApp();
  const [params] = useSearchParams();
  const years = useLoad('/api/admin/board-years/');
  const [chosen, setChosen] = useState(params.get('year') || '');
  const year = chosen || String((years.data?.find((y) => y.member_count) || years.data?.[0])?.year || '');

  async function addYear() {
    try {
      const row = await api.post('/api/admin/board-years/', {});
      setChosen(String(row.year));
      years.reload();
      notify(`${row.year} added.`);
    } catch (e) {
      notify(e.message, true);
    }
  }

  if (!years.data) return <><ErrorBox message={years.error} />{years.loading && <Loader />}</>;

  const yearBar = (
    <div className="toolbar">
      <Chips label="Board year" value={year} onChange={setChosen}
        items={years.data.map((y) => [String(y.year), `${y.year} · ${y.member_count}`])} />
      <button type="button" className="btn" onClick={addYear}>+ New year</button>
    </div>
  );
  if (!year) return yearBar;

  const fields = [
    { name: 'year', label: 'Board year', type: 'select', options: years.data.map((y) => [y.year, y.year]), required: true },
    { name: 'group', label: 'Group', type: 'select', options: GROUPS },
    { name: 'name', label: 'Name (English)', required: true },
    { name: 'name_kh', label: 'Name (Khmer)', lang: 'km' },
    { name: 'role', label: 'Role (English)', required: true },
    { name: 'role_kh', label: 'Role (Khmer)', lang: 'km' },
    { name: 'order', label: 'Order on the page', type: 'number' },
    { name: 'duty', label: 'About this role (English)', type: 'textarea', rows: 3 },
    { name: 'duty_kh', label: 'About this role (Khmer)', type: 'textarea', rows: 3, lang: 'km' },
    { name: 'occupation', label: 'Occupation / company (English)' },
    { name: 'occupation_kh', label: 'Occupation / company (Khmer)', lang: 'km' },
    { name: 'member_since', label: 'JCI member since (year)', type: 'number' },
    { name: 'contact', label: 'Contact (shown on the website)' },
    { name: 'bio', label: 'Biography (English)', type: 'textarea', rows: 5 },
    { name: 'bio_kh', label: 'Biography (Khmer)', type: 'textarea', rows: 5, lang: 'km' },
    { name: 'photo', label: 'Photo (portrait, 3:4)', type: 'image' },
  ];

  return (
    <>
      {yearBar}
      <ResourcePage key={year} endpoint="/api/admin/board-members/" noun="member" size={10} filters={{ year }} searchable="Search name or role"
        fields={fields} defaults={{ year: Number(year), group: 'Directors', order: 0 }} onChanged={years.reload}
        columns={[
          ['Photo', (m) => (m.photo ? <img className="thumb portrait" src={m.photo} alt="" /> : <span className="thumb portrait blank" />)],
          ['Name', (m) => <strong>{m.name}</strong>],
          ['Khmer name', (m) => <span lang="km">{m.name_kh}</span>],
          ['Role', (m) => m.role],
          ['Group', (m) => m.group],
        ]} />
    </>
  );
}
