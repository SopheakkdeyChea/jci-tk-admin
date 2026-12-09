// Simple line icons (24x24). Used by the menu, the top bar and the dashboard cards.
const PATHS = {
  dashboard: 'M4 13h6V4H4v9zm0 7h6v-5H4v5zm10 0h6v-9h-6v9zm0-16v5h6V4h-6z',
  message: 'M4 5h16v11H8l-4 4V5z',
  board: 'M16 11a3 3 0 100-6 3 3 0 000 6zM8 11a3 3 0 100-6 3 3 0 000 6zm0 2c-2.7 0-6 1.3-6 4v2h12v-2c0-2.7-3.3-4-6-4zm8 0c-.4 0-.8 0-1.2.1 1.2.9 2.200 2.100 2.200 3.900v2h5v-2c0-2.700-3.300-4-6-4z',
  banners: 'M3 5h18v10H3V5zm0 14h18M8 9l2.500 3 2-2.500L16 14H6l2-5z',
  events: 'M7 2v3M17 2v3M4 8h16M5 4h14a1 1 0 011 1v15a1 1 0 01-1 1H5a1 1 0 01-1-1V5a1 1 0 011-1z',
  registrations: 'M9 12l2 2 4-4M5 4h14a1 1 0 011 1v15a1 1 0 01-1 1H5a1 1 0 01-1-1V5a1 1 0 011-1z',
  projects: 'M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V7z',
  news: 'M5 4h11a1 1 0 011 1v15H6a2 2 0 01-2-2V5a1 1 0 011-1zm12 4h3v10a2 2 0 01-2 2M8 8h5M8 12h5M8 16h5',
  sponsors: 'M12 21s-8-5-8-11a4.500 4.500 0 018-2.800A4.500 4.500 0 0120 10c0 6-8 11-8 11z',
  members: 'M12 12a4 4 0 100-8 4 4 0 000 8zm-8 9a8 8 0 0116 0',
  applications: 'M6 3h9l4 4v14H6V3zm8 0v5h5M9 13h6M9 17h6',
  payments: 'M3 7h18v12H3V7zm0 4h18M7 15h3',
  users: 'M9 11a3.500 3.500 0 100-7 3.500 3.500 0 000 7zm-7 9a7 7 0 0114 0m1-9a3 3 0 100-6m1 15h5a6 6 0 00-5-6',
  settings: 'M12 15a3 3 0 100-6 3 3 0 000 6zm7.400-3a7.400 7.400 0 00-.1-1.200l2-1.600-2-3.400-2.400 1a7.600 7.600 0 00-2-1.200L14.500 3h-4l-.4 2.600a7.600 7.600 0 00-2 1.200l-2.400-1-2 3.400 2 1.600a7.400 7.400 0 000 2.400l-2 1.600 2 3.400 2.400-1a7.600 7.600 0 002 1.200l.4 2.600h4l.4-2.600a7.600 7.600 0 002-1.200l2.400 1 2-3.400-2-1.600c.1-.4.100-.8.100-1.200z',
  fees: 'M12 3v18M16 7.500C16 6 14.200 5 12 5S8 6 8 8s1.800 2.500 4 3 4 1 4 3-1.800 3-4 3-4-1-4-2.500',
  mail: 'M3 6h18v12H3V6zm0 1l9 6 9-6',
  enquiries: 'M4 5h16v12H8l-4 3V5z',
  sun: 'M12 16a4 4 0 100-8 4 4 0 000 8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.500 1.500M17.500 17.500L19 19M19 5l-1.500 1.500M6.500 17.500L5 19',
  moon: 'M20 14.500A8 8 0 019.500 4 8 8 0 1020 14.500z',
  external: 'M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 01-1 1H5a1 1 0 01-1-1V7a1 1 0 011-1h5',
  logout: 'M15 4h3a1 1 0 011 1v14a1 1 0 01-1 1h-3M10 8l-4 4 4 4M6 12h10',
  globe: 'M12 21a9 9 0 100-18 9 9 0 000 18zM3 12h18M12 3c2.500 2.500 3.800 5.500 3.800 9s-1.300 6.500-3.800 9c-2.500-2.500-3.800-5.500-3.800-9S9.500 5.500 12 3z',
  menu: 'M4 6h16M4 12h16M4 18h16',
};

export default function Icon({ name, size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name] || PATHS.dashboard} />
    </svg>
  );
}
