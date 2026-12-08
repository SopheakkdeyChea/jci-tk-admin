import { useState } from 'react';
import { api, query } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import { Chips, DeleteButton, ErrorBox, Pager, Pill, SearchBox, Table } from '../components/ui.jsx';
import { useApp } from '../context.js';

const STATUSES = ['New', 'Replied'];

export default function Messages() {
  const { notify, refreshBadges } = useApp();
  const [status, setStatus] = useState('');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useLoad(`/api/admin/contact-messages/${query({ status, search, page, page_size: 8 })}`);

  async function run(request, text) {
    try {
      await request();
      if (data.results.length === 1 && page > 1) setPage(page - 1);
      else reload();
      refreshBadges();
      notify(text);
    } catch (e) {
      notify(e.message, true);
    }
  }

  const columns = [
    ['From', (m) => (
      <>
        <strong>{m.name}</strong>
        <div className="muted small-text"><a href={`mailto:${m.email}`}>{m.email}</a></div>
        {m.phone && <div className="muted small-text nowrap">{m.phone}</div>}
      </>
    )],
    ['Message', (m) => <span style={{ whiteSpace: 'pre-line', overflowWrap: 'anywhere' }}>{m.message}</span>],
    ['Received', (m) => <span className="nowrap">{new Date(m.created_at).toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })}</span>],
    ['Status', (m) => <Pill value={m.status} />],
    ['Actions', (m) => (
      <div className="actions tight">
        {m.status === 'New'
          ? <button type="button" className="btn small" onClick={() => run(() => api.post(`/api/admin/contact-messages/${m.id}/replied/`), 'Marked as replied.')}>Mark replied</button>
          : <button type="button" className="btn small" onClick={() => run(() => api.post(`/api/admin/contact-messages/${m.id}/mark-new/`), 'Marked as new.')}>Mark new</button>}
        <DeleteButton onConfirm={() => run(() => api.delete(`/api/admin/contact-messages/${m.id}/`), 'Deleted.')} />
      </div>
    )],
  ];

  return (
    <>
      <div className="toolbar">
        <Chips value={status} onChange={(v) => { setStatus(v); setPage(1); }}
          items={['', ...STATUSES].map((k) => [k, `${k || 'All'} ${data?.counts?.[k || 'All'] ?? 0}`])} />
        <SearchBox label="Search messages" onSearch={(v) => { setSearch(v); setPage(1); }} />
      </div>
      <ErrorBox message={error} />
      <div className="card">
        <Table columns={columns} rows={data?.results} loading={loading} />
        <Pager page={page} count={data?.count} size={8} onChange={setPage} />
      </div>
    </>
  );
}
