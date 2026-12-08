// area: which permission is needed. "admin" = Administrator only. null = everyone.
export const NAV = [
  { path: '/', icon: 'dashboard', label: 'Dashboard', area: null, subtitle: 'An overview of what needs attention' },
  { path: '/president-message', icon: 'message', label: 'President’s message', area: 'content', subtitle: 'Shown at the top of the Board page' },
  { path: '/board', icon: 'board', label: 'Board years', area: 'content', subtitle: 'The board members for each year' },
  { path: '/banners', icon: 'banners', label: 'Banners', area: 'content', subtitle: 'The slideshow at the top of the home page' },
  { path: '/about', icon: 'message', label: 'About us', area: 'content', subtitle: 'The text, photo and timeline of the About page' },
  { path: '/stories', icon: 'members', label: 'Member stories', area: 'content', subtitle: 'Short quotes shown on the home page' },
  { path: '/events', icon: 'events', label: 'Events', area: 'events', subtitle: 'Add events and set the number of seats' },
  { path: '/registrations', icon: 'registrations', label: 'Registrations', area: 'events', badge: 'registrations', subtitle: 'People who signed up for events' },
  { path: '/projects', icon: 'projects', label: 'Projects', area: 'content', subtitle: 'Projects shown on the website' },
  { path: '/news', icon: 'news', label: 'News', area: 'content', subtitle: 'News and media coverage' },
  { path: '/messages', icon: 'message', label: 'Messages', area: 'content', badge: 'messages', subtitle: 'Messages sent from the Contact page' },
  { path: '/sponsors', icon: 'sponsors', label: 'Sponsors', area: 'sponsors', badge: 'sponsors', subtitle: 'Sponsor logos and new enquiries' },
  { path: '/members', icon: 'members', label: 'Members', area: 'members', subtitle: 'The member directory' },
  { path: '/applications', icon: 'applications', label: 'Applications', area: 'members', badge: 'applications', subtitle: 'Membership applications from the website' },
  { path: '/payments', icon: 'payments', label: 'Payments', area: 'payments', subtitle: 'A record of fees received... No online payment is taken here.' },
  { path: '/visitors', icon: 'globe', label: 'Visitors', area: 'admin', subtitle: 'Which countries visit the website' },
  { path: '/users', icon: 'users', label: 'Users & roles', area: 'admin', subtitle: 'Who can sign in and what they can manage' },
  { path: '/settings', icon: 'settings', label: 'Settings', area: 'admin', subtitle: 'Details used across the website' },
];

export const allowed = (user, area) => !area || user.role === 'Administrator' || user.areas.includes(area);
