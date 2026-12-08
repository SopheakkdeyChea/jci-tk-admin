import { useEffect, useState } from 'react';

const KEY = 'jci-admin-theme';

function read() {
  try {
    return localStorage.getItem(KEY) === 'dark' ? 'dark' : 'light';
  } catch {
    return 'light';
  }
}

/** Light or dark screens. The choice is remembered in this browser. */
export function useTheme() {
  const [theme, setTheme] = useState(read);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    // the colour of the phone's top bar follows the header
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'dark' ? '#07101F' : '#0C1D3C');
    try {
      localStorage.setItem(KEY, theme);
    } catch {
      // private browsing: the choice is simply not remembered
    }
  }, [theme]);
  return [theme, () => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))];
}
