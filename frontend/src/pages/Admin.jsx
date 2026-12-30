import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, fmtDate } from '../api.js';
import { useAuth } from '../auth.jsx';
import LocationSelect from '../components/LocationSelect.jsx';
import ResourceManager from '../components/ResourceManager.jsx';
import SchoolPicker from '../components/SchoolPicker.jsx';
import { Alert, Badge, Empty, Loading, useLoad } from '../components/ui.jsx';
import { AdminStats } from './Dashboard.jsx';
import Headmasters from './Headmasters.jsx';

const ROLES = ['ADMIN', 'MEO', 'HEADMASTER', 'STUDENT', 'ALUMNI'];
const TABS = ['Statistics', 'Head Masters', 'Users', 'Schools', 'Locations', 'Audit Log'];

function UserForm({ user, onDone }) {
  const editing = !!user;
  const [form, setForm] = useState({
    email: '', password: '', first_name: user?.first_name || '', last_name: user?.last_name || '',
    phone: user?.phone || '', role: user?.role || 'STUDENT', school_id: user?.school_id || null,
    district_id: user?.district_id || null, mandal_id: user?.mandal_id || null,
  });
  const [error, setError] = useState('');
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const needsSchool = ['HEADMASTER', 'STUDENT', 'ALUMNI'].includes(form.role);

  const save = async (e) => {
    e.preventDefault();
    setError('');
    const body = {
      first_name: form.first_name, last_name: form.last_name, phone: form.phone || null, role: form.role,
      school_id: needsSchool ? form.school_id : null,
      district_id: form.role === 'MEO' ? form.district_id : null,
      mandal_id: form.role === 'MEO' ? form.mandal_id : null,
    };
    try {
      if (editing) await api(`/admin/users/${user.id}`, { method: 'PUT', body });
      else await api('/admin/users', { method: 'POST', body: { ...body, email: form.email, password: form.password } });
      onDone();
    } catch (err) { setError(err.message); }
  };

  return (
    <form className="panel form grid2" onSubmit={save}>
      <h3 className="span2">{editing ? `Edit ${user.email}` : 'Create user'}</h3>
      {!editing && (
        <>
          <div><label className="lbl">Email *</label><input type="email" required value={form.email} onChange={set('email')} /></div>
          <div><label className="lbl">Initial password *</label><input type="password" required minLength={8} autoComplete="new-password" value={form.password} onChange={set('password')} /></div>
        </>
      )}
      <div><label className="lbl">First name *</label><input required value={form.first_name} onChange={set('first_name')} /></div>
      <div><label className="lbl">Last name</label><input value={form.last_name} onChange={set('last_name')} /></div>
      <div><label className="lbl">Phone</label><input value={form.phone} onChange={set('phone')} /></div>
      <div><label className="lbl">Role</label>
        <select value={form.role} onChange={set('role')}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select></div>
      {!editing && form.role === 'HEADMASTER' && (
        <div className="span2 alert warn">
          Create head masters from the <Link to="/headmasters">Head Masters section</Link> so they go through approval.
        </div>
      )}
      {needsSchool && <div className="span2"><SchoolPicker schoolId={form.school_id} required={!editing} onChange={(id) => setForm((f) => ({ ...f, school_id: id }))} />
        {form.school_id && editing && user.school_name && <p className="small muted">Current school: {user.school_name}</p>}</div>}
      {form.role === 'MEO' && (
        <div className="span2"><LocationSelect required districtId={form.district_id} mandalId={form.mandal_id}
          onChange={(l) => setForm((f) => ({ ...f, ...l }))} />
          <p className="small muted">Leave Mandal empty for district-wide jurisdiction.</p></div>
      )}
      <div className="span2">
        <Alert>
          {typeof error === 'string' && error.includes('Head Masters section') ? (
            <>Create head masters from the <Link to="/headmasters">Head Masters section</Link> so they go through approval</>
          ) : (
            error
          )}
        </Alert>
        <button className="btn primary">{editing ? 'Update' : 'Create'}</button>{' '}
        <button type="button" className="btn" onClick={() => onDone(false)}>Cancel</button></div>
    </form>
  );
}

