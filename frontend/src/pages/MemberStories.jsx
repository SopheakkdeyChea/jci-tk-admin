import ResourcePage from '../components/ResourcePage.jsx';
import { Pill } from '../components/ui.jsx';

const FIELDS = [
  { name: 'name', label: 'Name (English)', required: true },
  { name: 'name_kh', label: 'Name (Khmer)', lang: 'km' },
  { name: 'detail', label: 'Line under the name (English)', placeholder: 'Member since 2024 · Business', wide: true },
  { name: 'detail_kh', label: 'Line under the name (Khmer)', lang: 'km', wide: true },
  { name: 'quote', label: 'Quote (English)', type: 'textarea', rows: 4, required: true, maxLength: 400, wide: true },
  { name: 'quote_kh', label: 'Quote (Khmer)', type: 'textarea', rows: 4, lang: 'km', maxLength: 400, wide: true },
  { name: 'photo', label: 'Photo (square works best)', type: 'image' },
  { name: 'shown', label: 'On website', type: 'boolean' },
];

export default function MemberStories() {
  return (
    <ResourcePage endpoint="/api/admin/member-stories/" noun="story" searchable="Search stories"
      fields={FIELDS} defaults={{ shown: true }}
      columns={[
        ['Photo', (s) => (s.photo ? <img className="thumb" src={s.photo} alt="" /> : <span className="thumb blank" />)],
        ['Name', (s) => <strong>{s.name}</strong>],
        ['Quote', (s) => <span>{s.quote.length > 70 ? `${s.quote.slice(0, 70)}…` : s.quote}</span>],
        ['On website', (s) => <Pill value={s.shown ? 'Shown' : 'Hidden'} />],
      ]} />
  );
}
