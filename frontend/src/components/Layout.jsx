import { useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import Icon from './icons.jsx';
import { useTheme } from './theme.js';

const SITE = import.meta.env.VITE_PUBLIC_SITE_URL || 'http://localhost:5173';

export default function Layout({ items, badges, user, toast, onDismiss, onSignOut, children }) {
  const [open, setOpen] = useState(false);
  const [theme, toggleTheme] = useTheme();
  const { pathname } = useLocation();
  const page = items.find((n) => n.path === pathname) || items[0];
  const initials = (user.name || '?').split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase();

  useEffect(() => {
    setOpen(false);
    document.title = `${page.label} · JCI Toul Kork`;
  }, [pathname, page.label]);

  return (
    <div className="shell">
      <aside className={open ? 'side open' : 'side'}>
        <div className="side-head">
          <span className="logo-chip"><img src="/logo.png" alt="JCI Toul Kork" className="logo" /></span>
          <button type="button" className="menu" aria-expanded={open} aria-label="Menu" onClick={() => setOpen(!open)}>
            <Icon name="menu" />
          </button>
        </div>
        <nav aria-label="Main">
          {items.map((n) => (
            <NavLink key={n.path} to={n.path} end className="nav">
              <Icon name={n.icon} />
              <span className="nav-label">{n.label}</span>
              {badges[n.badge] > 0 && <span className="badge">{badges[n.badge]}</span>}
            </NavLink>
          ))}
        </nav>
        <div className="who">
          <span className="avatar" aria-hidden="true">{initials}</span>
          <span className="who-text">
            <strong>{user.name}</strong>
            <span>{user.role}</span>
          </span>
          <button type="button" className="who-out" onClick={onSignOut} aria-label="Sign out" title="Sign out">
            <Icon name="logout" size={18} />
          </button>
        </div>
      </aside>
      <main>
        <header className="top">
          <div>
            <h1>{page.label}</h1>
            <p>{page.subtitle}</p>
          </div>
          <div className="top-tools">
            <button type="button" className="tool" onClick={toggleTheme} aria-pressed={theme === 'dark'}
              aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'} title={theme === 'dark' ? 'Light mode' : 'Dark mode'}>
              <Icon name={theme === 'dark' ? 'sun' : 'moon'} size={18} />
            </button>
            <a className="btn" href={SITE} target="_blank" rel="noreferrer">View website <Icon name="external" size={16} /></a>
          </div>
        </header>
        {toast && (
          <div className={toast.isError ? 'banner error' : 'banner ok'} role={toast.isError ? 'alert' : 'status'}>
            <span>{toast.text}</span>
            <button type="button" className="icon" aria-label="Dismiss" onClick={onDismiss}>✕</button>
          </div>
        )}
        {children}
      </main>
    </div>
  );
}
