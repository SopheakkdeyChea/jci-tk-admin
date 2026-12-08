import { useEffect, useState } from 'react';
import { api, query } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import { useApp } from '../context.js';
import RecordForm from './RecordForm.jsx';
import { Chips, ErrorBox, Pager, Table } from './ui.jsx';

/** A list with filter chips, search, paging and an add/edit side panel. */
export default function ResourcePage({
  endpoint, noun, columns, fields, defaults, statuses, size = 8, searchable, filters = {},
  rowActions, toolbar, above, exportName, openRecord, canAdd = true, onChanged, recordExtra,
}) {
  const { notify } = useApp();
  const [status, setStatus] = useState('');
  const [search, setSearch] = useState('');
  const [term, setTerm] = useState('');
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(openRecord || null); // null | 'new' | record
  const filterKey = JSON.stringify(filters);

  useEffect(() => {
    const timer = setTimeout(() => { setTerm(search); setPage(1); }, 300);
    return () => clearTimeout(timer);
  }, [search]);
  useEffect(() => { setPage(1); }, [filterKey]);

  const params = { ...filters, status, search: term };
  const { data, error, loading, reload } = useLoad(`${endpoint}${query({ ...params, page, page_size: size })}`);

  // deleting the last row of a page leaves that page empty
  useEffect(() => { if (error === 'Invalid page.') setPage(1); }, [error]);

  const changed = (message) => {
    setEditing(null);
    if (message) notify(message);
    reload();
    onChanged?.();
  };

  async function act(path, message) {
    try {
      await api.post(path);
      changed(message);
    } catch (e) {
      notify(e.message, true);
    }
  }

  const record = editing && editing !== 'new' ? editing : null;
  const allColumns = [...columns, ['', (row) => (
    <div className="actions tight">
      {rowActions?.(row, act)}
      <button type="button" className="btn small" onClick={() => setEditing(row)}>Edit</button>
    </div>
  )]];

  return (
    <>
      {above?.(data)}
      <div className="toolbar">
        <div className="chips-wrap">
          {statuses && (
            <Chips value={status} onChange={(v) => { setStatus(v); setPage(1); }}
              items={['', ...statuses].map((k) => [k, `${k || 'All'} ${data?.counts?.[k || 'All'] ?? 0}`])} />
          )}
          {toolbar}
        </div>
        <div className="actions">
          {searchable && <input type="search" className="search" aria-label={searchable} placeholder={searchable} value={search} onChange={(e) => setSearch(e.target.value)} />}
          {exportName && (
            <button type="button" className="btn" onClick={() => api.download(`${endpoint}export/${query(params)}`, exportName).catch((e) => notify(e.message, true))}>Export CSV</button>
          )}
          {canAdd && <button type="button" className="btn primary" onClick={() => setEditing('new')}>+ Add {noun}</button>}
        </div>
      </div>
      <ErrorBox message={error === 'Invalid page.' ? '' : error} />
      <div className="split">
        <div className="card list">
          <Table columns={allColumns} rows={data?.results} loading={loading} selected={record?.id} />
          <Pager page={page} count={data?.count} size={size} onChange={setPage} />
        </div>
        {editing && (
          <RecordForm key={record?.id || 'new'} title={`${record ? 'Edit' : 'Add'} ${noun}`} endpoint={endpoint} fields={fields}
            record={record} defaults={defaults} onDone={changed} onClose={() => setEditing(null)} extra={record && recordExtra?.(record)} />
        )}
      </div>
    </>
  );
}
