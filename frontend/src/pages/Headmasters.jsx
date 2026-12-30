import { useState } from 'react';
import { api, fmtDay } from '../api.js';
import { useAuth } from '../auth.jsx';
import SchoolPicker from '../components/SchoolPicker.jsx';
import { Alert, Badge, Empty, Loading, useLoad } from '../components/ui.jsx';

function HeadmasterForm({ hm, onDone }) {
  const { user } = useAuth();
  const editing = !!hm;
  const [form, setForm] = useState({
    email: '',
    password: '',
    first_name: hm?.first_name || '',
    last_name: hm?.last_name || '',
    phone: hm?.phone || '',
    school_id: hm?.school_id || null,
    joining_date: hm?.joining_date ? hm.joining_date.substring(0, 10) : '',
    service_date: hm?.service_date ? hm.service_date.substring(0, 10) : '',
  });
  const [error, setError] = useState('');
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const save = async (e) => {
    e.preventDefault();
    setError('');
    const body = {
      first_name: form.first_name,
      last_name: form.last_name || '',
      phone: form.phone,
      school_id: form.school_id,
      joining_date: form.joining_date || null,
      service_date: form.service_date || null,
    };
    try {
      if (editing) {
        await api(`/headmasters/${hm.id}`, { method: 'PUT', body });
      } else {
        await api('/headmasters', {
          method: 'POST',
          body: {
            ...body,
            email: form.email,
            password: form.password,
          },
        });
      }
      onDone();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <form className="panel form grid2" onSubmit={save}>
      <h3 className="span2">{editing ? `Edit Head Master: ${hm.email}` : 'Create Head Master'}</h3>
      {!editing && (
        <div className="span2 alert info" style={{ margin: 0 }}>
          {user.role === 'ADMIN'
            ? 'Head masters created by Admin will be in Pending status and must be approved by the MEO before they can sign in.'
            : 'Head masters created by MEO are auto-approved immediately.'}
        </div>
      )}
      {!editing && (
        <>
          <div>
            <label className="lbl">Email *</label>
            <input type="email" required value={form.email} onChange={set('email')} placeholder="headmaster@school.edu.in" />
          </div>
          <div>
            <label className="lbl">Initial password *</label>
            <input
              type="password"
              required
              minLength={8}
              autoComplete="new-password"
              value={form.password}
              onChange={set('password')}
              placeholder="At least 8 chars, letter & digit"
            />
          </div>
        </>
      )}
      <div>
        <label className="lbl">First name *</label>
        <input required value={form.first_name} onChange={set('first_name')} />
      </div>
      <div>
        <label className="lbl">Last name</label>
        <input value={form.last_name} onChange={set('last_name')} />
      </div>
      <div>
        <label className="lbl">Contact Phone *</label>
        <input required value={form.phone} onChange={set('phone')} placeholder="9876543210" />
      </div>
      <div className="span2">
        <SchoolPicker
          schoolId={form.school_id}
          required
          onChange={(id) => setForm((f) => ({ ...f, school_id: id }))}
        />
        {form.school_id && editing && hm.school_name && (
          <p className="small muted">Current school: {hm.school_name}</p>
        )}
      </div>
      <div>
        <label className="lbl">Date of joining this school</label>
        <input type="date" value={form.joining_date} onChange={set('joining_date')} />
      </div>
      <div>
        <label className="lbl">Date of joining service</label>
        <input type="date" value={form.service_date} onChange={set('service_date')} />
      </div>
      <div className="span2">
        <Alert>{error}</Alert>
        <button className="btn primary">{editing ? 'Update Head Master' : 'Create Head Master'}</button>{' '}
        <button type="button" className="btn" onClick={() => onDone(false)}>Cancel</button>
      </div>
    </form>
  );
}

export default function Headmasters() {
  const { user } = useAuth();
  const [filters, setFilters] = useState({ status: '', q: '' });
  const { data, error, loading, reload } = useLoad(
    () => api('/headmasters', { params: filters }),
    [JSON.stringify(filters)]
  );
  const [editing, setEditing] = useState(null); // null | 'new' | hm
  const [actErr, setActErr] = useState('');

  const act = async (hm, action) => {
    setActErr('');
    let body;
    if (action === 'reject') {
      const reason = window.prompt('Reason for rejection (optional)');
      if (reason === null) return;
      body = { reason };
    }
    try {
      await api(`/headmasters/${hm.id}/${action}`, { method: 'POST', body });
      reload();
    } catch (e) {
      setActErr(e.message);
    }
  };

  const toggle = async (hm) => {
    setActErr('');
    try {
      await api(`/headmasters/${hm.id}`, { method: 'PUT', body: { is_active: !hm.is_active } });
      reload();
    } catch (e) {
      setActErr(e.message);
    }
  };

  return (
    <div className="card">
      <div className="row between">
        <div>
          <h2>Head Masters</h2>
          <p className="muted small" style={{ margin: '4px 0 0 0' }}>
            {user.role === 'ADMIN'
              ? 'Create and manage school head masters. Head masters created by Admin will be approved by the respective MEO.'
              : 'Create and manage school head masters for your mandal. Head masters created by MEO are auto-approved.'}
          </p>
        </div>
        <button className="btn primary" onClick={() => setEditing('new')}>+ Create Head Master</button>
      </div>

      <div className="row" style={{ gap: 12, margin: '16px 0 8px 0', flexWrap: 'wrap' }}>
        <div className="tabs" style={{ margin: 0 }}>
          {[
            ['', 'All'],
            ['PENDING', 'Pending approval'],
            ['APPROVED', 'Approved'],
            ['REJECTED', 'Rejected'],
          ].map(([val, label]) => (
            <button
              key={val}
              className={filters.status === val ? 'active' : ''}
              onClick={() => setFilters({ ...filters, status: val })}
            >
              {label}
            </button>
          ))}
        </div>
        <div style={{ marginLeft: 'auto' }}>
          <input
            value={filters.q}
            onChange={(e) => setFilters({ ...filters, q: e.target.value })}
            placeholder="Search name, email or school"
            style={{ width: 240 }}
          />
        </div>
      </div>

      {editing && (
        <HeadmasterForm
          hm={editing === 'new' ? null : editing}
          onDone={(changed = true) => {
            setEditing(null);
            if (changed) reload();
          }}
        />
      )}

      <Alert>{actErr}</Alert>
      <Loading loading={loading} error={error}>
        {data && data.length === 0 ? (
          <Empty>No head masters match the selected filter.</Empty>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Contact</th>
                  <th>School</th>
                  <th>Dates</th>
                  <th>Status</th>
                  <th>Active</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {(data || []).map((hm) => (
                  <tr key={hm.id}>
                    <td>
                      <b>{hm.first_name} {hm.last_name}</b>
                    </td>
                    <td>
                      <div>{hm.email}</div>
                      {hm.phone && <div className="small muted">{hm.phone}</div>}
                    </td>
                    <td>
                      <div>{hm.school_name || '—'}</div>
                      <div className="small muted">{hm.mandal_name ? `${hm.mandal_name}, ` : ''}{hm.district_name || ''}</div>
                    </td>
                    <td className="small">
                      {hm.joining_date && <div>Joined: {fmtDay(hm.joining_date)}</div>}
                      {hm.service_date && <div className="muted">Service: {fmtDay(hm.service_date)}</div>}
                      {!hm.joining_date && !hm.service_date && '—'}
                    </td>
                    <td>
                      <Badge value={hm.status} />
                      {hm.rejection_reason && <div className="small muted">{hm.rejection_reason}</div>}
                    </td>
                    <td>{hm.is_active ? 'Yes' : 'No'}</td>
                    <td className="actions">
                      {hm.status === 'PENDING' && (
                        <>
                          <button className="btn small ok" onClick={() => act(hm, 'approve')}>Approve</button>
                          <button className="btn small danger" onClick={() => act(hm, 'reject')}>Reject</button>
                        </>
                      )}
                      <button className="btn small" onClick={() => setEditing(hm)}>Edit</button>
                      <button
                        className={`btn small ${hm.is_active ? 'danger' : 'ok'}`}
                        onClick={() => toggle(hm)}
                      >
                        {hm.is_active ? 'Deactivate' : 'Activate'}
                      </button>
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
