import { useState } from 'react';
import { api } from '../api.js';
import { useAuth } from '../auth.jsx';
import ImageUpload from '../components/ImageUpload.jsx';
import { Alert } from '../components/ui.jsx';

export default function Profile() {
  const { user, setUser } = useAuth();
  const [form, setForm] = useState({
    first_name: user.first_name, last_name: user.last_name, phone: user.phone || '', photo_url: user.photo_url || null,
  });
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');
  const [pw, setPw] = useState({ current_password: '', new_password: '' });
  const [pwMsg, setPwMsg] = useState('');
  const [pwError, setPwError] = useState('');
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const save = async (e) => {
    e.preventDefault();
    setMsg(''); setError('');
    try {
      setUser(await api('/users/me', { method: 'PUT', body: { ...form, phone: form.phone || null } }));
      setMsg('Profile saved');
    } catch (err) { setError(err.message); }
  };

  const changePw = async (e) => {
    e.preventDefault();
    setPwMsg(''); setPwError('');
    try {
      await api('/auth/change-password', { method: 'POST', body: pw });
      setPw({ current_password: '', new_password: '' });
      setPwMsg('Password updated');
    } catch (err) { setPwError(err.message); }
  };

  return (
    <>
      <h1>My Profile</h1>
      <div className="grid2">
        <form className="card form" onSubmit={save}>
          <h2>Personal information</h2>
          <Alert>{error}</Alert><Alert type="success">{msg}</Alert>
          <p className="muted small">{user.email} · {user.role}{user.school_name && ` · ${user.school_name}`}</p>
          <ImageUpload label="Profile photo" category="profiles" value={form.photo_url} onChange={(v) => setForm({ ...form, photo_url: v })} />
          <label className="lbl">First name</label><input required value={form.first_name} onChange={set('first_name')} />
          <label className="lbl">Last name</label><input value={form.last_name} onChange={set('last_name')} />
          <label className="lbl">Phone</label><input type="tel" value={form.phone} onChange={set('phone')} />
          <p><button className="btn primary">Save</button></p>
        </form>
        <form className="card form" onSubmit={changePw}>
          <h2>Change password</h2>
          <Alert>{pwError}</Alert><Alert type="success">{pwMsg}</Alert>
          <label className="lbl">Current password</label>
          <input type="password" required autoComplete="current-password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
          <label className="lbl">New password</label>
          <input type="password" required minLength={8} autoComplete="new-password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
          <p><button className="btn primary">Update password</button></p>
        </form>
      </div>
    </>
  );
}
