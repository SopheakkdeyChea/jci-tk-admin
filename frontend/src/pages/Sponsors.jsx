import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api, query } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import ResourcePage from '../components/ResourcePage.jsx';
import { Chips, DeleteButton, ErrorBox, formatDate, Pager, Panel, Pill, Table } from '../components/ui.jsx';
import { useApp } from '../context.js';

const TIERS = ['National Partner', 'Main Sponsor', 'In-Kind Sponsor', 'Project Sponsor'];

const FIELDS = [
  { name: 'name', label: 'Name', required: true, wide: true },
  { name: 'tier', label: 'Level', type: 'select', options: TIERS },
  { name: 'shown', label: 'On website', type: 'boolean' },
  { name: 'logo', label: 'Logo (PNG)', type: 'image', accept: 'image/png' },
];

function Enquiries({ onConverted, onChanged }) {
  const { notify, refreshBadges } = useApp();
  const [page, setPage] = useState(1);
  const [openId, setOpenId] = useState(null);
  const { data, error, loading, reload } = useLoad(`/api/admin/sponsor-enquiries/${query({ page, page_size: 8 })}`);
  const open = data?.results.find((e) => e.id === openId);

  const changed = (message) => {
    notify(message);
    reload();
    refreshBadges();
    onChanged();
  };

  async function run(action) {
    try {
      await action();
    } catch (e) {
      notify(e.message, true);
    }
  }
  const post = (name) => api.post(`/api/admin/sponsor-enquiries/${open.id}/${name}/`);

  return (
    <>
      <ErrorBox message={error} />
      <div className="split">
        <div className="card list">
          <Table rows={data?.results} loading={loading} selected={openId} columns={[
            ['Company', (e) => <strong>{e.company}</strong>],
            ['Contact person', (e) => e.contact_person],
            ['Type of support', (e) => e.support_type || '—'],
            ['Status', (e) => <Pill value={e.status} />],
            ['', (e) => <button type="button" className="btn small" onClick={() => setOpenId(e.id)}>Review</button>],
          ]} />
          <Pager page={page} count={data?.count} size={8} onChange={setPage} />
        </div>
        {open && (
          <Panel title={open.company} onClose={() => setOpenId(null)}>
            <dl>
              <dt>Contact person</dt><dd>{open.contact_person}{open.position && `, ${open.position}`}</dd>
              <dt>Phone</dt><dd>{open.phone}</dd>
              <dt>Email</dt><dd><a href={`mailto:${open.email}`}>{open.email}</a></dd>
              <dt>Type of support</dt><dd>{open.support_type || '—'}</dd>
              <dt>Logo</dt><dd>{open.logo ? <a href={open.logo} target="_blank" rel="noreferrer"><img className="enq-logo" src={open.logo} alt={`${open.company} logo`} /></a> : '—'}</dd>
              <dt>Message</dt><dd className="pre">{open.message || '—'}</dd>
              <dt>Received</dt><dd>{formatDate(open.created_at)}</dd>
              <dt>Status</dt><dd><Pill value={open.status} /></dd>
            </dl>
            <div className="actions">
              <button type="button" className="btn" onClick={() => run(async () => { await post('contacted'); changed('Marked as contacted.'); })}>Mark as contacted</button>
              <button type="button" className="btn primary" onClick={() => run(async () => {
                const sponsor = await post('convert');
                refreshBadges();
                notify(sponsor.logo ? 'Added as a hidden sponsor with their logo. Check it, then set it to Shown.' : 'Added as a hidden sponsor. Add the logo, then set it to Shown.');
                onConverted(sponsor);
              })}>Add as sponsor</button>
              <button type="button" className="btn danger" onClick={() => run(async () => { await post('decline'); changed('Declined.'); })}>Decline</button>
              <DeleteButton onConfirm={() => run(async () => {
                await api.delete(`/api/admin/sponsor-enquiries/${open.id}/`);
                setOpenId(null);
                changed('Deleted.');
              })} />
            </div>
          </Panel>
        )}
      </div>
    </>
  );
}

export default function Sponsors() {
  const [params] = useSearchParams();
  const [view, setView] = useState(params.get('view') || 'sponsors');
  const [converted, setConverted] = useState(null);
  const sponsors = useLoad('/api/admin/sponsors/?page_size=1');
  const enquiries = useLoad('/api/admin/sponsor-enquiries/?page_size=1');

  return (
    <>
      <Chips label="View" value={view} onChange={(v) => { setView(v); setConverted(null); }}
        items={[['sponsors', `Sponsors ${sponsors.data?.count ?? ''}`], ['enquiries', `Enquiries ${enquiries.data?.count ?? ''}`]]} />
      {view === 'enquiries' ? (
        <Enquiries onChanged={enquiries.reload}
          onConverted={(sponsor) => { setConverted(sponsor); setView('sponsors'); sponsors.reload(); }} />
      ) : (
        <ResourcePage endpoint="/api/admin/sponsors/" noun="sponsor" size={10} searchable="Search sponsors" openRecord={converted}
          fields={FIELDS} defaults={{ tier: 'In-Kind Sponsor', shown: true }} onChanged={sponsors.reload}
          columns={[
            ['Logo', (s) => (s.logo ? <img className="thumb logo-thumb" src={s.logo} alt="" /> : <span className="thumb blank" />)],
            ['Name', (s) => <strong>{s.name}</strong>],
            ['Level', (s) => s.tier],
            ['On website', (s) => <Pill value={s.shown ? 'Shown' : 'Hidden'} />],
          ]} />
      )}
    </>
  );
}
