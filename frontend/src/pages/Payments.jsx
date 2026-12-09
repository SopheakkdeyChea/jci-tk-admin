import useLoad from '../api/useLoad.js';
import ResourcePage from '../components/ResourcePage.jsx';
import { formatDate, money, Pill, today } from '../components/ui.jsx';
import Loader from '../components/Loader.jsx';

const KINDS = ['Membership fee', 'Event fee', 'Donation'];
const METHODS = ['KHQR', 'Cash', 'Bank transfer'];
const STATUSES = ['Paid', 'Pending'];

export default function Payments() {
  const members = useLoad('/api/admin/payments/member-options/');
  const publicSettings = useLoad('/api/admin/payments/defaults/');

  if (!members.data || publicSettings.loading) return (members.error ? <div className="empty">{members.error}</div> : <Loader />);

  const fields = [
    { name: 'member', label: 'Member', type: 'select', required: true, wide: true, options: [['', 'Choose…'], ...members.data.map((m) => [m.id, m.name])] },
    { name: 'kind', label: 'For', type: 'select', options: KINDS },
    { name: 'amount', label: 'Amount (USD)', type: 'number', step: '0.01', required: true },
    { name: 'date', label: 'Date', type: 'date', required: true },
    { name: 'method', label: 'Method', type: 'select', options: METHODS },
    { name: 'status', label: 'Status', type: 'select', options: STATUSES },
  ];

  return (
    <ResourcePage endpoint="/api/admin/payments/" noun="payment" statuses={STATUSES} searchable="Search member" exportName="payments.csv"
      fields={fields}
      defaults={{ kind: 'Membership fee', amount: publicSettings.data?.membership_fee ?? '', date: today(), method: 'KHQR', status: 'Paid' }}
      above={(data) => (
        <div className="stats">
          <div className="card stat"><span className="stat-label">Received</span><span className="stat-value">{money(data?.totals?.received)}</span></div>
          <div className="card stat"><span className="stat-label">Waiting to be paid</span><span className="stat-value">{money(data?.totals?.waiting)}</span></div>
          <div className="card stat"><span className="stat-label">Payments waiting</span><span className="stat-value">{data?.counts?.Pending ?? 0}</span></div>
        </div>
      )}
      rowActions={(p, act) => p.status === 'Pending' && (
        <button type="button" className="btn small" onClick={() => act(`/api/admin/payments/${p.id}/mark-paid/`, 'Marked as paid.')}>Mark paid</button>
      )}
      columns={[
        ['Date', (p) => <span className="nowrap">{formatDate(p.date)}</span>],
        ['Member', (p) => <strong>{p.member_name}</strong>],
        ['For', (p) => p.kind],
        ['Amount', (p) => money(p.amount)],
        ['Method', (p) => p.method],
        ['Status', (p) => <Pill value={p.status} />],
      ]} />
  );
}
