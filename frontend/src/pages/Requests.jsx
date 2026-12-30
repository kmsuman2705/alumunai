import { useState } from 'react';
import { api, fmtDate } from '../api.js';
import { Alert, Badge, Empty, Loading, useLoad } from '../components/ui.jsx';

const utc = (s) => (s ? s + 'Z' : s);

export default function Requests() {
  const incoming = useLoad(() => api('/contact-requests/incoming'));
  const outgoing = useLoad(() => api('/contact-requests/outgoing'));
  const [err, setErr] = useState('');

  const respond = async (id, approve) => {
    setErr('');
    try {
      await api(`/contact-requests/${id}/respond`, { method: 'POST', body: { approve } });
      incoming.reload();
    } catch (e) { setErr(e.message); }
  };

  return (
    <>
      <h1>Contact Requests</h1>
      <Alert>{err}</Alert>
      <div className="card">
        <h2>Requests received</h2>
        <Loading loading={incoming.loading} error={incoming.error}>
          {incoming.data && incoming.data.length === 0 && <Empty>No requests received.</Empty>}
          {(incoming.data || []).map((r) => (
            <div className="panel" key={r.id}>
              <b>{r.requester_name}</b> <Badge value={r.status} /> <span className="muted small">{fmtDate(utc(r.created_at))}</span>
              <p className="pre">{r.message}</p>
              {r.status === 'PENDING' && (
                <div className="row">
                  <button className="btn small ok" onClick={() => respond(r.id, true)}>Approve</button>
                  <button className="btn small danger" onClick={() => respond(r.id, false)}>Deny</button>
                </div>
              )}
            </div>
          ))}
        </Loading>
      </div>
      <div className="card">
        <h2>Requests I sent</h2>
        <Loading loading={outgoing.loading} error={outgoing.error}>
          {outgoing.data && outgoing.data.length === 0 && <Empty>You have not sent any requests.</Empty>}
          {outgoing.data && outgoing.data.length > 0 && (
            <table><thead><tr><th>To</th><th>Message</th><th>Status</th><th>Sent</th></tr></thead>
              <tbody>{outgoing.data.map((r) => (
                <tr key={r.id}><td>{r.alumni_name}</td><td>{r.message}</td><td><Badge value={r.status} /></td><td>{fmtDate(utc(r.created_at))}</td></tr>
              ))}</tbody></table>
          )}
        </Loading>
      </div>
    </>
  );
}
