import { useMemo, useState } from 'react';
import 'flag-icons/css/flag-icons.min.css';
import useLoad from '../api/useLoad.js';
import Icon from '../components/icons.jsx';
import { Chips, ErrorBox, formatDate, Table } from '../components/ui.jsx';

const PERIODS = [['7', '7 days'], ['30', '30 days'], ['90', '90 days'], ['365', '1 year']];
const UNKNOWN = 'ZZ';
const names = (() => { try { return new Intl.DisplayNames(['en'], { type: 'region' }); } catch { return null; } })();
const countryName = (code) => (code === UNKNOWN ? 'Unknown' : (names?.of(code) || code));
const number = (n) => Number(n || 0).toLocaleString('en-US');

function Flag({ code }) {
  if (code === UNKNOWN) return <span className="flag flag-unknown" title="Unknown"><Icon name="globe" size={16} /></span>;
  return <span className={`flag fi fi-${code.toLowerCase()}`} title={countryName(code)} role="img" aria-label={countryName(code)} />;
}

function Trend({ total, previous }) {
  if (!previous) return <span className="stat-note muted">No earlier visits to compare</span>;
  const change = Math.round(((total - previous) * 100) / previous);
  return <span className={`stat-note ${change < 0 ? 'down' : 'up'}`}>{change > 0 ? '+' : ''}{change}% vs the period before</span>;
}

/** Visits per day as small bars. */
function DailyBars({ daily }) {
  const max = Math.max(1, ...daily.map((d) => d.count));
  const step = Math.ceil(daily.length / 90); // keep the bars readable for a whole year
  const shown = useMemo(() => {
    if (step === 1) return daily;
    const out = [];
    for (let i = 0; i < daily.length; i += step) {
      const part = daily.slice(i, i + step);
      out.push({ date: part[0].date, count: part.reduce((s, d) => s + d.count, 0) });
    }
    return out;
  }, [daily, step]);
  const top = Math.max(1, ...shown.map((d) => d.count));
  return (
    <div className="bars" role="img" aria-label={`Visits per day, busiest day ${max}`}>
      {shown.map((d) => (
        <span key={d.date} className="bar" style={{ height: `${Math.max(d.count ? 6 : 2, (d.count * 100) / top)}%` }}
          title={`${formatDate(d.date)}${step > 1 ? ' and after' : ''}: ${number(d.count)}`} />
      ))}
    </div>
  );
}

export default function Visitors() {
  const [days, setDays] = useState('30');
  const { data, error, loading } = useLoad(`/api/admin/visitors/?days=${days}`);
  const [query, setQuery] = useState('');

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (data?.countries || []).map((c) => ({ ...c, id: c.code })).filter((c) => !q || countryName(c.code).toLowerCase().includes(q) || c.code.toLowerCase() === q);
  }, [data, query]);

  if (!data) return loading ? <div className="empty">Loading…</div> : <ErrorBox message={error} />;

  const top = data.countries.find((c) => c.code !== UNKNOWN);
  return (
    <>
      <div className="toolbar">
        <Chips items={PERIODS} value={days} onChange={setDays} label="Period" />
        <input className="search" type="search" placeholder="Search country" aria-label="Search country" value={query} onChange={(e) => setQuery(e.target.value)} />
      </div>

      <div className="stats">
        <div className="card stat"><span className="stat-label">Visits</span><span className="stat-value">{number(data.total)}</span><Trend total={data.total} previous={data.previous_total} /></div>
        <div className="card stat"><span className="stat-label">Countries</span><span className="stat-value">{data.country_count}</span></div>
        <div className="card stat">
          <span className="stat-label">Top country</span>
          <span className="stat-value stat-top">{top ? <><Flag code={top.code} /><span>{countryName(top.code)}</span></> : '—'}</span>
          {top && <span className="stat-note muted">{top.share}% of visits</span>}
        </div>
      </div>

      <div className="card">
        <h2>Visits per day</h2>
        {data.total === 0 ? <div className="empty">No visits recorded in this period yet.</div> : <DailyBars daily={data.daily} />}
      </div>

      <div className="card list">
        <h2>Visits by country</h2>
        {data.total === 0 ? (
          <div className="empty">Visits appear here once the website starts sending them.</div>
        ) : (
          <Table rows={rows} columns={[
            ['Country', (c) => <span className="country"><Flag code={c.code} /><strong>{countryName(c.code)}</strong></span>],
            ['Visits', (c) => <span className="nowrap">{number(c.count)}</span>],
            ['Share', (c) => (
              <span className="share"><span className="meter"><i style={{ width: `${Math.max(c.share, 1.5)}%` }} /></span><span className="nowrap">{c.share}%</span></span>
            )],
          ]} />
        )}
        <p className="hint">Each visit is counted once per browser session. Only the country and the date are stored, with no IP addresses.</p>
      </div>
    </>
  );
}
