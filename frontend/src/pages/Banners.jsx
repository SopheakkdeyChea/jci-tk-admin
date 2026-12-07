import ResourcePage from '../components/ResourcePage.jsx';
import { formatDate, Pill } from '../components/ui.jsx';

const FIELDS = [
  { name: 'style', label: 'Style', type: 'select', options: [['photo', 'Full photo (wide team photo, about 1920 × 800 px)'], ['spotlight', 'Spotlight (blue banner with portraits on the left, text on the right)'], ['rings', 'Rings (blue banner with white rings, photo on the left, text on the right)']] },
  { name: 'image', label: 'Photo (Full photo: wide 1920 × 800 px · Spotlight: a portrait · Rings: a group or team photo, about 1200 × 900 px, up to 5 MB)', type: 'image' },
  { name: 'image2', label: 'Spotlight only: second portrait (optional)', type: 'image', removable: true },
  { name: 'image3', label: 'Spotlight only: third portrait (optional)', type: 'image', removable: true },
  { name: 'focus', label: 'On phones, keep this part of the photo', type: 'select', options: [['center', 'Centre'], ['left', 'Left'], ['right', 'Right']] },
  { name: 'title', label: 'Headline (English, optional)', wide: true },
  { name: 'title_kh', label: 'Headline (Khmer)', wide: true, lang: 'km' },
  { name: 'subtitle', label: 'Short text (English, optional)', wide: true },
  { name: 'subtitle_kh', label: 'Short text (Khmer)', wide: true, lang: 'km' },
  { name: 'button_text', label: 'Button text (English, optional)' },
  { name: 'button_text_kh', label: 'Button text (Khmer)', lang: 'km' },
  { name: 'button_link', label: 'Button link', wide: true, placeholder: '/join, /events or https://…' },
  { name: 'active', label: 'Show on website', type: 'boolean', labels: ['Yes', 'No'] },
  { name: 'order', label: 'Order (smaller comes first)', type: 'number' },
  { name: 'start_date', label: 'Show from (optional)', type: 'date' },
  { name: 'end_date', label: 'Show until (optional)', type: 'date' },
];

const when = (b) => {
  if (!b.start_date && !b.end_date) return 'Always';
  return `${b.start_date ? formatDate(b.start_date) : 'Now'} → ${b.end_date ? formatDate(b.end_date) : 'No end'}`;
};

export default function Banners() {
  return (
    <ResourcePage endpoint="/api/admin/banners/" noun="banner" searchable="Search banners" size={6}
      fields={FIELDS} defaults={{ active: true, focus: 'center', style: 'photo', order: 1 }}
      above={() => (
        <p className="hint">
          The home page slideshow shows up to 5 live banners, in order. With none live it shows the standard team photo. Spotlight and Rings use the headline, short text and button on the left, so fill those in.
        </p>
      )}
      columns={[
        ['Photo', (b) => (b.image ? <img className="thumb" src={b.image} alt="" /> : <span className="thumb blank" />)],
        ['Banner', (b) => <strong>{b.title || 'Photo only'}</strong>],
        ['Style', (b) => ({ spotlight: 'Spotlight', rings: 'Rings' }[b.style] || 'Full photo')],
        ['Shows', (b) => <span className="nowrap">{when(b)}</span>],
        ['Order', (b) => b.order],
        ['Status', (b) => <Pill value={b.state} />],
      ]} />
  );
}
