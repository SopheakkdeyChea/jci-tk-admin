import { lazy, Suspense, useCallback, useEffect, useState } from 'react';
import { Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import { api, hasSession, logout, setOnExpired } from './api/client.js';
import Layout from './components/Layout.jsx';
import { AppContext } from './context.js';
import { allowed, NAV } from './nav.js';
import About from './pages/About.jsx';
import Applications from './pages/Applications.jsx';
import Banners from './pages/Banners.jsx';
import Board from './pages/Board.jsx';
import Dashboard from './pages/Dashboard.jsx';
import Events from './pages/Events.jsx';
import Login from './pages/Login.jsx';
import Members from './pages/Members.jsx';
import News from './pages/News.jsx';
import Payments from './pages/Payments.jsx';
import President from './pages/President.jsx';
import Projects from './pages/Projects.jsx';
import Registrations from './pages/Registrations.jsx';
import SetPassword from './pages/SetPassword.jsx';
import Settings from './pages/Settings.jsx';
import Sponsors from './pages/Sponsors.jsx';
import MemberStories from './pages/MemberStories.jsx';
import Messages from './pages/Messages.jsx';
import Users from './pages/Users.jsx';
const Visitors = lazy(() => import('./pages/Visitors.jsx')); // loads the flag images' stylesheet only when opened

const PAGES = {
  '/': Dashboard, '/president-message': President, '/board': Board, '/banners': Banners, '/about': About, '/events': Events, '/registrations': Registrations,
  '/projects': Projects, '/news': News, '/sponsors': Sponsors, '/stories': MemberStories, '/messages': Messages, '/members': Members, '/applications': Applications,
  '/payments': Payments, '/visitors': Visitors, '/users': Users, '/settings': Settings,
};

export default function App() {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(hasSession());
  const [problem, setProblem] = useState('');
  const [toast, setToast] = useState(null);
  const [badges, setBadges] = useState({});
  const navigate = useNavigate();
  const location = useLocation();

  const loadUser = useCallback(async () => {
    try {
      setUser(await api.get('/api/auth/me/'));
      setProblem('');
    } catch (e) {
      setUser(null);
      setProblem(e.status === 401 ? '' : e.message);
    } finally {
      setChecking(false);
    }
  }, []);

  const signOut = useCallback(() => {
    logout();
    setUser(null);
    setBadges({});
    navigate('/');
  }, [navigate]);

  useEffect(() => { setOnExpired(() => setUser(null)); }, []);
  useEffect(() => { if (hasSession()) loadUser(); }, [loadUser]);

  const refreshBadges = useCallback(() => {
    api.get('/api/admin/dashboard/').then((d) => setBadges(d.badges), () => {});
  }, []);
  useEffect(() => { if (user) refreshBadges(); }, [user, location.pathname, refreshBadges]);
  useEffect(() => { setToast(null); }, [location.pathname]);

  const notify = useCallback((text, isError = false) => setToast({ text, isError }), []);

  if (location.pathname.startsWith('/set-password/')) {
    return <Routes><Route path="/set-password/:uid/:token" element={<SetPassword onDone={signOut} />} /></Routes>;
  }
  if (checking) return <div className="empty">Loading…</div>;
  if (!user) return <Login onSignedIn={loadUser} problem={problem} />;

  const items = NAV.filter((n) => allowed(user, n.area));
  return (
    <AppContext.Provider value={{ user, notify, refreshBadges, reloadUser: loadUser }}>
      <Layout items={items} badges={badges} user={user} toast={toast} onDismiss={() => setToast(null)} onSignOut={signOut}>
        <Routes>
          {items.map(({ path }) => {
            const Page = PAGES[path];
            return <Route key={path} path={path} element={<Suspense fallback={<div className="empty">Loading…</div>}><Page key={location.search} /></Suspense>} />;
          })}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Layout>
    </AppContext.Provider>
  );
}
