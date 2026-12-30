import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, fmtDay } from '../api.js';
import { useAuth } from '../auth.jsx';
import EventList from '../components/EventList.jsx';
import OfferServiceModal from '../components/OfferServiceModal.jsx';
import { Avatar, Badge, Empty, Img, Loading, useLoad } from '../components/ui.jsx';

// Opens the image at its actual size in a separate browser window
const openFullSize = (url) => window.open(url, '_blank', 'popup=yes,width=1000,height=800,noopener,noreferrer');

const TABS = [
  'About School',
  'Staff',
  'Facilities',
  'News',
  'Student Corner',
  'Events',
  'School Needs',
  'Donors',
  'Mentors & Offerings',
  'Alumni',
];

function List({ path, id, render, className = '' }) {
  const { data, error, loading } = useLoad(() => api(path, { params: { school_id: id } }), [path, id]);
  return (
    <Loading loading={loading} error={error}>
      {data && data.length === 0 && <Empty />}
      <div className={`cards ${className}`}>{(data || []).map(render)}</div>
    </Loading>
  );
}

export default function SchoolDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const { data: school, error, loading } = useLoad(() => api(`/schools/${id}`), [id]);
  const [tab, setTab] = useState('About School');
  const [offerModal, setOfferModal] = useState(null); // null | { needId, needTitle } | {}

  return (
    <Loading loading={loading} error={error}>
      {school && (
        <>
          <Img src={school.banner_url} className="banner" />
          <div className="school-head">
            <Img src={school.logo_url} className="logo" />
            <div>
              <h1>{school.name}</h1>
              <span className="muted">{school.village ? `${school.village}, ` : ''}{school.mandal_name}, {school.district_name}, Andhra Pradesh</span>
            </div>
            {['ALUMNI', 'STUDENT'].includes(user?.role) && (
              <div style={{ marginLeft: 'auto' }}>
                <button className="btn primary" onClick={() => setOfferModal({})}>
                  + Offer Mentoring / Support
                </button>
              </div>
            )}
          </div>
          <div className="tabs">
            {TABS.map((t) => <button key={t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>{t}</button>)}
          </div>

          {tab === 'About School' && (
            <div className="grid2">
              <div className="card">
                <h2>Welcome</h2>
                <p className="pre">{school.home_content || 'No introduction added yet.'}</p>
                <p><Link className="btn primary" to={`/schools/${school.id}/hm-message`}>HM Message</Link></p>
              </div>
              <div className="card">
                <h2>School details</h2>
                <p>Code: {school.code}<br />
                  Type: {school.school_type || '—'} · Medium: {school.medium || '—'}<br />
                  Established: {school.established_year || '—'}<br />
                  Address: {school.address || '—'} {school.pincode}<br />
                  Phone: {school.phone || '—'}<br />
                  Email: {school.email || '—'}<br />
                  {school.website && <>Website: <a href={school.website} target="_blank" rel="noreferrer noopener">{school.website}</a></>}</p>
              </div>
            </div>
          )}

          {tab === 'Staff' && (
            <List path="/staff" id={id} render={(s) => (
              <div className="item-card" key={s.id}>
                <div className="row"><Avatar src={s.photo_url} name={s.name} />
                  <div><h3>{s.name}</h3><span className="muted small">{s.designation}</span></div></div>
                <p className="small">{s.qualification}{s.subject && ` · ${s.subject}`}{s.experience_years != null && ` · ${s.experience_years} yrs`}</p>
              </div>
            )} />
          )}

          {tab === 'Facilities' && (
            <List path="/facilities" id={id} className="facilities" render={(f) => (
              <div className="item-card facility-tile" key={f.id}>
                <h3>{f.name}</h3>{f.category && <span className="badge">{f.category}</span>}
                <p className="justify">{f.description}</p>
                <div className="facility-photos">
                  {f.photos.map((p) => (
                    <button type="button" key={p} className="photo-btn" title="Click to view full size"
                      onClick={() => openFullSize(p)}>
                      <img src={p} alt={f.name} loading="lazy" />
                    </button>
                  ))}
                </div>
              </div>
            )} />
          )}

          {(tab === 'News' || tab === 'Student Corner') && (
            <NewsList id={id} studentCorner={tab === 'Student Corner'} />
          )}

          {tab === 'Events' && <EventList schoolId={id} />}

          {tab === 'School Needs' && (
            <SchoolNeedsList
              schoolId={id}
              onOfferSupport={(need) => setOfferModal({ needId: need.id, needTitle: need.title })}
            />
          )}

          {tab === 'Donors' && (
            <DonorsList schoolId={id} />
          )}

          {tab === 'Mentors & Offerings' && (
            <OfferingsList
              schoolId={id}
              onOpenModal={() => setOfferModal({})}
            />
          )}

          {tab === 'Alumni' && <AlumniOfSchool id={id} />}

          {offerModal && (
            <OfferServiceModal
              schoolId={Number(id)}
              schoolName={school.name}
              needId={offerModal.needId}
              needTitle={offerModal.needTitle}
              onClose={() => setOfferModal(null)}
              onSuccess={() => {
                alert('Your offering with signed safety agreement has been submitted for Head Master review!');
              }}
            />
          )}
        </>
      )}
    </Loading>
  );
}

