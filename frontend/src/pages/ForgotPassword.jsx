import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { api } from '../api.js';
import { Alert } from '../components/ui.jsx';

export function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const r = await api('/auth/forgot-password', { method: 'POST', body: { email } });
      setMsg(r.message);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="card auth-box">
      <h1>Forgot password</h1>
      <Alert>{error}</Alert>
      <Alert type="success">{msg}</Alert>
      <form className="form" onSubmit={submit}>
        <label className="lbl">Registered email</label>
        <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <p><button className="btn primary">Send reset link</button></p>
      </form>
      <Link to="/login">Back to login</Link>
    </div>
  );
}

export function ResetPassword() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [pw, setPw] = useState('');
  const [error, setError] = useState('');

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await api('/auth/reset-password', { method: 'POST', body: { token: params.get('token') || '', new_password: pw } });
      navigate('/login');
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="card auth-box">
      <h1>Choose a new password</h1>
      <Alert>{error}</Alert>
      <form className="form" onSubmit={submit}>
        <label className="lbl">New password</label>
        <input type="password" required minLength={8} autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)} />
        <p><button className="btn primary">Update password</button></p>
      </form>
    </div>
  );
}