function Users() {
  const { user: me } = useAuth();
  const [filters, setFilters] = useState({ role: '', status: '', q: '', sort: 'newest' });
  const { data, error, loading, reload } = useLoad(() => api('/admin/users', { params: filters }), [JSON.stringify(filters)]);
  const [editing, setEditing] = useState(null); // null | 'new' | user
  const [actErr, setActErr] = useState('');
  const set = (k) => (e) => setFilters({ ...filters, [k]: e.target.value });

  const toggle = async (u) => {
    setActErr('');
    try {
      await api(`/admin/users/${u.id}`, { method: 'PUT', body: { is_active: !u.is_active } });
      reload();
    } catch (e) { setActErr(e.message); }
  };

  return (
    <div className="card">
      <div className="row between"><h2>Users</h2><button className="btn primary" onClick={() => setEditing('new')}>+ Create user</button></div>
      <div className="grid3">
        <div><label className="lbl">Role</label><select value={filters.role} onChange={set('role')}><option value="">All</option>{ROLES.map((r) => <option key={r}>{r}</option>)}</select></div>
        <div><label className="lbl">Status</label><select value={filters.status} onChange={set('status')}><option value="">All</option>
          {['PENDING', 'APPROVED_BY_HEADMASTER', 'APPROVED', 'REJECTED'].map((s) => <option key={s} value={s}>{s.replaceAll('_', ' ')}</option>)}</select></div>
        <div><label className="lbl">Search</label><input value={filters.q} onChange={set('q')} placeholder="name or email" /></div>
      </div>
      <div className="row" style={{ margin: '8px 0' }}>
        <label className="small">Sort by: <select style={{ width: 'auto' }} value={filters.sort} onChange={set('sort')}><option value="newest">Date joined</option><option value="name">Name</option></select></label>
      </div>
      {editing && <UserForm user={editing === 'new' ? null : editing} onDone={(changed = true) => { setEditing(null); if (changed) reload(); }} />}
      <Alert>{actErr}</Alert>
      <Loading loading={loading} error={error}>
        {data && data.length === 0 ? <Empty>No users match.</Empty> : (
          <div className="table-wrap"><table>
            <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>School</th><th>Status</th><th>Active</th><th /></tr></thead>
            <tbody>{(data || []).map((u) => (
              <tr key={u.id}>
                <td>{u.first_name} {u.last_name}</td><td>{u.email}</td><td>{u.role}</td><td>{u.school_name}</td>
                <td><Badge value={u.status} /></td><td>{u.is_active ? 'Yes' : 'No'}</td>
                <td className="actions">
                  <button className="btn small" onClick={() => setEditing(u)}>Edit Role</button>
                  {u.id !== me.id && <button className={`btn small ${u.is_active ? 'danger' : 'ok'}`} onClick={() => toggle(u)}>{u.is_active ? 'Deactivate' : 'Activate'}</button>}
                </td>
              </tr>))}</tbody></table></div>
        )}
      </Loading>
    </div>
  );
}

