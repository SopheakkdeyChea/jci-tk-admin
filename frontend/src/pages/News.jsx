import ResourcePage from '../components/ResourcePage.jsx';
import { formatDate, Pill, today } from '../components/ui.jsx';

const FIELDS = [
  { name: 'title', label: 'Headline (English)', required: true, wide: true },
  { name: 'title_kh', label: 'Headline (Khmer)', wide: true, lang: 'km' },
  { name: 'date', label: 'Date', type: 'date', required: true },
  { name: 'status', label: 'Status', type: 'select', options: ['Draft', 'Published'] },
  { name: 'excerpt', label: 'Summary (English)', type: 'textarea', rows: 2 },
  { name: 'excerpt_kh', label: 'Summary (Khmer)', type: 'textarea', rows: 2, lang: 'km' },
  { name: 'body', label: 'Article (English)', type: 'textarea', rows: 6 },
  { name: 'body_kh', label: 'Article (Khmer)', type: 'textarea', rows: 6, lang: 'km' },
  { name: 'source', label: 'Source name (English)' },
  { name: 'source_kh', label: 'Source name (Khmer)', lang: 'km' },
  { name: 'video_url', label: 'YouTube video link (shown on the page)', type: 'url', wide: true, placeholder: 'https://www.youtube.com/watch?v=…' },
  { name: 'link', label: 'Source link', type: 'url', placeholder: 'https://' },
  { name: 'image', label: 'Photo', type: 'image' },
];

export default function News() {
  return (
    <ResourcePage endpoint="/api/admin/news/" noun="story" statuses={['Published', 'Draft']} searchable="Search news"
      fields={FIELDS} defaults={{ date: today(), status: 'Draft' }}
      columns={[
        ['Photo', (n) => (n.image ? <img className="thumb" src={n.image} alt="" /> : <span className="thumb blank" />)],
        ['Headline', (n) => <strong>{n.title}</strong>],
        ['Date', (n) => <span className="nowrap">{formatDate(n.date)}</span>],
        ['Status', (n) => <Pill value={n.status} />],
      ]} />
  );
}
