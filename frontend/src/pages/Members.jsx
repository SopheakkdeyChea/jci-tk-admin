import ResourcePage from '../components/ResourcePage.jsx';
import { formatDate, Pill, today } from '../components/ui.jsx';

const STATUSES = ['Active', 'Expired', 'Inactive'];
const FIELDS = [
  { name: 'name', label: 'Name (English)', required: true },
  { name: 'name_kh', label: 'Name (Khmer)', lang: 'km' },
  { name: 'phone', label: 'Phone', type: 'tel', required: true },
  { name: 'email', label: 'Email', type: 'email' },
  { name: 'dob', label: 'Date of birth', type: 'date' },
  { name: 'joined', label: 'Joined', type: 'date' },
  { name: 'occupation', label: 'Occupation' },
  { name: 'status', label: 'Status', type: 'select', options: STATUSES },
];

export default function Members() {
  return (
    <ResourcePage endpoint="/api/admin/members/" noun="member" size={10} statuses={STATUSES}
      searchable="Search name, phone or email" exportName="members.csv" fields={FIELDS} defaults={{ status: 'Active', joined: today() }}
      columns={[
        ['Name', (m) => <><strong>{m.name}</strong><div className="muted small-text">{m.email}</div></>],
        ['Phone', (m) => <span className="nowrap">{m.phone}</span>],
        ['Joined', (m) => <span className="nowrap">{formatDate(m.joined)}</span>],
        ['Status', (m) => <Pill value={m.status} />],
      ]} />
  );
}
