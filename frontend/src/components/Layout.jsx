import { useEffect, useRef, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import Icon from './icons.jsx';
import ProfileDialog from './ProfileDialog.jsx';
import { NAV_GROUPS } from '../nav.js';
import { useTheme } from './theme.js';

const SITE = import.meta.env.VITE_PUBLIC_SITE_URL || 'http://localhost:5173';

export default function Layout({ items, badges, user, toast, onDismiss, onSignOut, children }) {
  const [open, setOpen] = useState(false);
  const [theme, toggleTheme] = useTheme();
  const [menu, setMenu] = useState(false);
  const [profile, setProfile] = useState(false);
  const meRef = useRef(null);
  const { pathname } = useLocation();
  const page = items.find((n) => n.path === pathname) || items[0];
  const initials = (user.name || '?').split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase();

  useEffect(() => {
    if (!menu) return undefined;
    const close = (e) => { if (e.type === 'keydown' ? e.key === 'Escape' : !meRef.current?.contains(e.target)) setMenu(false); };
    document.addEventListener('mousedown', close);
    document.addEventListener('keydown', close);
    return () => { document.removeEventListener('mousedown', close); document.removeEventListener('keydown', close); };
  }, [menu]);

  useEffect(() => {
    setOpen(false);
    setMenu(false);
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
          {NAV_GROUPS.map((group) => {
            const inGroup = items.filter((n) => n.group === group);
            if (!inGroup.length) return null; // nothing here this person may open: no heading either
            return (
              <div key={group} className="nav-group" role="group" aria-labelledby={`nav-${group}`}>
                <div className="nav-title" id={`nav-${group}`}>{group}</div>
                {inGroup.map((n) => (
                  <NavLink key={n.path} to={n.path} end className="nav">
                    <Icon name={n.icon} />
                    <span className="nav-label">{n.label}</span>
                    {badges[n.badge] > 0 && <span className="badge">{badges[n.badge]}</span>}
                  </NavLink>
                ))}
              </div>
            );
          })}
        </nav>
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
            <div className="me" ref={meRef}>
              <button type="button" className="me-pill" aria-haspopup="menu" aria-expanded={menu} onClick={() => setMenu(!menu)}>
                <span className="avatar" aria-hidden="true">{user.photo ? <img src={user.photo} alt="" /> : initials}</span>
                <strong>{user.name}</strong>
                <svg className="me-caret" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg>
              </button>
              {menu && (
                <div className="me-menu" role="menu">
                  <div className="me-role">{user.role}</div>
                  <button type="button" role="menuitem" onClick={() => { setMenu(false); setProfile(true); }}><Icon name="users" size={16} /> My profile</button>
                  <button type="button" role="menuitem" onClick={onSignOut}><Icon name="logout" size={16} /> Log out</button>
                </div>
              )}
            </div>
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
      {profile && <ProfileDialog user={user} onClose={() => setProfile(false)} />}
    </div>
  );
}
