import { createContext, useContext } from 'react';

/** { user, notify(message, isError), refreshBadges() } */
export const AppContext = createContext(null);
export const useApp = () => useContext(AppContext);
