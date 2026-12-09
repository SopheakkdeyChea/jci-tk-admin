import { useMemo, useState } from 'react';
import 'flag-icons/css/flag-icons.min.css';
import useLoad from '../api/useLoad.js';
import Icon from '../components/icons.jsx';
import { Chips, ErrorBox, formatDate, Table } from '../components/ui.jsx';
import Loader from '../components/Loader.jsx';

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

const CONTINENTS = { AF: 'Africa', AN: 'Antarctica', AS: 'Asia', EU: 'Europe', NA: 'North America', OC: 'Oceania', SA: 'South America' };
const languageNames = (() => { try { return new Intl.DisplayNames(['en'], { type: 'language' }); } catch { return null; } })();
const SCREENS = { '0-399': 'Small phone (under 400 px)', '400-767': 'Phone (400 to 767 px)', '768-1199': 'Tablet or small laptop (768 to 1199 px)', '1200+': 'Desktop (1200 px and up)' };
const CLICKS = {
  'become-member': 'Become a member link', 'become-sponsor': 'Become a sponsor link', phone: 'Phone number', email: 'Email address',
  facebook: 'Facebook link', instagram: 'Instagram link', youtube: 'YouTube link', tiktok: 'TikTok link', telegram: 'Telegram link',
  'other-link': 'Other outside link', 'form-join': 'Membership form sent', 'form-sponsor': 'Sponsor form sent', 'form-register': 'Event registration sent',
};
const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);

/** A place saved as "Phnom Penh, KH" shows its name and the country's flag. */
function Place({ label }) {
  const match = /^(.*), ([A-Z]{2})$/.exec(label);
  return match ? <><Flag code={match[2]} /><span>{match[1]}</span></> : <span>{label}</span>;
}

// kind, title, what one count means, how to draw the label
const CARDS = {
  where: [
    ['city', 'Cities', 'Visits', (l) => <Place label={l} />],
    ['region', 'Regions', 'Visits', (l) => <Place label={l} />],
    ['continent', 'Continents', 'Visits', (l) => CONTINENTS[l] || l],
    ['timezone', 'Time zones', 'Visits', (l) => l.replace(/_/g, ' ')],
    ['network', 'Internet providers', 'Visits', (l) => l],
  ],
  devices: [
    ['device', 'Device type', 'Visits', (l) => capital(l)],
    ['browser', 'Browsers', 'Visits', (l) => l],
    ['system', 'Operating systems', 'Visits', (l) => l],
    ['screen', 'Screen sizes', 'Visits', (l) => SCREENS[l] || l],
    ['language', 'Browser language', 'Visits', (l) => languageNames?.of(l) || l],
  ],
  behaviour: [
    ['visitor', 'New or returning', 'Visits', (l) => l],
    ['source', 'Where visitors came from', 'Visits', (l) => l],
    ['page', 'Pages viewed', 'Page views', (l) => (l === '/' ? 'Home (/)' : l)],
    ['time', 'Time on the website', 'Visits measured', (l) => l],
    ['click', 'Buttons and links clicked', 'Clicks', (l) => CLICKS[l] || l],
  ],
};
const SECTIONS = [['where', 'Where from'], ['devices', 'Devices'], ['behaviour', 'What they do']];

function RankCard({ title, unit, group, draw }) {
  const items = group?.items || [];
  const top = Math.max(1, ...items.map((i) => i.count));
  return (
    <div className="card rank-card">
      <h2>{title}</h2>
      {items.length === 0 ? <div className="empty">Nothing recorded yet.</div> : (
        <ol className="rank">
          {items.map((item) => (
            <li key={item.label}>
              <div className="rank-row">
                <span className="rank-label">{draw(item.label)}</span>
                <span className="rank-count">{number(item.count)} <small>{item.share}%</small></span>
              </div>
              <span className="meter"><i style={{ width: `${Math.max((item.count * 100) / top, 2)}%` }} /></span>
            </li>
          ))}
        </ol>
      )}
      {items.length > 0 && <p className="hint">{unit}: {number(group.total)} in total</p>}
    </div>
  );
}

function Details({ details }) {
  const [section, setSection] = useState('where');
  return (
    <>
      <h2 className="subhead">Visitor details</h2>
      <div className="toolbar"><Chips items={SECTIONS} value={section} onChange={setSection} label="Details" /></div>
      <div className="detail-grid">
        {CARDS[section].map(([kind, title, unit, draw]) => (
          <RankCard key={kind} title={title} unit={unit} group={details?.[kind]} draw={draw} />
        ))}
      </div>
      <p className="hint">These details are counted from the day this feature went live, so earlier visits only appear in the country list. Only totals are stored: no IP addresses, names or visitor IDs. Time on the website is measured until the visitor first leaves the page.</p>
    </>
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

  if (!data) return loading ? <Loader /> : <ErrorBox message={error} />;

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

      <Details details={data.details} />
    </>
  );
}
