/**
 * The loading screen from the design preview: the logo inside a blue and yellow ring.
 * `page` covers the whole window (opening the admin); the default fills the space where content will appear.
 */
export default function Loader({ page = false }) {
  return (
    <div className={page ? 'loader page' : 'loader'} role="status">
      <div className="loadring">
        <div className="spinner" aria-hidden="true" />
        <img src="/logo.png" alt="JCI Toul Kork" />
      </div>
      <div>Loading…</div>
    </div>
  );
}
