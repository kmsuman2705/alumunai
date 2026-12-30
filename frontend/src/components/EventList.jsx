import { useState } from 'react';
import { api, fmtDate } from '../api.js';
import { useAuth } from '../auth.jsx';
import { Alert, Empty, Img, Loading, useLoad } from './ui.jsx';

export default function EventList({ schoolId }) {
  const { user } = useAuth();
  const canRegister = user.role === 'STUDENT' || user.role === 'ALUMNI';
  const { data, error, loading, reload } = useLoad(() => api('/events', { params: { school_id: schoolId } }), [schoolId]);
  const [msg, setMsg] = useState('');

  const act = async (ev, method) => {
    setMsg('');
    try {
      await api(`/events/${ev.id}/register`, { method });
      reload();
    } catch (e) {
      setMsg(e.message);
    }
  };

  return (
    <Loading loading={loading} error={error}>
      <Alert>{msg}</Alert>
      {data && data.length === 0 && <Empty>No events yet.</Empty>}
      <div className="cards">
        {(data || []).map((ev) => {
          const past = new Date(ev.event_date) < new Date();
          const full = ev.registration_limit && ev.registration_count >= ev.registration_limit;
          return (
            <div className="item-card" key={ev.id}>
              <Img src={ev.banner_url} className="item-img" />
              <h3>{ev.title}</h3>
              <p className="muted small">
                {fmtDate(ev.event_date)} · {ev.venue || 'Venue TBA'} {ev.event_type && <>· {ev.event_type}</>}
              </p>
              <p className="pre">{ev.description}</p>
              <p className="small muted">
                Participants: {ev.registration_count}{ev.registration_limit ? ` / ${ev.registration_limit}` : ''}
                {ev.registration_deadline && <> · Register by {fmtDate(ev.registration_deadline)}</>}
              </p>
              {canRegister && (ev.is_registered ? (
                <button className="btn small danger" onClick={() => act(ev, 'DELETE')}>Cancel registration</button>
              ) : (
                <button className="btn small primary" disabled={past || full} onClick={() => act(ev, 'POST')}>
                  {past ? 'Event over' : full ? 'Full' : 'Register'}
                </button>
              ))}
              {ev.is_registered && <span className="badge ok" style={{ marginLeft: 8 }}>Registered</span>}
            </div>
          );
        })}
      </div>
    </Loading>
  );
}
