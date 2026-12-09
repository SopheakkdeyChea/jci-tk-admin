import { Link } from 'react-router-dom';
import useLoad from '../api/useLoad.js';
import Icon from '../components/icons.jsx';
import { ErrorBox, formatDate, Pill, Table } from '../components/ui.jsx';
import Loader from '../components/Loader.jsx';

const ICONS = { applications: 'applications', events: 'events', registrations: 'registrations', enquiries: 'enquiries', members: 'members', fees: 'fees' };

export default function Dashboard() {
  const { data, error, loading } = useLoad('/api/admin/dashboard/');
  if (loading && !data) return <Loader />;
  if (!data) return <ErrorBox message={error} />;

  return (
    <>
      <div className="stats">
        {data.stats.map((s) => (
          <Link key={s.key} to={s.link} className="card stat">
            <span className={`stat-icon tone-${s.key}`}><Icon name={ICONS[s.key] || 'dashboard'} size={22} /></span>
            <span className="stat-label">{s.label}</span>
            <span className="stat-value">{s.value}</span>
            <span className="stat-note">Open →</span>
          </Link>
        ))}
      </div>
      <div className="split">
        {data.applications && (
          <div className="card list">
            <h2>Latest membership applications</h2>
            <Table rows={data.applications} columns={[
              ['Name', (a) => a.full_name],
              ['Applied', (a) => <span className="nowrap">{formatDate(a.created_at)}</span>],
              ['Status', (a) => <Pill value={a.status} />],
              ['', (a) => <Link className="btn small" to={`/applications?open=${a.id}`}>Review</Link>],
            ]} />
          </div>
        )}
        <div className="stack">
          <div className="card">
            <h2>To do</h2>
            {data.todos.length === 0 && <div className="empty">All done.</div>}
            {data.todos.map((t) => (
              <Link key={t.text} to={t.link} className="todo"><span>{t.text}</span><span aria-hidden="true">›</span></Link>
            ))}
          </div>
          {data.next_events && (
            <div className="card">
              <h2>Next events</h2>
              {data.next_events.length === 0 && <div className="empty">No upcoming events.</div>}
              {data.next_events.map((e) => (
                <div key={e.id} className="next">
                  <div className="row"><strong>{e.title}</strong><span className="nowrap muted">{formatDate(e.date)}</span></div>
                  <div className="row muted"><span>{e.registered} / {e.capacity} registered</span></div>
                  <div className="bar"><div style={{ width: `${Math.min(100, (e.registered / (e.capacity || 1)) * 100)}%` }} /></div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </>
  );
}
