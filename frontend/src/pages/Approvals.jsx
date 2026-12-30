import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api, fmtDay } from '../api.js';
import { useAuth } from '../auth.jsx';
import { Alert, Badge, Empty, Loading, useLoad } from '../components/ui.jsx';

const FILTERS = {
  HEADMASTER: [['PENDING', 'Pending'], ['APPROVED_BY_HEADMASTER', 'Sent to MEO'], ['APPROVED', 'Approved'], ['REJECTED', 'Rejected']],
  MEO: [['APPROVED_BY_HEADMASTER', 'Pending my review'], ['APPROVED', 'Approved'], ['PENDING', 'Sent back']],
  ADMIN: [['', 'All pending'], ['PENDING', 'Awaiting headmaster'], ['APPROVED_BY_HEADMASTER', 'Awaiting MEO'], ['APPROVED', 'Approved'], ['REJECTED', 'Rejected']],
};

const Field = ({ label, children }) => (
  <div><div className="lbl">{label}</div><div>{children || <span className="muted">—</span>}</div></div>
);

function SchoolNeedsApprovalSection() {
  const { user } = useAuth();
  const [status, setStatus] = useState('PENDING_MEO');
  const [error, setError] = useState('');
  const { data, error: loadError, loading, reload } = useLoad(
    () => api('/needs', { params: status ? { status } : {} }),
    [status]
  );

  const act = async (need, action) => {
    setError('');
    let body;
    if (action === 'reject') {
      const reason = window.prompt('Reason for rejection or feedback for school head master:');
      if (reason === null) return;
      body = { reason };
    }
    try {
      await api(`/needs/${need.id}/${action}`, { method: 'POST', body });
      reload();
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <div style={{ marginTop: 16 }}>
      <div className="tabs">
        {[
          ['PENDING_MEO', 'Pending MEO Review'],
          ['', 'All Needs'],
          ['APPROVED', 'Approved'],
          ['REJECTED', 'Rejected'],
          ['FULFILLED', 'Fulfilled'],
        ].map(([v, l]) => (
          <button key={v} className={status === v ? 'active' : ''} onClick={() => setStatus(v)}>
            {l}
          </button>
        ))}
      </div>
      <Alert>{error}</Alert>
      <Loading loading={loading} error={loadError}>
        {data && data.length === 0 ? (
          <Empty>No school needs in this view.</Empty>
        ) : (
          <div className="card table-wrap">
            <table>
              <thead>
                <tr>
                  <th>School</th>
                  <th>Need Title & Category</th>
                  <th>Urgency</th>
                  <th>Target Budget</th>
                  <th>Description</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {(data || []).map((n) => (
                  <tr key={n.id}>
                    <td>
                      <b>{n.school_name || `School #${n.school_id}`}</b>
                      <div className="small muted">Posted {fmtDay(n.created_at)}</div>
                    </td>
                    <td>
                      <div><b>{n.title}</b></div>
                      <span className="badge small">{n.category}</span>
                    </td>
                    <td>
                      <span className={`badge ${n.urgency === 'Critical' || n.urgency === 'High' ? 'bad' : 'warn'}`}>
                        {n.urgency}
                      </span>
                    </td>
                    <td>{n.target_amount != null ? `₹${Number(n.target_amount).toLocaleString()}` : '—'}</td>
                    <td style={{ maxWidth: 280 }}>
                      <p className="small pre" style={{ margin: 0 }}>{n.description}</p>
                    </td>
                    <td>
                      <Badge value={n.status} />
                      {n.rejection_reason && <div className="small bad">{n.rejection_reason}</div>}
                    </td>
                    <td className="actions">
                      {(n.status === 'PENDING_MEO' || user.role === 'ADMIN') && n.status !== 'APPROVED' && (
                        <button className="btn small ok" onClick={() => act(n, 'approve')}>Approve</button>
                      )}
                      {n.status !== 'REJECTED' && (
                        <button className="btn small danger" onClick={() => act(n, 'reject')}>Reject</button>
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
  );
}

export default function Approvals() {
  const { user } = useAuth();
  const isMeoOrAdmin = user.role === 'MEO' || user.role === 'ADMIN';
  const [section, setSection] = useState('registrations'); // 'registrations' | 'needs'
  const filters = FILTERS[user.role];
  const [status, setStatus] = useState(filters[0][0]);
  const [error, setError] = useState('');
  const [viewing, setViewing] = useState(null);
  const { data, error: loadError, loading, reload } = useLoad(() => api('/registrations', { params: { status } }), [status]);

  const canApprove = (u) => (user.role === 'ADMIN' ? u.status !== 'APPROVED'
    : user.role === 'HEADMASTER' ? u.status === 'PENDING' : u.status === 'APPROVED_BY_HEADMASTER');
  const canReject = (u) => (user.role === 'ADMIN' ? u.status !== 'REJECTED'
    : user.role === 'HEADMASTER' ? u.status === 'PENDING' : u.status === 'APPROVED_BY_HEADMASTER');

  const act = async (u, action) => {
    setError('');
    let body;
    if (action === 'reject') {
      const reason = window.prompt('Reason for rejection (optional)');
      if (reason === null) return;
      body = { reason };
    }
    try {
      await api(`/registrations/${u.id}/${action}`, { method: 'POST', body });
      setViewing(null);
      reload();
    } catch (e) { setError(e.message); }
  };

  const view = async (u) => {
    setError('');
    try { setViewing(await api(`/registrations/${u.id}`)); } catch (e) { setError(e.message); }
  };

  return (
    <>
      <div className="row between">
        <h1>Approvals & Reviews</h1>
        {isMeoOrAdmin && (
          <div className="tabs" style={{ margin: 0 }}>
            <button className={section === 'registrations' ? 'active' : ''} onClick={() => setSection('registrations')}>
              Student Registrations
            </button>
            <button className={section === 'needs' ? 'active' : ''} onClick={() => setSection('needs')}>
              School Needs Review
            </button>
          </div>
        )}
      </div>

      {section === 'needs' && isMeoOrAdmin ? (
        <>
          <p className="muted">
            {user.role === 'MEO' && 'Review and approve school development needs submitted by Head Masters in your mandal/district.'}
            {user.role === 'ADMIN' && 'Review and approve school needs across all Andhra Pradesh district schools.'}
          </p>
          <SchoolNeedsApprovalSection />
        </>
      ) : (
        <>
          <p className="muted">
            {user.role === 'HEADMASTER' && 'Approve students of your school; approved registrations go to the MEO for final approval.'}
            {user.role === 'MEO' && 'Give final approval to registrations already approved by headmasters. Rejecting sends it back to the headmaster.'}
            {user.role === 'ADMIN' && 'As admin you can approve or reject any registration directly.'}
            {' '}Use <b>View profile</b> to verify the applicant's batch details before deciding.
            {(user.role === 'MEO' || user.role === 'ADMIN') && (
              <> You can also review and approve head masters in the <Link to="/headmasters">Head Masters section</Link>.</>
            )}
          </p>
          <div className="tabs">
            {filters.map(([v, l]) => <button key={v} className={status === v ? 'active' : ''} onClick={() => setStatus(v)}>{l}</button>)}
          </div>
          <Alert>{error}</Alert>
          <Loading loading={loading} error={loadError}>
            {data && data.length === 0 ? <Empty>No registrations in this view.</Empty> : (
              <div className="card table-wrap">
                <table>
                  <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>School</th><th>Registered</th><th>Status</th><th /></tr></thead>
                  <tbody>
                    {(data || []).map((u) => (
                      <tr key={u.id}>
                        <td>{u.first_name} {u.last_name}</td><td>{u.email}</td><td>{u.role}</td><td>{u.school_name}</td>
                        <td>{fmtDay(u.created_at)}</td>
                        <td><Badge value={u.status} />{u.rejection_reason && <div className="small muted">{u.rejection_reason}</div>}</td>
                        <td className="actions">
                          <button className="btn small" onClick={() => view(u)}>View profile</button>
                          {canApprove(u) && <button className="btn small ok" onClick={() => act(u, 'approve')}>Approve</button>}
                          {canReject(u) && <button className="btn small danger" onClick={() => act(u, 'reject')}>Reject</button>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Loading>

          {viewing && (
            <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Applicant profile" onClick={() => setViewing(null)}>
              <div className="modal" onClick={(e) => e.stopPropagation()}>
                <div className="row between">
                  <h2>{viewing.first_name} {viewing.last_name}</h2>
                  <Badge value={viewing.status} />
                </div>
                <div className="grid2 profile-grid">
                  <Field label="Applying as">{viewing.role}</Field>
                  <Field label="School">{viewing.school_name}</Field>
                  <Field label="Last class studied">{viewing.class_studied}</Field>
                  <Field label="Year passed out">{viewing.batch_year}</Field>
                  <Field label="Contact number">{viewing.phone}</Field>
                  <Field label="Contact email">{viewing.contact_email}</Field>
                  <Field label="Login email">{viewing.email}</Field>
                  <Field label="Registered on">{fmtDay(viewing.created_at)}</Field>
                  <Field label="Currently doing">{viewing.occupation}</Field>
                  <Field label="Working / studying at">{viewing.company}</Field>
                  <div className="span2"><Field label="Reason for connecting back to school"><span className="pre">{viewing.connect_reason}</span></Field></div>
                  {viewing.rejection_reason && <div className="span2"><Field label="Earlier note">{viewing.rejection_reason}</Field></div>}
                </div>
                <div className="row" style={{ marginTop: 16 }}>
                  {canApprove(viewing) && <button className="btn ok" onClick={() => act(viewing, 'approve')}>Approve</button>}
                  {canReject(viewing) && <button className="btn danger" onClick={() => act(viewing, 'reject')}>Reject</button>}
                  <button className="btn" onClick={() => setViewing(null)}>Close</button>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </>
  );
}
