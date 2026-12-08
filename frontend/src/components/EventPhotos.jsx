import { useState } from 'react';
import { api } from '../api/client.js';
import useLoad from '../api/useLoad.js';
import { useApp } from '../context.js';
import { DeleteButton, ErrorBox } from './ui.jsx';

const MAX = 40; // the server's limit for one album

/** The album of one event: add several pictures at once, delete single ones. Shown on the website's Gallery. */
export default function EventPhotos({ event }) {
  const { notify } = useApp();
  const { data, error, reload } = useLoad(`/api/admin/event-photos/?event=${event.id}&page_size=50`);
  const [progress, setProgress] = useState(null); // null | { done, total }
  const photos = data?.results || [];

  async function add(e) {
    const files = [...e.target.files];
    e.target.value = '';
    if (!files.length) return;
    let added = 0;
    let failure = '';
    for (const file of files) {
      setProgress({ done: added, total: files.length });
      const form = new FormData();
      form.append('event', event.id);
      form.append('image', file);
      try {
        await api.post('/api/admin/event-photos/', form);
        added += 1;
      } catch (err) {
        failure = `${file.name}: ${err.message}`;
        break;
      }
    }
    setProgress(null);
    reload();
    if (failure) notify(added ? `${added} added. ${failure}` : failure, true);
    else notify(`${added} photo${added === 1 ? '' : 's'} added.`);
  }

  async function remove(photo) {
    try {
      await api.delete(`/api/admin/event-photos/${photo.id}/`);
      reload();
    } catch (err) {
      notify(err.message, true);
    }
  }

  return (
    <section className="album" aria-label="Event photos">
      <h3>Photos ({photos.length} of {MAX})</h3>
      <p className="hint">These show on the website's Gallery once the event is published. PNG, JPEG or WebP.</p>
      <ErrorBox message={error} />
      {photos.length > 0 && (
        <ul className="album-grid">
          {photos.map((photo) => (
            <li key={photo.id}>
              <a href={photo.image} target="_blank" rel="noreferrer"><img src={photo.image} alt="" loading="lazy" /></a>
              <DeleteButton disabled={Boolean(progress)} onConfirm={() => remove(photo)} />
            </li>
          ))}
        </ul>
      )}
      <label className={`btn${progress || photos.length >= MAX ? ' disabled' : ''}`}>
        {progress ? `Uploading ${progress.done + 1} of ${progress.total}…` : '+ Add photos'}
        <input type="file" accept="image/png,image/jpeg,image/webp" multiple hidden disabled={Boolean(progress) || photos.length >= MAX} onChange={add} />
      </label>
    </section>
  );
}