function SchoolNeedsList({ schoolId, onOfferSupport }) {
  const { data, error, loading } = useLoad(() => api('/needs', { params: { school_id: schoolId } }), [schoolId]);

  return (
    <div className="card">
      <div className="row between" style={{ marginBottom: 16 }}>
        <div>
          <h2>School Needs & Development Requirements</h2>
          <p className="muted small">
            Prioritized needs posted by the Head Master and verified for alumni and community support.
          </p>
        </div>
      </div>

      <Loading loading={loading} error={error}>
        {data && data.length === 0 ? (
          <Empty>No active school needs posted at this time.</Empty>
        ) : (
          <div className="cards">
            {(data || []).map((n) => (
              <div className="item-card" key={n.id}>
                <div className="row between" style={{ alignItems: 'flex-start' }}>
                  <div>
                    <h3>{n.title}</h3>
                    <div style={{ display: 'flex', gap: 6, margin: '4px 0 8px 0', flexWrap: 'wrap' }}>
                      <span className="badge">{n.category}</span>
                      <span className={`badge ${n.urgency === 'Critical' || n.urgency === 'High' ? 'bad' : 'warn'}`}>
                        {n.urgency} Urgency
                      </span>
                      <Badge value={n.status} />
                    </div>
                  </div>
                  {n.target_amount != null && (
                    <div style={{ textAlign: 'right', fontWeight: 'bold', color: 'var(--primary, #0f766e)' }}>
                      Est: ₹{Number(n.target_amount).toLocaleString()}
                    </div>
                  )}
                </div>
                <p className="pre">{n.description}</p>
                <div className="row between" style={{ marginTop: 12, borderTop: '1px solid var(--border, #f1f5f9)', paddingTop: 8 }}>
                  <span className="small muted">
                    {n.donor_count > 0 ? `🤝 ${n.donor_count} Donor contribution(s)` : 'Awaiting donor support'}
                    {n.offering_count > 0 && ` · 🎓 ${n.offering_count} Mentorship offering(s)`}
                  </span>
                  <button className="btn small primary" onClick={() => onOfferSupport(n)}>
                    Offer Service / Mentoring
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Loading>
    </div>
  );
}

function DonorsList({ schoolId }) {
  const { data, error, loading } = useLoad(() => api('/donors', { params: { school_id: schoolId } }), [schoolId]);

  return (
    <div className="card">
      <div className="row between" style={{ marginBottom: 16 }}>
        <div>
          <h2>Donors & Contributions</h2>
          <p className="muted small">
            Recognizing generous alumni and benefactors supporting school development needs.
          </p>
        </div>
      </div>

      <Loading loading={loading} error={error}>
        {data && data.length === 0 ? (
          <Empty>No donor recognitions recorded yet.</Empty>
        ) : (
          <div className="cards">
            {(data || []).map((d) => (
              <div className="item-card" key={d.id}>
                <div className="row">
                  <Avatar src={d.photo_url} name={d.name} />
                  <div>
                    <h3>{d.name}</h3>
                    <span className="muted small">{d.year ? `Year ${d.year}` : ''}</span>
                  </div>
                </div>
                {d.support_type && (
                  <div style={{ margin: '6px 0' }}>
                    <span className="badge ok">{d.support_type}</span>
                    {d.amount != null && <b style={{ marginLeft: 8 }}>₹{Number(d.amount).toLocaleString()}</b>}
                  </div>
                )}
                {d.need_title && (
                  <p className="small muted" style={{ margin: '4px 0' }}>
                    Supported need: <b>{d.need_title}</b>
                  </p>
                )}
                {d.contribution && <p><b>{d.contribution}</b></p>}
                {d.message && <p className="small pre">{d.message}</p>}
              </div>
            ))}
          </div>
        )}
      </Loading>
    </div>
  );
}

function OfferingsList({ schoolId, onOpenModal }) {
  const { data, error, loading } = useLoad(() => api('/offerings', { params: { school_id: schoolId } }), [schoolId]);

  return (
    <div className="card">
      <div className="row between" style={{ marginBottom: 16 }}>
        <div>
          <h2>Alumni Mentors & Service Offerings</h2>
          <p className="muted small">
            Mentoring, guest lectures, and sponsorships conducted under Head Master supervision.
          </p>
        </div>
        <div className="row" style={{ gap: 8 }}>
          <Link to="/mentor-guidelines" target="_blank" className="btn small">
            🛡️ Safety Policy
          </Link>
          <button className="btn primary small" onClick={onOpenModal}>
            + Offer Mentoring / Lecture
          </button>
        </div>
      </div>

      <Loading loading={loading} error={error}>
        {data && data.length === 0 ? (
          <Empty>No active service offerings or mentoring programs scheduled at this time.</Empty>
        ) : (
          <div className="cards">
            {(data || []).map((o) => (
              <div className="item-card" key={o.id}>
                <div className="row between">
                  <div>
                    <h3>{o.title}</h3>
                    <span className="small muted">By <b>{o.user_name}</b> ({o.offering_type})</span>
                  </div>
                  <span className="badge ok">{o.session_type}</span>
                </div>
                <div style={{ margin: '8px 0', display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  {o.target_audience && <span className="badge">Audience: {o.target_audience}</span>}
                  {o.duration_hours && <span className="badge">Duration: {o.duration_hours}</span>}
                </div>
                <p className="pre">{o.description}</p>
                {o.availability && (
                  <p className="small" style={{ margin: '6px 0' }}>
                    <b>Availability:</b> {o.availability}
                  </p>
                )}
                {o.mentoring_plan && (
                  <p className="small muted" style={{ margin: '6px 0' }}>
                    <b>Mentoring Plan:</b> {o.mentoring_plan}
                  </p>
                )}
                {o.hm_notes && (
                  <div className="alert ok small" style={{ margin: '8px 0 0 0', padding: '6px 10px' }}>
                    <b>Head Master Note:</b> {o.hm_notes}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </Loading>
    </div>
  );
}

function NewsList({ id, studentCorner }) {
  const { data, error, loading } = useLoad(() => api('/news', { params: { school_id: id } }), [id]);
  const items = (data || []).filter((n) => (n.category === 'Student Corner') === studentCorner);
  return (
    <Loading loading={loading} error={error}>
      {items.length === 0 && <Empty />}
      <div className="cards">
        {items.map((n) => (
          <div className="item-card" key={n.id}>
            <Img src={n.image_url} className="item-img" />
            <h3>{n.is_featured && '⭐ '}{n.title}</h3>
            <span className="badge">{n.category}</span> <span className="muted small">{fmtDay(n.created_at)}</span>
            <p className="pre">{n.content}</p>
          </div>
        ))}
      </div>
    </Loading>
  );
}

function AlumniOfSchool({ id }) {
  const [year, setYear] = useState('');
  const { data, error, loading } = useLoad(() => api('/alumni', { params: { school_id: id, batch_year: year } }), [id, year]);
  return (
    <>
      <label className="lbl">Filter by batch year</label>
      <input type="number" style={{ maxWidth: 160 }} value={year} onChange={(e) => setYear(e.target.value)} />
      <Loading loading={loading} error={error}>
        {data && data.length === 0 && <Empty>No alumni profiles found.</Empty>}
        <div className="cards" style={{ marginTop: 12 }}>
          {(data || []).map((a) => (
            <div className="item-card" key={a.id}>
              <div className="row"><Avatar src={a.photo_url} name={a.name} />
                <div><h3><Link to={`/alumni/${a.id}`}>{a.name}</Link></h3><span className="muted small">Batch {a.batch_year || '—'}</span></div></div>
              <p className="small">{a.occupation}{a.company && ` · ${a.company}`}</p>
            </div>
          ))}
        </div>
      </Loading>
    </>
  );
}
