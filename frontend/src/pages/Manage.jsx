import { useEffect, useState } from 'react';
import { api, fmtDate, fmtDay } from '../api.js';
import { useAuth } from '../auth.jsx';
import ImageUpload from '../components/ImageUpload.jsx';
import { FormFields } from '../components/ResourceManager.jsx';
import ResourceManager from '../components/ResourceManager.jsx';
import SchoolPicker from '../components/SchoolPicker.jsx';
import { Alert, Badge, Empty, Img, Loading, useLoad } from '../components/ui.jsx';

const TABS = [
  'School Settings',
  'Staff',
  'Facilities',
  'News',
  'Events',
  'School Needs',
  'Donors',
  'Offerings & Mentors',
];

const SETTINGS_FIELDS = [
  { name: 'logo_url', label: 'School logo', type: 'image', category: 'schools' },
  { name: 'banner_url', label: 'Banner image', type: 'image', category: 'schools' },
  { name: 'home_content', label: 'Home page content (welcome message and introduction)', type: 'textarea', rows: 6 },
  { name: 'headmaster_photo_url', label: 'Headmaster picture (shown on the HM Message page)', type: 'image', category: 'schools' },
  { name: 'headmaster_note', label: 'HM Message (message from the headmaster)', type: 'textarea', rows: 8 },
  { name: 'phone', label: 'Phone', type: 'tel' },
  { name: 'email', label: 'Email', type: 'email' },
  { name: 'website', label: 'Website', type: 'url', placeholder: 'https://' },
  { name: 'address', label: 'Address' },
  { name: 'village', label: 'Village' },
  { name: 'pincode', label: 'Pincode (6 digits)' },
  { name: 'established_year', label: 'Established year', type: 'number', min: 1800, max: 2100 },
  { name: 'school_type', label: 'School type', type: 'select', options: ['Primary', 'Secondary', 'Higher Secondary'] },
  { name: 'medium', label: 'Medium of instruction' },
];

function Settings({ schoolId }) {
  const { data, loading, error } = useLoad(() => api(`/schools/${schoolId}`), [schoolId]);
  const [form, setForm] = useState({});
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  useEffect(() => {
    if (data) setForm(Object.fromEntries(SETTINGS_FIELDS.map((f) => [f.name, data[f.name] ?? (f.type === 'image' ? null : '')])));
  }, [data]);

  const save = async (e) => {
    e.preventDefault();
    setMsg(''); setErr('');
    const body = {};
    SETTINGS_FIELDS.forEach((f) => {
      const v = form[f.name];
      body[f.name] = f.type === 'number' ? (v === '' ? null : Number(v)) : (v === '' ? null : v);
    });
    try {
      await api(`/schools/${schoolId}`, { method: 'PUT', body });
      setMsg('School information saved');
    } catch (e2) { setErr(e2.message); }
  };

  return (
    <Loading loading={loading} error={error}>
      <form className="card form grid2" onSubmit={save}>
        <h2 className="span2">{data?.name}</h2>
        <FormFields fields={SETTINGS_FIELDS} form={form} setForm={setForm} />
        <div className="span2"><Alert>{err}</Alert><Alert type="success">{msg}</Alert><button className="btn primary">Save changes</button></div>
      </form>
    </Loading>
  );
}

function EventRegistrations({ event, onClose }) {
  const { data, loading, error, reload } = useLoad(() => api(`/events/${event.id}/registrations`), [event.id]);
  const toggle = async (r) => {
    await api(`/events/${event.id}/registrations/${r.id}`, { method: 'PATCH', body: { attended: !r.attended } });
    reload();
  };
  return (
    <div className="card">
      <div className="row between"><h2>Registrations — {event.title}</h2><button className="btn small" onClick={onClose}>Close</button></div>
      <Loading loading={loading} error={error}>
        {data && data.length === 0 ? <Empty>No registrations yet.</Empty> : (
          <table><thead><tr><th>Name</th><th>Email</th><th>Registered</th><th>Attended</th></tr></thead>
            <tbody>{(data || []).map((r) => (
              <tr key={r.id}><td>{r.name}</td><td>{r.email}</td><td>{fmtDate(r.created_at + 'Z')}</td>
                <td><input type="checkbox" checked={r.attended} onChange={() => toggle(r)} /></td></tr>
            ))}</tbody></table>
        )}
      </Loading>
    </div>
  );
}

