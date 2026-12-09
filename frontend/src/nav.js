// group: the heading it sits under in the menu (see NAV_GROUPS).
// area: which permission is needed. "admin" = Administrator only. null = everyone.
export const NAV_GROUPS = ['Overview', 'Website', 'Events', 'Community', 'Administration'];

export const NAV = [
  // Overview
  { group: 'Overview', path: '/', icon: 'dashboard', label: 'Dashboard', area: null, subtitle: 'An overview of what needs attention' },
  // Website
  { group: 'Website', path: '/banners', icon: 'banners', label: 'Banners', area: 'content', subtitle: 'The slideshow at the top of the home page' },
  { group: 'Website', path: '/about', icon: 'applications', label: 'About us', area: 'content', subtitle: 'The text, photo and timeline of the About page' },
  { group: 'Website', path: '/board', icon: 'board', label: 'Board years', area: 'content', subtitle: 'The board members for each year' },
  { group: 'Website', path: '/president-message', icon: 'message', label: 'President’s message', area: 'content', subtitle: 'Shown at the top of the Board page' },
  { group: 'Website', path: '/stories', icon: 'enquiries', label: 'Member stories', area: 'content', subtitle: 'Short quotes shown on the home page' },
  { group: 'Website', path: '/projects', icon: 'projects', label: 'Projects', area: 'content', subtitle: 'Projects shown on the website' },
  { group: 'Website', path: '/news', icon: 'news', label: 'News', area: 'content', subtitle: 'News and media coverage' },
  // Events
  { group: 'Events', path: '/events', icon: 'events', label: 'Events', area: 'events', subtitle: 'Add events and set the number of seats' },
  { group: 'Events', path: '/registrations', icon: 'registrations', label: 'Registrations', area: 'events', badge: 'registrations', subtitle: 'People who signed up for events' },
  // Community
  { group: 'Community', path: '/members', icon: 'members', label: 'Members', area: 'members', subtitle: 'The member directory' },
  { group: 'Community', path: '/applications', icon: 'applications', label: 'Applications', area: 'members', badge: 'applications', subtitle: 'Membership applications from the website' },
  { group: 'Community', path: '/payments', icon: 'payments', label: 'Payments', area: 'payments', subtitle: 'A record of fees received... No online payment is taken here.' },
  { group: 'Community', path: '/sponsors', icon: 'sponsors', label: 'Sponsors', area: 'sponsors', badge: 'sponsors', subtitle: 'Sponsor logos and new enquiries' },
  { group: 'Community', path: '/messages', icon: 'mail', label: 'Messages', area: 'content', badge: 'messages', subtitle: 'Messages sent from the Contact page' },
  // Administration
  { group: 'Administration', path: '/visitors', icon: 'globe', label: 'Visitors', area: 'admin', subtitle: 'Which countries visit the website' },
  { group: 'Administration', path: '/users', icon: 'users', label: 'Users & roles', area: 'admin', subtitle: 'Who can sign in and what they can manage' },
  { group: 'Administration', path: '/settings', icon: 'settings', label: 'Settings', area: 'admin', subtitle: 'Details used across the website' },
];

export const allowed = (user, area) => !area || user.role === 'Administrator' || user.areas.includes(area);
