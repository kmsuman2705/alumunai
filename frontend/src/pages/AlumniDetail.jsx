import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../api.js';
import { useAuth } from '../auth.jsx';
import { Alert, Avatar, Badge, Loading, useLoad } from '../components/ui.jsx';

export default function AlumniDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const { data: a, error, loading, reload } = useLoad(() => api(`/alumni/${id}`), [id]);
  const [message, setMessage] = useState('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const canRequest = user.role === 'STUDENT' || user.role === 'ALUMNI';

  const send = async (e) => {
    e.preventDefault();
    setErr(''); setMsg('');
    try {
      await api(`/alumni/${id}/contact-requests`, { method: 'POST', body: { message } });
      setMessage('');
      setMsg('Request sent. Contact details stay hidden until the alumnus approves.');
      reload();
    } catch (e2) { setErr(e2.message); }
  };

  return (
    <Loading loading={loading} error={error}>
      {a && (
        <div className="card">
          <div className="row"><Avatar src={a.photo_url} name={a.name} />
            <div><h1 style={{ margin: 0 }}>{a.name}</h1><span className="muted">{a.school_name} · Batch {a.batch_year || '—'} {a.class_studied && `· Class ${a.class_studied}`}</span></div></div>
          <p><b>{a.occupation}</b>{a.company && ` at ${a.company}`}{a.location && ` · ${a.location}`}</p>
          <p className="pre">{a.bio}</p>
          {a.linkedin_url && <p><a href={a.linkedin_url} target="_blank" rel="noreferrer noopener">LinkedIn profile</a></p>}
          <h3>Contact</h3>
          {a.contact_visible ? (
            <p>Email: {a.contact_email}<br />Phone: {a.contact_phone || '—'}</p>
          ) : (
            <p className="muted">Contact details are hidden.</p>
          )}
          {canRequest && !a.is_me && !a.contact_visible && (
            a.my_request_status === 'PENDING' ? <Badge value="PENDING" /> :
            !a.allow_contact_requests ? <p className="muted">This alumnus does not accept contact requests.</p> : (
              <form className="form" onSubmit={send}>
                {a.my_request_status === 'DENIED' && <Alert>Your previous request was denied.</Alert>}
                <label className="lbl">Message</label>
                <textarea required maxLength={1000} value={message} onChange={(e) => setMessage(e.target.value)} />
                <Alert>{err}</Alert><Alert type="success">{msg}</Alert>
                <p><button className="btn primary">Request Contact</button></p>
              </form>
            )
          )}
        </div>
      )}
    </Loading>
  );
}
