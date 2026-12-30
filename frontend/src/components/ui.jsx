import { useCallback, useEffect, useState } from 'react';

export function useLoad(fn, deps = []) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(fn, deps);
  const reload = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setData(await run());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [run]);
  useEffect(() => {
    reload();
  }, [reload]);
  return { data, error, loading, reload, setData };
}

export function Alert({ type = 'error', children }) {
  if (!children) return null;
  return <div className={`alert ${type}`}>{children}</div>;
}

export function Loading({ loading, error, children }) {
  if (loading) return <p className="muted">Loading…</p>;
  if (error) return <Alert>{error}</Alert>;
  return children;
}

export function Badge({ value }) {
  const cls = { APPROVED: 'ok', APPROVED_BY_HEADMASTER: 'warn', PENDING: 'warn', REJECTED: 'bad', DENIED: 'bad' }[value] || '';
  return <span className={`badge ${cls}`}>{String(value).replaceAll('_', ' ')}</span>;
}

export function Img({ src, alt = '', className = '', fallback = null }) {
  if (!src) return fallback;
  return <img src={src} alt={alt} className={className} loading="lazy" />;
}

export function Avatar({ src, name }) {
  if (src) return <img className="avatar" src={src} alt={name} />;
  return <div className="avatar ph">{(name || '?').trim().charAt(0).toUpperCase()}</div>;
}

export function Empty({ children = 'Nothing to show yet.' }) {
  return <p className="muted empty">{children}</p>;
}
