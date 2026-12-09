import { useEffect, useRef, useState } from 'react';
import Loader from './Loader.jsx';

const TONES = {
  blue: ['New', 'Ongoing'],
  amber: ['Pending', 'Awaiting payment', 'Interview', 'Contacted', 'Planned', 'Invited', 'Scheduled'],
  green: ['Approved', 'Confirmed', 'Attended', 'Published', 'Shown', 'Active', 'Completed', 'Paid', 'Live'],
  red: ['Rejected', 'Expired', 'Cancelled', 'Declined'],
};

export function Pill({ value }) {
  const tone = Object.keys(TONES).find((k) => TONES[k].includes(value)) || 'grey';
  return <span className={`pill ${tone}`}>{value}</span>;
}

export function formatDate(value) {
  if (!value) return '—';
  const [y, m, d] = String(value).slice(0, 10).split('-').map(Number);
  return new Date(y, m - 1, d).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
}

export const money = (value) => `$${Number(value || 0).toLocaleString('en-US', { maximumFractionDigits: 2 })}`;

/** Today in the computer's own time zone, as YYYY-MM-DD. */
export function today() {
  const d = new Date();
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-');
}

/** Search box that waits for a short pause in typing, then reports the text. */
export function SearchBox({ label, onSearch }) {
  const [text, setText] = useState('');
  useEffect(() => {
    const timer = setTimeout(() => onSearch(text.trim()), 300);
    return () => clearTimeout(timer);
  }, [text]); // eslint-disable-line react-hooks/exhaustive-deps
  return <input type="search" className="search" aria-label={label} placeholder={label} value={text} onChange={(e) => setText(e.target.value)} />;
}

export function Chips({ items, value, onChange, label = 'Filter' }) {
  return (
    <div className="chips" role="group" aria-label={label}>
      {items.map(([key, text]) => (
        <button key={key} type="button" className="chip" aria-pressed={value === key} onClick={() => onChange(key)}>{text}</button>
      ))}
    </div>
  );
}

/** columns: [header, (row) => cell] */
export function Table({ columns, rows, loading, selected }) {
  return (
    <>
      <div className="scroll">
        <table>
          <thead><tr>{columns.map(([h], i) => <th key={i}>{h}</th>)}</tr></thead>
          <tbody>
            {(rows || []).map((row) => (
              <tr key={row.id} className={row.id === selected ? 'selected' : ''}>
                {columns.map(([h, cell], i) => <td key={i}>{cell(row)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {loading && !rows?.length && <Loader />}
      {!loading && !rows?.length && <div className="empty">Nothing here yet.</div>}
    </>
  );
}

export function Pager({ page, count, size, onChange }) {
  const pages = Math.max(1, Math.ceil((count || 0) / size));
  if (pages <= 1) return null;
  // the buttons are under the list: after a click, start again at the top of the page
  const go = (n) => { onChange(n); window.scrollTo(0, 0); };
  return (
    <nav className="pager" aria-label="Pages">
      <button type="button" className="btn" disabled={page <= 1} onClick={() => go(page - 1)}>‹ Previous</button>
      <span>Page {page} of {pages}</span>
      <button type="button" className="btn" disabled={page >= pages} onClick={() => go(page + 1)}>Next ›</button>
    </nav>
  );
}

export function ErrorBox({ message }) {
  return message ? <div className="banner error" role="alert">{message}</div> : null;
}

/** Side panel that scrolls into view and takes focus when opened. */
export function Panel({ title, onClose, children }) {
  const ref = useRef(null);
  useEffect(() => {
    ref.current?.focus({ preventScroll: true });
    ref.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }, [title]);
  return (
    <section className="card panel" ref={ref} tabIndex={-1} aria-label={title}>
      <div className="panel-head">
        <h2>{title}</h2>
        <button type="button" className="icon" onClick={onClose} aria-label="Close">✕</button>
      </div>
      {children}
    </section>
  );
}

/** Asks for a second click before deleting. */
export function DeleteButton({ onConfirm, disabled }) {
  const [armed, setArmed] = useState(false);
  return (
    <button type="button" className="btn danger" disabled={disabled} onBlur={() => setArmed(false)}
      onClick={() => { if (armed) { setArmed(false); onConfirm(); } else setArmed(true); }}>
      {armed ? 'Click again to delete' : 'Delete'}
    </button>
  );
}
