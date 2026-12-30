import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, fmtDate, fmtDay } from '../api.js';
import { useAuth } from '../auth.jsx';
import OfferServiceModal from '../components/OfferServiceModal.jsx';
import { Alert, Badge, Empty, Loading, useLoad } from '../components/ui.jsx';

const EMPTY = {
  batch_year: '', class_studied: '', occupation: '', company: '', location: '', bio: '', linkedin_url: '',
  contact_email: '', connect_reason: '',
  show_contact_details: false, allow_contact_requests: true,
};

export default function MyAlumniProfile() {
  const { user } = useAuth();
  const { data, loading, error } = useLoad(() => api('/alumni/me'));
  const views = useLoad(() => api('/alumni/me/views'));
  const offerings = useLoad(() => api('/offerings/mine'));
  const [form, setForm] = useState(EMPTY);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [showOfferModal, setShowOfferModal] = useState(false);

  useEffect(() => {
    if (data) setForm(Object.fromEntries(Object.keys(EMPTY).map((k) => [k, data[k] ?? EMPTY[k]])));
  }, [data]);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value });

  const save = async (e) => {
    e.preventDefault();
    setMsg(''); setErr('');
    const body = { ...form, school_id: user.school_id, batch_year: form.batch_year === '' ? null : Number(form.batch_year) };
    ['class_studied', 'occupation', 'company', 'location', 'bio', 'linkedin_url', 'contact_email', 'connect_reason']
      .forEach((k) => { body[k] = body[k] || null; });
    try {
      await api('/alumni/me', { method: 'PUT', body });
      setMsg('Alumni profile saved');
      views.reload();
    } catch (e2) { setErr(e2.message); }
  };

  return (
    <>
      <div className="row between">
        <h1>My Alumni Profile</h1>
        <div className="row" style={{ gap: 10 }}>
          <Link to="/mentor-guidelines" className="btn small">🛡️ Mentor Safety Guidelines</Link>
          {user.school_id && (
            <button className="btn primary small" onClick={() => setShowOfferModal(true)}>
              + Offer Mentoring / Support
            </button>
          )}
        </div>
      </div>

      <Loading loading={loading} error={error}>
        <form className="card form grid2" onSubmit={save}>
          <div><label className="lbl">Batch year</label><input type="number" min="1950" max="2100" value={form.batch_year} onChange={set('batch_year')} /></div>
          <div><label className="lbl">Class studied</label><input value={form.class_studied} onChange={set('class_studied')} /></div>
          <div><label className="lbl">Current occupation</label><input value={form.occupation} onChange={set('occupation')} /></div>
          <div><label className="lbl">Company</label><input value={form.company} onChange={set('company')} /></div>
          <div><label className="lbl">Current location</label><input value={form.location} onChange={set('location')} /></div>
          <div><label className="lbl">LinkedIn URL</label><input type="url" placeholder="https://" value={form.linkedin_url} onChange={set('linkedin_url')} /></div>
          <div><label className="lbl">Contact email</label><input type="email" value={form.contact_email} onChange={set('contact_email')} /></div>
          <div><label className="lbl">Reason for connecting back to school</label><input maxLength={1000} value={form.connect_reason} onChange={set('connect_reason')} /></div>
          <div className="span2"><label className="lbl">Bio and achievements</label><textarea rows={4} value={form.bio} onChange={set('bio')} /></div>
          <div className="span2 panel">
            <h3>Privacy settings</h3>
            <label className="check"><input type="checkbox" checked={form.show_contact_details} onChange={set('show_contact_details')} /> Show my contact details to everyone</label>
            <label className="check"><input type="checkbox" checked={form.allow_contact_requests} onChange={set('allow_contact_requests')} /> Allow contact requests</label>
          </div>
          <div className="span2"><Alert>{err}</Alert><Alert type="success">{msg}</Alert><button className="btn primary">Save</button></div>
        </form>
      </Loading>

      {/* My Mentoring & Service Offerings */}
      <div className="card">
        <div className="row between" style={{ marginBottom: 12 }}>
          <div>
            <h2>My Service Offerings & Mentorships</h2>
            <p className="muted small">
              Programs you have offered to schools, verified with your signed safety and content review agreement.
            </p>
          </div>
          {user.school_id && (
            <button className="btn primary small" onClick={() => setShowOfferModal(true)}>
              + Offer Service
            </button>
          )}
        </div>

        <Loading loading={offerings.loading} error={offerings.error}>
          {offerings.data && offerings.data.length === 0 ? (
            <Empty>
              You haven't submitted any mentoring sessions or guest lectures yet.{' '}
              {user.school_id && (
                <button className="btn small primary" style={{ marginLeft: 8 }} onClick={() => setShowOfferModal(true)}>
                  Offer Mentoring Now
                </button>
              )}
            </Empty>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>School</th>
                    <th>Type & Title</th>
                    <th>Format</th>
                    <th>Availability</th>
                    <th>Status</th>
                    <th>Head Master Notes</th>
                    <th>Signed Agreement</th>
                  </tr>
                </thead>
                <tbody>
                  {(offerings.data || []).map((o) => (
                    <tr key={o.id}>
                      <td><b>{o.school_name}</b></td>
                      <td>
                        <span className="badge">{o.offering_type}</span>
                        <div style={{ marginTop: 2 }}><b>{o.title}</b></div>
                      </td>
                      <td>{o.session_type}</td>
                      <td className="small">{o.availability}</td>
                      <td>
                        <Badge value={o.status} />
                        {o.rejection_reason && <div className="small bad">{o.rejection_reason}</div>}
                      </td>
                      <td className="small">
                        {o.hm_notes ? <span className="ok">{o.hm_notes}</span> : <span className="muted">—</span>}
                      </td>
                      <td className="small">
                        {o.disclaimer_signed && (
                          <div className="ok">
                            ✓ {o.disclaimer_signature_name}
                            <div className="muted">{fmtDay(o.disclaimer_signed_at)}</div>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Loading>
      </div>

      <div className="card">
        <h2>Who viewed my profile</h2>
        <Loading loading={views.loading} error={views.error}>
          {views.data && views.data.length === 0 && <Empty>No views recorded yet.</Empty>}
          {views.data && views.data.length > 0 && (
            <table><thead><tr><th>Viewer</th><th>Role</th><th>When</th></tr></thead>
              <tbody>{views.data.map((v) => <tr key={v.id}><td>{v.viewer_name}</td><td>{v.viewer_role}</td><td>{fmtDate(v.viewed_at + 'Z')}</td></tr>)}</tbody></table>
          )}
        </Loading>
      </div>

      {showOfferModal && user.school_id && (
        <OfferServiceModal
          schoolId={user.school_id}
          schoolName={user.school_name || 'My School'}
          onClose={() => setShowOfferModal(false)}
          onSuccess={() => {
            offerings.reload();
            alert('Your offering and signed mentor agreement have been submitted to the Head Master!');
          }}
        />
      )}
    </>
  );
}
