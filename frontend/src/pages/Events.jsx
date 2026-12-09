import { Link } from 'react-router-dom';
import EventPhotos from '../components/EventPhotos.jsx';
import ResourcePage from '../components/ResourcePage.jsx';
import { formatDate, money, Pill } from '../components/ui.jsx';

const CATEGORIES = ['Training', 'Members', 'Community', 'Business', 'International'];

const FIELDS = [
  { name: 'title', label: 'Title (English)', required: true, wide: true },
  { name: 'title_kh', label: 'Title (Khmer)', wide: true, lang: 'km' },
  { name: 'date', label: 'Date', type: 'date', required: true },
  { name: 'time', label: 'Start time', type: 'time' },
  { name: 'venue', label: 'Venue (English)', wide: true },
  { name: 'venue_kh', label: 'Venue (Khmer)', wide: true, lang: 'km' },
  { name: 'category', label: 'Category', type: 'select', options: CATEGORIES },
  { name: 'description', label: 'What the event is about (English)', type: 'textarea', rows: 4, wide: true },
  { name: 'description_kh', label: 'What the event is about (Khmer)', type: 'textarea', rows: 4, wide: true, lang: 'km' },
  { name: 'capacity', label: 'Seats', type: 'number', required: true },
  { name: 'ticket_price', label: 'Ticket price in USD (leave empty for a free event)', type: 'number', step: '0.01', min: '0', placeholder: 'Free' },
  { name: 'status', label: 'Status', type: 'select', options: ['Draft', 'Published'] },
  { name: 'sample', label: 'Sample label', type: 'boolean', labels: ['Yes', 'No'] },
  { name: 'map_url', label: 'Map link (Google Maps; leave empty to search the venue name)', type: 'url', wide: true, placeholder: 'https://maps.app.goo.gl/…' },
  { name: 'video_url', label: 'YouTube video link (shown on the page)', type: 'url', wide: true, placeholder: 'https://www.youtube.com/watch?v=…' },
  { name: 'link', label: 'News link (shown on past events)', type: 'url', wide: true, placeholder: 'https://' },
  { name: 'image', label: 'Event photo', type: 'image', removable: true },
];

export default function Events() {
  return (
    <ResourcePage endpoint="/api/admin/events/" noun="event" statuses={['Published', 'Draft']} searchable="Search events"
      fields={FIELDS} recordExtra={(event) => <EventPhotos event={event} />} defaults={{ time: '08:30', category: 'Training', capacity: 30, status: 'Draft', sample: false }}
      columns={[
        ['Photo', (e) => (e.image ? <img className="thumb" src={e.image} alt="" /> : <span className="thumb blank" />)],
        ['Date', (e) => <span className="nowrap">{formatDate(e.date)}</span>],
        ['Event', (e) => <strong>{e.title}</strong>],
        ['Category', (e) => e.category],
        ['Price', (e) => (Number(e.ticket_price) > 0 ? money(e.ticket_price) : 'Free')],
        ['Registered', (e) => <Link className="nowrap" to={`/registrations?event=${e.id}`}>{e.registered} / {e.capacity}</Link>],
        ['Status', (e) => <Pill value={e.status} />],
      ]} />
  );
}