const NEED_CATEGORIES = [
  'Infrastructure',
  'Technology & Computers',
  'Lab Equipment',
  'Books & Library',
  'Sports & Physical Education',
  'Student Support & Uniforms',
  'Events & Workshops',
  'Other',
];

function ManageNeeds({ schoolId }) {
  const { user } = useAuth();
  const { data, error, loading, reload } = useLoad(() => api('/needs', { params: { school_id: schoolId } }), [schoolId]);
  const [editing, setEditing] = useState(null); // null | 'new' | item
  const [form, setForm] = useState({
    title: '', category: 'Infrastructure', description: '', target_amount: '', urgency: 'Medium',
  });
  const [actErr, setActErr] = useState('');
  const [saving, setSaving] = useState(false);

  const startEdit = (item) => {
    if (item) {
      setForm({
        title: item.title,
        category: item.category,
        description: item.description,
        target_amount: item.target_amount != null ? String(item.target_amount) : '',
        urgency: item.urgency,
      });
      setEditing(item);
    } else {
      setForm({ title: '', category: 'Infrastructure', description: '', target_amount: '', urgency: 'Medium' });
      setEditing('new');
    }
    setActErr('');
  };

  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    setActErr('');
    try {
      const body = {
        school_id: schoolId,
        title: form.title.trim(),
        category: form.category,
        description: form.description.trim(),
        target_amount: form.target_amount === '' ? null : Number(form.target_amount),
        urgency: form.urgency,
      };
      if (editing && editing !== 'new') {
        await api(`/needs/${editing.id}`, { method: 'PUT', body });
      } else {
        await api('/needs', { method: 'POST', body });
      }
      setEditing(null);
      reload();
    } catch (err) {
      setActErr(err.message);
    } finally {
      setSaving(false);
    }
  };

  const fulfill = async (item) => {
    try {
      await api(`/needs/${item.id}/fulfill`, { method: 'POST' });
      reload();
    } catch (err) {
      setActErr(err.message);
    }
  };

  const remove = async (item) => {
    if (!window.confirm(`Delete need "${item.title}"?`)) return;
    try {
      await api(`/needs/${item.id}`, { method: 'DELETE' });
      reload();
    } catch (err) {
      setActErr(err.message);
    }
  };

  return (
    <div className="card">
      <div className="row between" style={{ marginBottom: 12 }}>
        <div>
          <h2>School Needs</h2>
          <p className="muted small">
            {user.role === 'ADMIN'
              ? 'Post and manage development requirements for this school.'
              : 'Post school needs for MEO review and community/alumni contributions.'}
          </p>
        </div>
        <button className="btn primary" onClick={() => startEdit(null)}>+ Post School Need</button>
      </div>

      {editing && (
        <form className="panel form grid2" onSubmit={save} style={{ margin: '16px 0' }}>
          <h3 className="span2">{editing === 'new' ? 'Post a New School Need' : `Edit Need: ${editing.title}`}</h3>
          <div className="span2">
            <label className="lbl">Need title *</label>
            <input required placeholder="e.g. Science Lab Equipment / Computer Lab Refurbishment" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </div>
          <div>
            <label className="lbl">Category *</label>
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              {NEED_CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="lbl">Urgency level</label>
            <select value={form.urgency} onChange={(e) => setForm({ ...form, urgency: e.target.value })}>
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
              <option value="Critical">Critical</option>
            </select>
          </div>
          <div className="span2">
            <label className="lbl">Estimated Target Budget (₹)</label>
            <input type="number" min="0" placeholder="e.g. 50000" value={form.target_amount} onChange={(e) => setForm({ ...form, target_amount: e.target.value })} />
          </div>
          <div className="span2">
            <label className="lbl">Detailed description & purpose *</label>
            <textarea required rows={4} placeholder="Explain what is needed, how students will benefit, and itemized specifications if any." value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="span2">
            <Alert>{actErr}</Alert>
            <button className="btn primary" disabled={saving}>{saving ? 'Saving…' : (editing === 'new' ? 'Post Need' : 'Update Need')}</button>{' '}
            <button type="button" className="btn" onClick={() => setEditing(null)}>Cancel</button>
          </div>
        </form>
      )}

      <Alert>{actErr}</Alert>
      <Loading loading={loading} error={error}>
        {data && data.length === 0 ? (
          <Empty>No school needs created yet.</Empty>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Title & Category</th>
                  <th>Urgency</th>
                  <th>Estimated Amount</th>
                  <th>Status</th>
                  <th>Support</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {(data || []).map((n) => (
                  <tr key={n.id}>
                    <td>
                      <b>{n.title}</b>
                      <div className="small muted">{n.category} · Posted {fmtDay(n.created_at)}</div>
                    </td>
                    <td>
                      <span className={`badge ${n.urgency === 'Critical' || n.urgency === 'High' ? 'bad' : 'warn'}`}>
                        {n.urgency}
                      </span>
                    </td>
                    <td>{n.target_amount != null ? `₹${Number(n.target_amount).toLocaleString()}` : '—'}</td>
                    <td>
                      <Badge value={n.status} />
                      {n.rejection_reason && <div className="small bad">{n.rejection_reason}</div>}
                    </td>
                    <td className="small">
                      <div>🤝 {n.donor_count || 0} donors</div>
                      <div>🎓 {n.offering_count || 0} offerings</div>
                    </td>
                    <td className="actions">
                      <button className="btn small" onClick={() => startEdit(n)}>Edit</button>
                      {n.status !== 'FULFILLED' && (
                        <button className="btn small ok" onClick={() => fulfill(n)}>Mark Fulfilled</button>
                      )}
                      <button className="btn small danger" onClick={() => remove(n)}>Delete</button>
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

const SUPPORT_TYPES = [
  'Financial Contribution',
  'Equipment & Hardware',
  'Books & Study Materials',
  'Infrastructure Support',
  'Event Sponsorship',
  'In-Kind / Other',
];

function ManageDonors({ schoolId }) {
  const needs = useLoad(() => api('/needs', { params: { school_id: schoolId } }), [schoolId]);
  const donors = useLoad(() => api('/donors', { params: { school_id: schoolId } }), [schoolId]);
  const [editing, setEditing] = useState(null); // null | 'new' | donor
  const [form, setForm] = useState({
    name: '', support_type: 'Financial Contribution', need_id: '', contribution: '', amount: '',
    year: String(new Date().getFullYear()), message: '', photo_url: null, donor_contact: '',
  });
  const [actErr, setActErr] = useState('');
  const [saving, setSaving] = useState(false);

  const startEdit = (item) => {
    if (item) {
      setForm({
        name: item.name || '',
        support_type: item.support_type || 'Financial Contribution',
        need_id: item.need_id ? String(item.need_id) : '',
        contribution: item.contribution || '',
        amount: item.amount != null ? String(item.amount) : '',
        year: item.year ? String(item.year) : '',
        message: item.message || '',
        photo_url: item.photo_url || null,
        donor_contact: item.donor_contact || '',
      });
      setEditing(item);
    } else {
      setForm({
        name: '', support_type: 'Financial Contribution', need_id: '', contribution: '', amount: '',
        year: String(new Date().getFullYear()), message: '', photo_url: null, donor_contact: '',
      });
      setEditing('new');
    }
    setActErr('');
  };

  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    setActErr('');
    try {
      const body = {
        school_id: schoolId,
        name: form.name.trim(),
        support_type: form.support_type,
        need_id: form.need_id ? Number(form.need_id) : null,
        contribution: form.contribution.trim() || null,
        amount: form.amount === '' ? null : Number(form.amount),
        year: form.year === '' ? null : Number(form.year),
        message: form.message.trim() || null,
        photo_url: form.photo_url || null,
        donor_contact: form.donor_contact.trim() || null,
      };
      if (editing && editing !== 'new') {
        await api(`/donors/${editing.id}`, { method: 'PUT', body });
      } else {
        await api('/donors', { method: 'POST', body });
      }
      setEditing(null);
      donors.reload();
    } catch (err) {
      setActErr(err.message);
    } finally {
      setSaving(false);
    }
  };

  const remove = async (item) => {
    if (!window.confirm(`Delete donor recognition for "${item.name}"?`)) return;
    try {
      await api(`/donors/${item.id}`, { method: 'DELETE' });
      donors.reload();
    } catch (err) {
      setActErr(err.message);
    }
  };

  return (
    <div className="card">
      <div className="row between" style={{ marginBottom: 12 }}>
        <div>
          <h2>Donor Recognition & Contributions</h2>
          <p className="muted small">Register donors and record support provided against school needs or general donations.</p>
        </div>
        <button className="btn primary" onClick={() => startEdit(null)}>+ Register Donor</button>
      </div>

      {editing && (
        <form className="panel form grid2" onSubmit={save} style={{ margin: '16px 0' }}>
          <h3 className="span2">{editing === 'new' ? 'Register New Donor Support' : `Edit Donor: ${editing.name}`}</h3>
          <div>
            <label className="lbl">Donor Name *</label>
            <input required placeholder="e.g. Sri K. Satyanarayana / Alumni Batch 1995" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div>
            <label className="lbl">Support Type *</label>
            <select value={form.support_type} onChange={(e) => setForm({ ...form, support_type: e.target.value })}>
              {SUPPORT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div>
            <label className="lbl">Supported School Need (Optional)</label>
            <select value={form.need_id} onChange={(e) => setForm({ ...form, need_id: e.target.value })}>
              <option value="">General School Donation / None</option>
              {(needs.data || []).map((n) => (
                <option key={n.id} value={n.id}>{n.title} ({n.category})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="lbl">Amount (₹) (if financial)</label>
            <input type="number" min="0" placeholder="e.g. 50000" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} />
          </div>
          <div className="span2">
            <label className="lbl">Contribution summary / items donated</label>
            <input placeholder="e.g. Donated 10 Desktop Computers / Funded Science Lab Equipment" value={form.contribution} onChange={(e) => setForm({ ...form, contribution: e.target.value })} />
          </div>
          <div>
            <label className="lbl">Year</label>
            <input type="number" min="1900" max="2100" value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })} />
          </div>
          <div>
            <label className="lbl">Donor Contact (Email / Phone)</label>
            <input placeholder="e.g. donor@example.com / 9876543210" value={form.donor_contact} onChange={(e) => setForm({ ...form, donor_contact: e.target.value })} />
          </div>
          <div className="span2">
            <label className="lbl">Donor Message / Quote</label>
            <textarea rows={3} placeholder="e.g. Proud to support our school's students and digital education." value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} />
          </div>
          <div className="span2">
            <ImageUpload label="Donor Photo / Memento Picture" category="donors" value={form.photo_url} onChange={(url) => setForm({ ...form, photo_url: url })} />
          </div>
          <div className="span2">
            <Alert>{actErr}</Alert>
            <button className="btn primary" disabled={saving}>{saving ? 'Saving…' : (editing === 'new' ? 'Register Donor' : 'Update Donor')}</button>{' '}
            <button type="button" className="btn" onClick={() => setEditing(null)}>Cancel</button>
          </div>
        </form>
      )}

      <Alert>{actErr}</Alert>
      <Loading loading={donors.loading} error={donors.error}>
        {donors.data && donors.data.length === 0 ? (
          <Empty>No donors registered yet.</Empty>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Donor Name</th>
                  <th>Support Type & Amount</th>
                  <th>Supported Need</th>
                  <th>Contribution</th>
                  <th>Year</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {(donors.data || []).map((d) => (
                  <tr key={d.id}>
                    <td>
                      <div className="row" style={{ gap: 8 }}>
                        {d.photo_url && <Img src={d.photo_url} className="avatar small" />}
                        <div>
                          <b>{d.name}</b>
                          {d.donor_contact && <div className="small muted">{d.donor_contact}</div>}
                        </div>
                      </div>
                    </td>
                    <td>
                      <span className="badge ok">{d.support_type || 'Contribution'}</span>
                      {d.amount != null && <div className="small" style={{ fontWeight: 'bold', marginTop: 2 }}>₹{Number(d.amount).toLocaleString()}</div>}
                    </td>
                    <td>{d.need_title ? <span className="small"><b>{d.need_title}</b></span> : <span className="muted">—</span>}</td>
                    <td>{d.contribution || '—'}</td>
                    <td>{d.year || '—'}</td>
                    <td className="actions">
                      <button className="btn small" onClick={() => startEdit(d)}>Edit</button>
                      <button className="btn small danger" onClick={() => remove(d)}>Delete</button>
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

function ManageOfferings({ schoolId }) {
  const [statusFilter, setStatusFilter] = useState('');
  const { data, error, loading, reload } = useLoad(
    () => api('/offerings', { params: { school_id: schoolId, status: statusFilter } }),
    [schoolId, statusFilter]
  );
  const [viewing, setViewing] = useState(null);
  const [hmNotes, setHmNotes] = useState('');
  const [actErr, setActErr] = useState('');

  const openReview = (o) => {
    setViewing(o);
    setHmNotes(o.hm_notes || '');
    setActErr('');
  };

  const decide = async (action) => {
    setActErr('');
    let body = { hm_notes: hmNotes };
    if (action === 'reject') {
      const reason = window.prompt('Reason for rejection or unable to accommodate');
      if (reason === null) return;
      body.rejection_reason = reason;
    }
    try {
      await api(`/offerings/${viewing.id}/${action}`, { method: 'POST', body });
      setViewing(null);
      reload();
    } catch (err) {
      setActErr(err.message);
    }
  };

  return (
    <div className="card">
      <div className="row between">
        <div>
          <h2>Alumni Offerings & Mentorship Review</h2>
          <p className="muted small">
            Review alumni mentoring sessions, guest lectures, and sponsorships. Verify mentor safety disclaimers before approval.
          </p>
        </div>
      </div>

      <div className="tabs" style={{ margin: '12px 0' }}>
        {[
          ['', 'All Offerings'],
          ['PENDING_REVIEW', 'Pending Review'],
          ['APPROVED', 'Approved'],
          ['REJECTED', 'Rejected'],
          ['COMPLETED', 'Completed'],
        ].map(([val, label]) => (
          <button
            key={val}
            className={statusFilter === val ? 'active' : ''}
            onClick={() => setStatusFilter(val)}
          >
            {label}
          </button>
        ))}
      </div>

      <Alert>{actErr}</Alert>
      <Loading loading={loading} error={error}>
        {data && data.length === 0 ? (
          <Empty>No service offerings match this filter.</Empty>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Mentor</th>
                  <th>Offering Type & Title</th>
                  <th>Format & Audience</th>
                  <th>Availability</th>
                  <th>Status</th>
                  <th>Signed Safety Disclaimer</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {(data || []).map((o) => (
                  <tr key={o.id}>
                    <td>
                      <b>{o.user_name}</b>
                      <div className="small muted">{o.user_email}</div>
                      {o.user_phone && <div className="small muted">{o.user_phone}</div>}
                    </td>
                    <td>
                      <span className="badge">{o.offering_type}</span>
                      <div style={{ marginTop: 4 }}><b>{o.title}</b></div>
                    </td>
                    <td className="small">
                      <div><b>Format:</b> {o.session_type}</div>
                      {o.target_audience && <div><b>Audience:</b> {o.target_audience}</div>}
                    </td>
                    <td className="small">{o.availability}</td>
                    <td>
                      <Badge value={o.status} />
                      {o.rejection_reason && <div className="small bad">{o.rejection_reason}</div>}
                    </td>
                    <td className="small">
                      {o.disclaimer_signed ? (
                        <div className="badge ok">
                          ✓ Signed by {o.disclaimer_signature_name}
                          <div className="muted">{fmtDay(o.disclaimer_signed_at)}</div>
                        </div>
                      ) : (
                        <span className="badge bad">Not Signed</span>
                      )}
                    </td>
                    <td className="actions">
                      <button className="btn small primary" onClick={() => openReview(o)}>
                        Review & Decide
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Loading>

      {viewing && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Review offering" onClick={() => setViewing(null)}>
          <div className="modal" style={{ maxWidth: 700 }} onClick={(e) => e.stopPropagation()}>
            <div className="row between">
              <h2>{viewing.title}</h2>
              <Badge value={viewing.status} />
            </div>
            <p className="muted small">
              By <b>{viewing.user_name}</b> ({viewing.user_email}{viewing.user_phone ? ` · ${viewing.user_phone}` : ''})
            </p>

            <div className="grid2" style={{ margin: '16px 0', gap: 12 }}>
              <div><b>Type:</b> {viewing.offering_type}</div>
              <div><b>Format:</b> {viewing.session_type}</div>
              <div><b>Target Audience:</b> {viewing.target_audience || 'All Students'}</div>
              <div><b>Duration:</b> {viewing.duration_hours || 'Standard session'}</div>
              <div className="span2"><b>Availability:</b> {viewing.availability}</div>
              <div className="span2">
                <b>Description:</b>
                <p className="pre" style={{ background: 'var(--bg-alt, #f8fafc)', padding: 10, borderRadius: 6, margin: '4px 0' }}>
                  {viewing.description}
                </p>
              </div>
              {viewing.mentoring_plan && (
                <div className="span2">
                  <b>Mentoring Plan:</b>
                  <p className="pre" style={{ background: 'var(--bg-alt, #f8fafc)', padding: 10, borderRadius: 6, margin: '4px 0' }}>
                    {viewing.mentoring_plan}
                  </p>
                </div>
              )}
            </div>

            {/* Signed Safety Disclaimer Verification Box */}
            <div className="panel" style={{ background: '#ecfdf5', borderColor: '#a7f3d0', padding: 12, margin: '12px 0' }}>
              <div style={{ color: '#065f46', fontWeight: 'bold' }}>
                🛡️ Verified Mentor Safety, Security & Content Review Agreement
              </div>
              <p className="small" style={{ color: '#047857', margin: '4px 0' }}>
                Digitally signed by <b>{viewing.disclaimer_signature_name}</b> on {fmtDate(viewing.disclaimer_signed_at + 'Z')}.
                The mentor has legally committed to POCSO child safety rules, teacher supervision during sessions, and submitting all presentation content for Head Master approval.
              </p>
            </div>

            <div style={{ margin: '16px 0' }}>
              <label className="lbl">Head Master Approval Notes / Coordinating Teacher</label>
              <textarea
                rows={2}
                placeholder="e.g. Approved. Smt. Padmavathi will coordinate student attendance and supervise the lab."
                value={hmNotes}
                onChange={(e) => setHmNotes(e.target.value)}
              />
            </div>

            <div className="row" style={{ gap: 10 }}>
              {viewing.status !== 'APPROVED' && (
                <button className="btn ok" onClick={() => decide('approve')}>
                  Approve Offering
                </button>
              )}
              {viewing.status !== 'REJECTED' && (
                <button className="btn danger" onClick={() => decide('reject')}>
                  Reject Offering
                </button>
              )}
              {viewing.status === 'APPROVED' && (
                <button className="btn" onClick={() => decide('complete')}>
                  Mark Completed
                </button>
              )}
              <button className="btn" onClick={() => setViewing(null)}>Close</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function Manage() {
  const { user } = useAuth();
  const [schoolId, setSchoolId] = useState(user.role === 'HEADMASTER' ? user.school_id : null);
  const [tab, setTab] = useState(TABS[0]);
  const [regEvent, setRegEvent] = useState(null);
  const extra = { school_id: schoolId };
  const params = { school_id: schoolId };

  return (
    <>
      <h1>Manage School</h1>
      {user.role === 'ADMIN' && (
        <div className="card"><h3>Choose a school to manage</h3><SchoolPicker schoolId={schoolId} onChange={setSchoolId} /></div>
      )}
      {!schoolId ? <p className="muted">Select a school to continue.</p> : (
        <div key={schoolId}>
          <div className="tabs">{TABS.map((t) => <button key={t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>{t}</button>)}</div>

          {tab === 'School Settings' && <Settings schoolId={schoolId} />}

          {tab === 'Staff' && (
            <ResourceManager title="Staff directory" singular="staff member" endpoint="/staff" params={params} createExtra={extra}
              columns={[
                { label: 'Photo', render: (s) => <Img src={s.photo_url} className="avatar" /> },
                { label: 'Name', key: 'name' }, { label: 'Designation', key: 'designation' },
                { label: 'Qualification', key: 'qualification' }, { label: 'Subject', key: 'subject' },
                { label: 'Experience', render: (s) => (s.experience_years != null ? `${s.experience_years} yrs` : '') },
              ]}
              fields={[
                { name: 'name', label: 'Full name', required: true },
                { name: 'designation', label: 'Designation (e.g. Physics Teacher)', required: true },
                { name: 'qualification', label: 'Qualification' }, { name: 'subject', label: 'Subject' },
                { name: 'experience_years', label: 'Experience (years)', type: 'number', min: 0, max: 60 },
                { name: 'phone', label: 'Phone', type: 'tel' }, { name: 'email', label: 'Email', type: 'email' },
                { name: 'photo_url', label: 'Photo', type: 'image', category: 'staff' },
              ]} />
          )}

          {tab === 'Facilities' && (
            <ResourceManager title="Facilities" singular="facility" endpoint="/facilities" params={params} createExtra={extra}
              columns={[{ label: 'Name', key: 'name' }, { label: 'Category', key: 'category' }, { label: 'Description', key: 'description' },
                { label: 'Photos', render: (f) => f.photos.length }]}
              fields={[
                { name: 'name', label: 'Facility name', required: true },
                { name: 'category', label: 'Category', type: 'select', options: ['Lab', 'Library', 'Sports', 'Classroom', 'Computer', 'Other'] },
                { name: 'description', label: 'Description', type: 'textarea' },
                { name: 'photos', label: 'Photos', type: 'images', category: 'facilities' },
              ]} />
          )}

          {tab === 'News' && (
            <ResourceManager title="News & announcements" singular="article" endpoint="/news" params={params} createExtra={extra}
              defaults={{ category: 'Announcement', is_published: true }}
              columns={[{ label: 'Title', key: 'title' }, { label: 'Category', key: 'category' },
                { label: 'Featured', render: (n) => (n.is_featured ? '⭐' : '') },
                { label: 'Published', render: (n) => (n.is_published ? 'Yes' : 'Draft') }]}
              fields={[
                { name: 'title', label: 'Title', required: true },
                { name: 'category', label: 'Category', type: 'select', required: true, options: ['Achievement', 'Event', 'Announcement', 'Student Corner'] },
                { name: 'content', label: 'Content', type: 'textarea', required: true, rows: 6 },
                { name: 'image_url', label: 'Image', type: 'image', category: 'news' },
                { name: 'is_featured', label: 'Mark as featured', type: 'checkbox' },
                { name: 'is_published', label: 'Published (visible to students)', type: 'checkbox' },
              ]} />
          )}

          {tab === 'Events' && (
            <>
              <ResourceManager title="Events" singular="event" endpoint="/events" params={params} createExtra={extra}
                columns={[{ label: 'Title', key: 'title' }, { label: 'Date', render: (e) => fmtDate(e.event_date) },
                  { label: 'Venue', key: 'venue' }, { label: 'Type', key: 'event_type' },
                  { label: 'Registered', render: (e) => `${e.registration_count}${e.registration_limit ? ` / ${e.registration_limit}` : ''}` }]}
                extraActions={(ev) => <button className="btn small" onClick={() => setRegEvent(ev)}>Registrations</button>}
                fields={[
                  { name: 'title', label: 'Event title', required: true },
                  { name: 'event_type', label: 'Event type', type: 'select', options: ['Alumni Meet', 'Sports Day', 'Annual Day', 'Cultural', 'Other'] },
                  { name: 'event_date', label: 'Date and time', type: 'datetime', required: true },
                  { name: 'venue', label: 'Venue' },
                  { name: 'registration_limit', label: 'Registration limit', type: 'number', min: 1 },
                  { name: 'registration_deadline', label: 'Registration deadline', type: 'datetime' },
                  { name: 'description', label: 'Description', type: 'textarea' },
                  { name: 'banner_url', label: 'Event banner', type: 'image', category: 'events' },
                ]} />
              {regEvent && <EventRegistrations event={regEvent} onClose={() => setRegEvent(null)} />}
            </>
          )}

          {tab === 'School Needs' && <ManageNeeds schoolId={schoolId} />}

          {tab === 'Donors' && <ManageDonors schoolId={schoolId} />}

          {tab === 'Offerings & Mentors' && <ManageOfferings schoolId={schoolId} />}
        </div>
      )}
    </>
  );
}
