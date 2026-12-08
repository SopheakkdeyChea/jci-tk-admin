import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api, query } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import { Chips, ErrorBox, formatDate, Pager, Pill, SearchBox, Table } from '../components/ui.jsx';
import { useApp } from '../context.js';

const STATUSES = ['Pending', 'Confirmed', 'Attended', 'Cancelled'];
const NEXT = {
  Pending: [['Confirm', 'Confirmed'], ['Cancel', 'Cancelled']],
  Confirmed: [['Mark attended', 'Attended'], ['Cancel', 'Cancelled']],
  Attended: [['Undo', 'Confirmed']],
  Cancelled: [['Undo', 'Pending']],
};

export default function Registrations() {
  const { notify, refreshBadges } = useApp();
  const [params] = useSearchParams();
  const events = useLoad('/api/admin/events/?page_size=500');
  const [event, setEvent] = useState(params.get('event') || '');
  const [status, setStatus] = useState(params.get('status') || '');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const filters = { event, status, search };
  const { data, error, loading, reload } = useLoad(`/api/admin/registrations/${query({ ...filters, page, page_size: 8 })}`);

  async function move(row, value) {
    try {
      await api.patch(`/api/admin/registrations/${row.id}/`, { status: value });
      if (data.results.length === 1 && status && page > 1) setPage(page - 1);
      else reload();
      refreshBadges();
      notify(`${row.full_name}: ${value}.`);
    } catch (e) {
      notify(e.message, true);
    }
  }

  const columns = [
    ['Name', (r) => <><strong>{r.full_name}</strong><div className="muted small-text">{r.code}</div>{r.notes && <div className="muted small-text">{r.notes}</div>}</>],
    ...(event ? [] : [['Event', (r) => r.event_title]]),
    ['Contact', (r) => <><div className="nowrap">{r.phone}</div><div className="muted small-text">{r.email}</div></>],
    ['Company / school', (r) => r.organisation || '—'],
    ['Type', (r) => r.attendee_type || '—'],
    ['Status', (r) => <Pill value={r.status} />],
    ['Actions', (r) => (
      <div className="actions tight">
        {NEXT[r.status].map(([text, value]) => (
          <button key={text} type="button" className="btn small" onClick={() => move(r, value)}>{text}</button>
        ))}
      </div>
    )],
  ];

  return (
    <>
      <div className="toolbar">
        <div className="actions">
          <select className="search" aria-label="Event" value={event} onChange={(e) => { setEvent(e.target.value); setPage(1); }}>
            <option value="">All events</option>
            {(events.data?.results || []).map((e) => <option key={e.id} value={e.id}>{e.title} · {formatDate(e.date)}</option>)}
          </select>
          <SearchBox label="Search name, email, phone or reference" onSearch={(v) => { setSearch(v); setPage(1); }} />
        </div>
        <button type="button" className="btn"
          onClick={() => api.download(`/api/admin/registrations/export/${query(filters)}`, 'registrations.csv').catch((e) => notify(e.message, true))}>
          Export CSV
        </button>
      </div>
      <Chips value={status} onChange={(v) => { setStatus(v); setPage(1); }}
        items={['', ...STATUSES].map((k) => [k, `${k || 'All'} ${data?.counts?.[k || 'All'] ?? 0}`])} />
      <ErrorBox message={error} />
      <div className="card">
        <Table columns={columns} rows={data?.results} loading={loading} />
        <Pager page={page} count={data?.count} size={8} onChange={setPage} />
      </div>
    </>
  );
}
