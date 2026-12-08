import ResourcePage from '../components/ResourcePage.jsx';
import { Pill } from '../components/ui.jsx';

const AREAS = ['Individual Development', 'Community Impact', 'Business & Entrepreneurship', 'International Cooperation', 'Business', 'Community', 'Training', 'International'];
const STATUSES = ['Ongoing', 'Planned', 'Completed', 'Not set'];

export default function Projects() {
  const fields = [
    { name: 'title', label: 'Title (English)', required: true, wide: true },
    { name: 'title_kh', label: 'Title (Khmer)', wide: true, lang: 'km' },
    { name: 'area', label: 'Area', type: 'select', options: AREAS },
    { name: 'status', label: 'Status', type: 'select', options: STATUSES },
    { name: 'year', label: 'Year or date (English)' },
    { name: 'year_kh', label: 'Year or date (Khmer)', lang: 'km' },
    { name: 'place', label: 'Place (English)' },
    { name: 'place_kh', label: 'Place (Khmer)', lang: 'km' },
    { name: 'short', label: 'Short description (English)', wide: true },
    { name: 'short_kh', label: 'Short description (Khmer)', wide: true, lang: 'km' },
    { name: 'body', label: 'Full description (English)', type: 'textarea' },
    { name: 'body_kh', label: 'Full description (Khmer)', type: 'textarea', lang: 'km' },
    { name: 'sample', label: 'Sample label', type: 'boolean', labels: ['Yes', 'No'] },
    { name: 'video_url', label: 'YouTube video link (shown on the page)', type: 'url', wide: true, placeholder: 'https://www.youtube.com/watch?v=…' },
    { name: 'link', label: 'Link', type: 'url', wide: true, placeholder: 'https://' },
    { name: 'image', label: 'Photo', type: 'image' },
  ];
  return (
    <ResourcePage endpoint="/api/admin/projects/" noun="project" statuses={STATUSES} searchable="Search projects"
      fields={fields} defaults={{ area: 'Community Impact', status: 'Planned', sample: false }}
      columns={[
        ['Photo', (p) => (p.image ? <img className="thumb" src={p.image} alt="" /> : <span className="thumb blank" />)],
        ['Project', (p) => <strong>{p.title}</strong>],
        ['Area', (p) => p.area],
        ['Status', (p) => <Pill value={p.status} />],
      ]} />
  );
}