function Locations() {
  const [districtId, setDistrictId] = useState('');
  const districts = useLoad(() => api('/locations/districts'));
  useEffect(() => {
    const d = (districts.data || []).find((x) => x.name.includes('Konaseema'));
    if (d) setDistrictId((cur) => cur || String(d.id));
  }, [districts.data]);
  const mandals = useLoad(() => (districtId ? api('/locations/mandals', { params: { district_id: districtId } }) : Promise.resolve([])), [districtId]);
  const [name, setName] = useState('');
  const [newDistrict, setNewDistrict] = useState('');
  const [error, setError] = useState('');

  useEffect(() => { setError(''); }, [districtId]);

  const addMandal = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await api('/admin/locations/mandals', { method: 'POST', body: { district_id: Number(districtId), name } });
      setName('');
      mandals.reload();
    } catch (err) { setError(err.message); }
  };
  const addDistrict = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await api('/admin/locations/districts', { method: 'POST', body: { name: newDistrict } });
      setNewDistrict('');
      districts.reload();
    } catch (err) { setError(err.message); }
  };
  const removeMandal = async (m) => {
    if (!window.confirm(`Delete mandal ${m.name}?`)) return;
    try { await api(`/admin/locations/mandals/${m.id}`, { method: 'DELETE' }); mandals.reload(); } catch (err) { setError(err.message); }
  };

  return (
    <div className="card">
      <h2>Locations — Andhra Pradesh</h2>
      <p className="muted small">The portal is limited to Andhra Pradesh. Add districts or mandals that are missing from the starter list.</p>
      <Alert>{error}</Alert>
      <form className="row" onSubmit={addDistrict}>
        <input style={{ maxWidth: 300 }} placeholder="New district name" required value={newDistrict} onChange={(e) => setNewDistrict(e.target.value)} />
        <button className="btn">Add district</button>
      </form>
      <label className="lbl">District</label>
      <select value={districtId} onChange={(e) => setDistrictId(e.target.value)}>
        <option value="">Select district</option>
        {(districts.data || []).map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
      </select>
      {districtId && (
        <>
          <form className="row" style={{ margin: '12px 0' }} onSubmit={addMandal}>
            <input style={{ maxWidth: 300 }} placeholder="New mandal name" required value={name} onChange={(e) => setName(e.target.value)} />
            <button className="btn primary">Add mandal</button>
          </form>
          <Loading loading={mandals.loading} error={mandals.error}>
            <table><tbody>{(mandals.data || []).map((m) => (
              <tr key={m.id}><td>{m.name}</td><td><button className="btn small danger" onClick={() => removeMandal(m)}>Delete</button></td></tr>))}</tbody></table>
          </Loading>
        </>
      )}
    </div>
  );
}

function Audit() {
  const { data, error, loading } = useLoad(() => api('/admin/audit/profile-views'));
  return (
    <div className="card">
      <h2>Alumni profile view audit log</h2>
      <Loading loading={loading} error={error}>
        {data && data.length === 0 ? <Empty>No profile views recorded.</Empty> : (
          <table><thead><tr><th>When</th><th>Alumni viewed</th><th>Viewed by</th><th>Role</th></tr></thead>
            <tbody>{(data || []).map((v) => <tr key={v.id}><td>{fmtDate(v.viewed_at + 'Z')}</td><td>{v.alumni_name}</td><td>{v.viewer_name}</td><td>{v.viewer_role}</td></tr>)}</tbody></table>
        )}
      </Loading>
    </div>
  );
}

export default function Admin() {
  const [tab, setTab] = useState(TABS[0]);
  return (
    <>
      <h1>Administration</h1>
      <div className="tabs">{TABS.map((t) => <button key={t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>{t}</button>)}</div>
      {tab === 'Statistics' && <AdminStats />}
      {tab === 'Head Masters' && <Headmasters />}
      {tab === 'Users' && <Users />}
      {tab === 'Schools' && (
        <ResourceManager title="Schools" singular="school" endpoint="/schools"
          columns={[{ label: 'Name', key: 'name' }, { label: 'Code', key: 'code' }, { label: 'District', key: 'district_name' },
            { label: 'Mandal', key: 'mandal_name' }, { label: 'Type', key: 'school_type' }]}
          fields={[
            { name: 'name', label: 'School name', required: true },
            { name: 'code', label: 'School code (unique)', required: true },
            { type: 'location', name: 'location' },
            { name: 'village', label: 'Village' }, { name: 'address', label: 'Address' },
            { name: 'pincode', label: 'Pincode (6 digits)' }, { name: 'phone', label: 'Phone', type: 'tel' },
            { name: 'email', label: 'Email', type: 'email' }, { name: 'website', label: 'Website', type: 'url', placeholder: 'https://' },
            { name: 'established_year', label: 'Established year', type: 'number', min: 1800, max: 2100 },
            { name: 'school_type', label: 'School type', type: 'select', options: ['Primary', 'Secondary', 'Higher Secondary'] },
            { name: 'medium', label: 'Medium of instruction' },
            { name: 'logo_url', label: 'Logo', type: 'image', category: 'schools' },
            { name: 'banner_url', label: 'Banner', type: 'image', category: 'schools' },
          ]} />
      )}
      {tab === 'Locations' && <Locations />}
      {tab === 'Audit Log' && <Audit />}
    </>
  );
}
