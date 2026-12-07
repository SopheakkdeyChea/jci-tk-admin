import { useCallback, useEffect, useState } from 'react';
import { api } from './client.js';

/** GET `path` (skip when null). Old answers are ignored when the path has changed. */
export default function useLoad(path) {
  const [state, setState] = useState({ data: null, error: '', loading: Boolean(path), path: null });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    if (!path) return undefined;
    let current = true;
    setState((s) => ({ ...s, loading: true, error: '' }));
    api.get(path).then(
      (data) => current && setState({ data, error: '', loading: false, path }),
      (e) => current && setState({ data: null, error: e.message, loading: false, path }),
    );
    return () => { current = false; };
  }, [path, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  return { ...state, reload };
}
