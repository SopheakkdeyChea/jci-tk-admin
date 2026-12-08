import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api, query } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import { Chips, DeleteButton, ErrorBox, formatDate, money, Pager, Panel, Pill, SearchBox, Table } from '../components/ui.jsx';
import { useApp } from '../context.js';

const STATUSES = ['New', 'Interview', 'Approved', 'Rejected'];

export default function Applications() {
  const { notify, refreshBadges } = useApp();
  const [params] = useSearchParams();
  const [status, setStatus] = useState(params.get('status') || '');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState(null);
  const { data, error, loading, reload } = useLoad(`/api/admin/applications/${query({ status, search, page, page_size: 8 })}`);

  const openId = params.get('open');
  useEffect(() => {
    if (openId) api.get(`/api/admin/applications/${openId}/`).then(setOpen, (e) => notify(e.message, true));
  }, [openId, notify]);

  async function decide(name, message) {
    try {
      setOpen(await api.post(`/api/admin/applications/${open.id}/${name}/`));
      notify(message);
      reload();
      refreshBadges();
    } catch (e) {
      notify(e.message, true);
    }
  }

  async function remove() {
    try {
      await api.delete(`/api/admin/applications/${open.id}/`);
      setOpen(null);
      setPage(1);
      notify('Deleted.');
      reload();
      refreshBadges();
    } catch (e) {
      notify(e.message, true);
    }
  }

  return (
    <>
      <div className="toolbar">
        <Chips value={status} onChange={(v) => { setStatus(v); setPage(1); }}
          items={['', ...STATUSES].map((k) => [k, `${k || 'All'} ${data?.counts?.[k || 'All'] ?? 0}`])} />
        <SearchBox label="Search name, phone or email" onSearch={(v) => { setSearch(v); setPage(1); }} />
      </div>
      <ErrorBox message={error} />
      <div className="split">
        <div className="card list">
          <Table rows={data?.results} loading={loading} selected={open?.id} columns={[
            ['Name', (a) => <><strong>{a.full_name}</strong>{a.applicant_type === 'Student' && <> <span className="pill blue">Student</span></>}</>],
            ['Phone', (a) => <span className="nowrap">{a.phone}</span>],
            ['Fee', (a) => <span className="nowrap">{a.fee == null ? '—' : money(a.fee)}</span>],
            ['Applied', (a) => <span className="nowrap">{formatDate(a.created_at)}</span>],
            ['Status', (a) => <Pill value={a.status} />],
            ['', (a) => <button type="button" className="btn small" onClick={() => setOpen(a)}>Review</button>],
          ]} />
          <Pager page={page} count={data?.count} size={8} onChange={setPage} />
        </div>
        {open && (
          <Panel title={open.full_name} onClose={() => setOpen(null)}>
            <dl>
              {open.name_kh && <><dt>Name in Khmer</dt><dd lang="km">{open.name_kh}</dd></>}
              <dt>Phone</dt><dd>{open.phone}</dd>
              <dt>Email</dt><dd><a href={`mailto:${open.email}`}>{open.email}</a></dd>
              <dt>Date of birth</dt><dd>{formatDate(open.dob)}</dd>
              <dt>Applicant is</dt><dd>{open.applicant_type || '—'}</dd>
              <dt>{open.applicant_type === 'Student' ? 'School or university' : 'Company or organisation'}</dt><dd>{open.organisation || '—'}</dd>
              <dt>Yearly fee</dt><dd>{open.fee == null ? '—' : <>{money(open.fee)}{open.applicant_type === 'Student' && <span className="hint"> (student discount)</span>}</>}</dd>
              <dt>Area of interest</dt><dd>{open.interest || '—'}</dd>
              <dt>Why</dt><dd className="pre">{open.reason || '—'}</dd>
              <dt>Applied</dt><dd>{formatDate(open.created_at)}</dd>
              <dt>Status</dt><dd><Pill value={open.status} /></dd>
            </dl>
            <div className="actions">
              {open.status !== 'Approved' && (
                <>
                  <button type="button" className="btn primary" onClick={() => decide('approve', 'Approved and added to Members.')}>Approve</button>
                  <button type="button" className="btn" onClick={() => decide('interview', 'Marked for interview. No message was sent.')}>Invite to interview</button>
                  <button type="button" className="btn danger" onClick={() => decide('reject', 'Rejected. No message was sent.')}>Reject</button>
                </>
              )}
              <DeleteButton onConfirm={remove} />
            </div>
          </Panel>
        )}
      </div>
    </>
  );
}
